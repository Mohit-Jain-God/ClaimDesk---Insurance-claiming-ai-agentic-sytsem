"""Seven logical roles, with fan-out, evidence gates, bounded repair and durable interrupts."""

import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from time import perf_counter
from uuid import uuid4

from langgraph.graph import END, START, StateGraph
from langgraph.types import interrupt

from . import capabilities
from .insurers import LABEL, MissingSchedule
from .planning import Proposal, Request, State, decide
from .provider import Config, Gemini
from .review import (
    assess,
    checklist,
    describe,
    evidence_lines,
    grouped_records,
    issue,
    query,
    required_sites,
    resolve,
)

POOL = ThreadPoolExecutor(6)


def now():
    return datetime.now(UTC).isoformat()


class Workflow:
    def __init__(self, root, log, checkpointer, retries=2):
        self.root = root
        self.log = log
        self.retries = min(2, max(0, retries))
        g = StateGraph(State)
        for node in (
            "supervisor",
            "documents",
            "insurance",
            "join",
            "coding",
            "review",
            "calculate",
            "critic",
            "communicate",
            "hold",
            "pause",
        ):
            g.add_node(node, getattr(self, node))
        g.add_edge(START, "supervisor")
        g.add_conditional_edges("supervisor", self.route)
        for node in ("insurance", "documents"):
            g.add_edge(node, "join")
        g.add_conditional_edges(
            "join",
            lambda s: (
                "coding"
                if "coding" in s["plan"]["actions"] and s["records"]
                else "review"
            ),
        )
        g.add_edge("coding", "review")
        g.add_conditional_edges(
            "review",
            lambda s: (
                "hold"
                if s["findings"]
                else "calculate"
                if "calculate" in s["plan"]["actions"]
                else "critic"
            ),
        )
        g.add_edge("calculate", "critic")
        g.add_conditional_edges(
            "critic",
            lambda s: (
                "communicate"
                if s["validated"]
                else "calculate"
                if s["status"] == "RETRYING"
                else "hold"
            ),
        )
        g.add_conditional_edges(
            "hold", lambda s: END if s["status"] == "REQUIRES_REVIEW" else "pause"
        )
        g.add_edge("pause", "supervisor")
        g.add_edge("communicate", END)
        self.graph = g.compile(checkpointer=checkpointer)

    def call(self, s, role, tool, fn=None, attempt=0, ref="", **args):
        stamp = now()
        start = perf_counter()
        event = {
            "id": uuid4().hex,
            "agent": role,
            "tool": tool,
            "revision": s["revision"],
            "started": stamp,
            "retry": attempt,
            "evidence": ref,
            "mode": "live" if tool in ("plan", "follow_up") else "local",
        }
        self.log(s["case_id"], dict(event, status="started"))
        try:
            if fn is None:
                result = POOL.submit(capabilities.run, role, tool, **args).result(
                    timeout=90 if tool in ("extract", "clauses") else 5
                )
            else:
                result = fn()
        except Exception as exc:
            event.update(status="error", failure=type(exc).__name__)
            raise
        else:
            event.update(status="checked")
            if tool == "check_evidence":
                event["decision"] = "hold" if result["findings"] else "pass"
            if tool == "benefits":
                event["evidence"] = result["source"]
            if tool == "extract":
                event["evidence"] = f"{len(result['records'])} records"
            if tool in ("plan", "follow_up"):
                event.update(
                    {
                        k: result[1].get(k)
                        for k in ("model", "input_tokens", "output_tokens")
                    }
                )
            return result
        finally:
            self.log(
                s["case_id"],
                dict(
                    event,
                    finished=now(),
                    duration_ms=round(1000 * (perf_counter() - start), 2),
                ),
            )

    def supervisor(self, s):
        req = Request.model_validate(s["request"])
        labels = self.call(s, "Supervisor", "classify_intent", text=req.question)[
            "intents"
        ]
        plan = decide(req, labels, bool(s["uploads"]))
        trace = {}
        failures = []
        if req.mode == "live":
            for attempt in range(self.retries + 1):
                try:

                    def live(attempt=attempt):
                        client = Gemini(
                            Config.environment().model_copy(update={"retries": 0})
                        )
                        p, t = asyncio.run(
                            client.generate(
                                "plan",
                                json.dumps(
                                    {
                                        "question": req.question,
                                        "has_documents": bool(s["uploads"]),
                                        "retry": attempt,
                                    }
                                ),
                                Proposal,
                                consent=req.consent,
                            )
                        )
                        return decide(req, labels, bool(s["uploads"]), p), t

                    plan, trace = self.call(s, "Supervisor", "plan", live, attempt)
                    break
                except ValueError:
                    if attempt == self.retries:
                        failures.append(
                            issue(
                                "plan",
                                "Live plan failed validation or is unavailable.",
                                "REQUIRE_HUMAN_REVIEW",
                            )
                        )
        return {
            "plan": plan.model_dump(),
            "status": "PROCESSING",
            "failures": failures,
            "clauses": {},
            "sources": [],
            "codes": [],
            "model": trace,
            "candidate": [],
            "validated": False,
            "output": {},
            "findings": [],
            "recalculations": 0,
        }

    def route(self, s):
        tasks = s["plan"]["actions"]
        if s["failures"]:
            return ["join"]
        paths = []
        if s["uploads"] and not s["records"]:
            paths.append("documents")
        if (
            "policy" in tasks
            or "insurance" in tasks
            and (
                "documents" not in paths
                or all(
                    e["member_id"] and e["treatment"] and e["service_date"]
                    for e in s["request"]["entries"]
                )
            )
        ):
            paths.append("insurance")
        return paths or ["join"]

    def documents(self, s):
        refs = [(self.root / s["case_id"] / f["id"], f["mime"]) for f in s["uploads"]]
        try:
            result = self.call(
                s, "Document", "extract", refs=refs, ref=f"{len(refs)} files"
            )
        except ValueError:
            return {"records": []}
        for record in result["records"]:
            for action in record["trace"]:
                self.log(
                    s["case_id"],
                    {
                        "agent": "Document",
                        "tool": "preprocess",
                        "status": "checked",
                        "started": now(),
                        "evidence": action,
                        "revision": s["revision"],
                    },
                )
        return result

    def insurance(self, s):
        req = Request.model_validate(s["request"])
        rows, _ = resolve(req, s["records"])
        groups = []
        errors = []
        clauses = {}
        if "policy" in s["plan"]["actions"]:
            for attempt in range(min(1, self.retries) + 1):
                try:
                    clauses = self.call(
                        s,
                        "Insurance",
                        "clauses",
                        attempt=attempt,
                        edition=req.edition,
                        question=req.question
                        + (" definitions exceptions exclusions" if attempt else ""),
                    )
                except (ValueError, TimeoutError):
                    break
                if clauses["evidence"]:
                    break
        for row in rows:
            pair = []
            groups.append(pair)
            if not row.member_id or "insurance" not in s["plan"]["actions"]:
                continue
            for provider in ("cedar", "harbour"):
                for attempt in range(self.retries + 1):
                    try:
                        pair.append(
                            self.call(
                                s,
                                "Insurance",
                                "benefits",
                                provider=provider,
                                query=query(row),
                                attempt=attempt,
                                ref=provider,
                            )
                        )
                        break
                    except (TimeoutError, ConnectionError):
                        if attempt == self.retries:
                            errors.append(
                                issue(
                                    "provider",
                                    provider.title()
                                    + " unavailable after bounded retries.",
                                    "REQUIRE_HUMAN_REVIEW",
                                )
                            )
                    except MissingSchedule:
                        errors.append(
                            issue("schedule", LABEL[provider] + " · schedule missing")
                        )
                        break
                    except LookupError:
                        errors.append(
                            issue(
                                "member_id",
                                "Verify the member ID with " + provider.title(),
                            )
                        )
                        break
                    except ValueError:
                        errors.append(
                            issue(
                                "schedule",
                                "Invalid provider evidence.",
                                "REQUIRE_HUMAN_REVIEW",
                            )
                        )
                        break
        return {"sources": groups, "failures": errors, "clauses": clauses}

    def join(self, s):
        req = Request.model_validate(s["request"])
        rows, _ = resolve(req, s["records"])
        if s["failures"] and not s["sources"]:
            return {"sources": [[] for r in rows]}
        # With incomplete lookup keys the graph waits for extraction.
        # A parallel lookup uses all three explicit keys, and discrepancies
        # against the document are handled by assess before arithmetic.
        if "insurance" in s["plan"]["actions"] and not s["sources"]:
            return self.insurance(s)
        return {}

    def coding(self, s):
        return {
            "codes": self.call(s, "Coding", "suggest", records=s["records"])[
                "suggestions"
            ]
        }

    def review(self, s):
        return dict(
            self.call(s, "Critic", "check_evidence", lambda: assess(s)),
            status="VALIDATING",
        )

    def inputs(self, s):
        for row, pair in zip(s["resolved"], s["sources"], strict=True):
            yield {"bill": row["bill"], "plans": [p["terms"] for p in pair]}

    def calculate(self, s):
        return {
            "candidate": [
                self.call(s, "COB", "estimate", attempt=s["recalculations"], **args)
                for args in self.inputs(s)
            ]
        }

    def critic(self, s):
        if "calculate" in s["plan"]["actions"]:
            try:
                for ledger, args in zip(s["candidate"], self.inputs(s), strict=True):
                    self.call(
                        s,
                        "Critic",
                        "reconcile",
                        attempt=s["recalculations"],
                        ledger=ledger,
                        **args,
                    )
            except ValueError:
                retry = s["recalculations"] < self.retries
                return {
                    "validated": False,
                    "status": "RETRYING" if retry else "REQUIRES_REVIEW",
                    "findings": [
                        issue(
                            "ledger",
                            "Independent reconciliation failed.",
                            "RECALCULATE" if retry else "BLOCK_OUTPUT",
                        )
                    ],
                    "recalculations": s["recalculations"] + 1,
                }
        return {"validated": True, "findings": [], "status": "VALIDATING"}

    def hold(self, s):
        actions = {f["action"] for f in s["findings"]}
        required = s.get("required_sites", [])
        if any("laterality" in f["reason"] for f in s["findings"]):
            required = sorted(set(required + required_sites(s)))
        if s["revision"] >= 3 or actions & {"REQUIRE_HUMAN_REVIEW", "BLOCK_OUTPUT"}:
            status = "REQUIRES_REVIEW"
        elif "REQUEST_DOCUMENT" in actions:
            status = "WAITING_FOR_DOCUMENTS"
        else:
            status = "WAITING_FOR_CLARIFICATION"
        return {
            "status": status,
            "validated": False,
            "candidate": [],
            "output": {},
            "required_sites": required,
        }

    def pause(self, s):
        update = interrupt(s["findings"])
        changed = bool(update["uploads"])
        return {
            "request": update["request"],
            "uploads": update["uploads"] or s["uploads"],
            "records": [] if changed else s["records"],
            "revision": s["revision"] + 1,
            "corrections": [
                *s["corrections"],
                {
                    "revision": s["revision"] + 1,
                    "source": "user-confirmed",
                    "replaced_documents": changed,
                    "fields": [
                        k
                        for k in s["request"]
                        if s["request"][k] != update["request"].get(k)
                    ],
                },
            ],
        }

    def communicate(self, s):
        if (
            not s["validated"]
            or s["findings"]
            or (
                "calculate" in s["plan"]["actions"]
                and len(s["candidate"]) != len(s["resolved"])
            )
        ):
            raise ValueError("Release gate")
        return {
            "output": self.call(s, "Communication", "explain", lambda: self.render(s)),
            "status": "COMPLETED",
        }

    def render(self, s):
        out = {
            "ledgers": s["candidate"],
            "explanations": [describe(x) for x in s["candidate"]],
            "drafts": [],
            "orders": [],
            "missing": [],
        }
        for row, pair in zip(s["resolved"], s["sources"]):
            if not pair:
                continue
            a, b = sorted(pair, key=lambda p: p["terms"]["relationship"] != "employee")
            out["orders"].append(
                {
                    "primary": a["issuer"],
                    "secondary": b["issuer"],
                    "profile": "campus",
                    "rule": "campus-v1/M1",
                    "reason": "Employee plan first, dependent plan second.",
                    "evidence": [a["source"], b["source"]],
                }
            )
        if "checklist" in s["plan"]["actions"]:
            out["missing"] = checklist(s)
        if "draft" in s["plan"]["actions"]:
            for row, pair, text, group in zip(
                s["resolved"],
                s["sources"],
                out["explanations"],
                grouped_records(s),
                strict=True,
            ):
                facts = "\n".join(evidence_lines(group, s.get("codes", [])))
                for p in pair:
                    out["drafts"].append(
                        f"Draft only · To {p['issuer']} · {p['terms']['policy_id']}\nPlease review {row['treatment']} for {p['patient']} under the {p['terms']['relationship']} plan. Please verify attached clinical evidence and confirm eligibility.\n{facts}\n{text}\nSimulation only. No decision or submission."
                    )
        return out
