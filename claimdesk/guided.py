"""One patient and one treatment per check. No saved patient state or external actions."""

import base64
import json
import re
from datetime import date as Date
from pathlib import Path
from time import perf_counter
from typing import Literal, TypedDict

from fastapi import APIRouter, HTTPException, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import FileResponse, StreamingResponse
from langgraph.config import get_stream_writer
from langgraph.graph import END, START, StateGraph
from pydantic import Field, ValidationError, model_validator
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from . import benefits, insurers, planning, speech
from .analysis import Inputs, analyze
from .benefits import Bill, Contract
from .documents import Document, parse_inr
from .intake import inspect_documents
from .intent import interpret
from .money import money_facts
from .planning import Entry
from .records import policy_db
from .review import missing_fields, resolve_one, values

router = APIRouter(prefix="/api/records")


class Selection(Contract):
    key: str = Field(min_length=1, max_length=64)
    role: Literal["employee", "dependent", "primary", "secondary", "unknown"]


class Statement(Contract):
    eligible: str = Field(min_length=1, max_length=32)
    primary: str = Field(min_length=1, max_length=32)
    secondary: str = Field(default="", max_length=32)
    confirmed: Literal[True]


class Check(Contract):
    mode: Literal["personal", "simulation"]
    plans: list[Selection] = Field(min_length=1, max_length=2)
    date: Date | None = None
    question: str = Field(default="", max_length=500)
    treatment: str = Field(default="", max_length=120)
    amount: str = Field(default="", max_length=32)
    statement: Statement | None = None

    @model_validator(mode="after")
    def plan_check(self):
        if len({p.key for p in self.plans}) != len(self.plans):
            raise ValueError("Select each plan only once.")
        roles = {p.role for p in self.plans}
        if self.mode == "simulation":
            if self.statement or any(p.key not in insurers.LABEL for p in self.plans):
                raise ValueError("Use only the listed simulation plans.")
            if not roles <= {"employee", "dependent"} or len(roles) != len(self.plans):
                raise ValueError(
                    "Choose one employee and one dependent plan for this simulation."
                )
        else:
            if any(not re.fullmatch("[a-f0-9]{64}", p.key) for p in self.plans):
                raise ValueError("Select the exact policy edition.")
            if roles != {"unknown"} and roles != (
                {"primary", "secondary"} if len(self.plans) == 2 else {"primary"}
            ):
                raise ValueError(
                    "Confirm the order with both insurers, or choose unknown."
                )
            if self.statement and (
                "unknown" in roles
                or bool(self.statement.secondary) != (len(self.plans) == 2)
            ):
                raise ValueError(
                    "Check the payment order and the number of confirmed amounts."
                )
        return self


class State(TypedDict, total=False):
    check: Check
    files: list
    records: list
    treatment: str
    service_date: Date | None
    bill: Bill | None
    plans: list
    status: str
    cost: dict | None
    result: dict
    tasks: list[str]
    terms: list[str]
    codes: list[dict]
    proof: benefits.Ledger | benefits.Breakdown
    verified: bool


def expense_amounts(question: str) -> list[int]:
    """Require a bill cue next to a monetary value, especially with mixed policy figures."""
    facts = money_facts(question)
    if any(f["reason"] for f in facts):
        raise ValueError(
            "Check the full bill amount and currency. Use one exact INR amount."
        )
    return [f["paise"] for f in facts if f["entity"] in {"gross", "estimate"}]


def check_services(text):
    # Unknown coordinated services must not disappear just because only
    # the first procedure has an entry in the simulation catalogue.
    for clause in re.split(r"[.!?;\n]", text):
        if not interpret(clause).treatments:
            continue
        if re.search(
            r"\b(?:and|plus|along with|as well as|with)\s+(?!(?:inr|rs|my|the|a|an|i|how|what|is|will|can|does|whether|both|which|its|your|hospital|cost|bill|insurance|policy|plan|coverage|tax|amount|waiting|exclusions?)\b)[a-z]|\s*[+&/]\s*[a-z]|\b(?:and|plus) (?:my |a |an )?(?:father|mother|wife|husband|child|daughter|son)\b",
            clause,
            re.IGNORECASE,
        ):
            raise ValueError(
                "The treatments may differ. Provide an itemized bill for one person and treatment at a time."
            )


def supervise(state):
    req = state["check"]
    intent = interpret(req.question)
    plan = planning.decide(
        planning.Request(
            question=req.question or "Check treatment coverage",
            edition=req.plans[0].key if req.mode == "personal" else "",
        ),
        [*intent.intents, "COVERAGE_VERIFICATION"],
        bool(state["files"]),
    )
    tasks = [
        t for t in plan.actions if t in {"documents", "coding", "insurance", "policy"}
    ]
    if not state["files"]:
        tasks = [t for t in tasks if t not in {"documents", "coding"}]
    output = {"tasks": tasks, "terms": intent.treatments}
    if "documents" not in tasks:
        output.update(resolve_inputs({**state, **output}, []))
        skip("documents", "No files attached. Used the entered details.")
        skip("coding", "No clinical record to inspect.")
    return output


def read_evidence(state):
    records = [
        r.model_dump(exclude={"pages"}) for r in inspect_documents(state["files"])
    ]
    return resolve_inputs(state, records)


def documented_codes(state):
    # Personal records never use the campus reference or inferred codes.
    return {
        "codes": [
            {
                "document": r["document"],
                "page": f["page"],
                "value": f["value"],
                "method": f["method"],
            }
            for r in state["records"]
            for f in r["fields"]
            if f["field"] == "code"
        ]
    }


def resolve_inputs(state, records):
    req = state["check"]
    (row,), issues = resolve_one(Entry(), records)
    if issues:
        raise ValueError("Check the records. " + issues[0]["reason"])
    terms = {x.casefold() for x in state["terms"]}
    terms.update(
        re.findall(r"\b(?:cosmetic|cataract) surgery\b", req.question.casefold())
    )
    treatment = row.treatment or req.treatment or next(iter(terms), "")
    if len(terms) > 1:
        raise ValueError(
            "The treatments differ. Provide an itemized bill for one person and treatment at a time."
        )
    check_services(req.question)
    check_services(treatment)
    if not treatment:
        raise ValueError("Enter the treatment name as written by the hospital.")
    if (req.treatment and req.treatment.casefold() != treatment.casefold()) or terms - {
        treatment.casefold()
    }:
        raise ValueError(
            "The treatments differ. Check one treatment at a time and match the document."
        )
    if (
        req.date
        and row.service_date
        and req.date != row.service_date
        and values(records, "procedure_date")
    ):
        raise ValueError(
            "The planned date differs from the procedure date in the records."
        )
    date = req.date or row.service_date
    if req.mode == "simulation" and not date:
        raise ValueError(
            "Add the date of treatment to check the simulated policy period."
        )
    # Only use question amounts explicitly attached to an expense. A sum
    # insured, remaining cover or deductible is not a hospital bill.
    amounts = expense_amounts(req.question)
    without_dates = re.sub(r"\b\d{4}-\d\d-\d\d\b", "", req.question)
    if re.search(r"(?<!\d)[-−]\s*(?:₹|inr|rs\.?)?\s*\d", without_dates, re.IGNORECASE):
        raise ValueError("Check the bill amount in the question.")
    if req.amount:
        amounts.append(parse_inr(req.amount))
    if row.bill:
        amounts.append(row.bill.gross)
    if len(set(amounts)) > 1 or (amounts and not amounts[0]):
        raise ValueError(
            "Check the amount. The question, bill and entered cost must agree for one expense."
        )
    bill = row.bill or (Bill(gross=amounts[0]) if amounts else None)
    return {
        "records": records,
        "treatment": treatment,
        "service_date": date,
        "bill": bill,
    }


def verify_plans(state):
    req = state["check"]
    if req.mode == "simulation":
        plans = [
            insurers.check_selected(
                insurers.SelectedCover(
                    provider=p.key,
                    relationship=p.role,
                    treatment=state["treatment"],
                    service_date=state["service_date"],
                )
            )
            for p in req.plans
        ]
        plans.sort(key=lambda p: p["role"] != "employee")
        status = next(
            (p["status"] for p in plans if p["status"] != "active"), "covered"
        )
    else:
        plans = []
        for selected in sorted(req.plans, key=lambda p: p.role == "secondary"):
            from . import policy_qa

            result = policy_qa.prepare(
                selected.key, state["treatment"] + " " + req.question, policy_db()
            )
            if not result["evidence"] and state["treatment"]:
                result = policy_qa.prepare(
                    selected.key, state["treatment"], policy_db()
                )
            meta = result["metadata"]
            if meta["profile"] == "synthetic" or any(
                not e["citation_verified"] or e["document"] != selected.key
                for e in result["evidence"]
            ):
                raise ValueError("Check the policy edition before proceeding.")
            plans.append(
                {
                    "issuer": meta["insurer"],
                    "product": meta["product"],
                    "source": meta["version"],
                    "role": selected.role,
                    "status": "review",
                    "evidence": result["evidence"],
                }
            )
        status = "review"
    return {
        "plans": plans,
        "status": "unknown" if status == "unknown treatment" else status,
    }


def calculate(state):
    req = state["check"]
    plans = state["plans"]
    bill = state["bill"]
    if req.mode == "personal":
        s = req.statement
        check = analyze(
            Inputs(
                question=req.question or "What will I pay?",
                eligible=s.eligible,
                primary=s.primary,
                secondary=s.secondary or "0",
            ),
            [],
        ).ledger
        if not bill:
            raise ValueError(
                "Enter the full hospital cost to include any ineligible charges in your share."
            )
        gross = bill.gross
        if check.eligible_paise > gross:
            raise ValueError(
                "The eligible amount exceeds the bill. Check the statement."
            )
        for key, n in [
            ("primary", check.primary_paid_paise),
            ("secondary", check.secondary_normal_paise),
            ("eligible", check.eligible_paise),
        ]:
            facts = [
                f["paise"]
                for r in state["records"]
                for f in r["fields"]
                if f["field"] == key
            ]
            if facts and facts != [n]:
                raise ValueError(
                    "The statement amounts conflict with the records. Review each amount."
                )
        primary, secondary = check.primary_paid_paise, check.secondary_paid_paise
        patient = check.patient_paise + (gross - check.eligible_paise)
        eligible = check.eligible_paise
    else:
        terms = [p["terms"] for p in plans]
        gross = eligible = bill.gross
        if len(plans) == 2:
            ledger = benefits.estimate(bill, terms)
            primary, secondary, patient = (
                ledger.primary,
                ledger.secondary,
                ledger.patient,
            )
            details = [ledger.first, ledger.second]
        else:
            single = benefits.standalone(gross, terms[0])
            primary, secondary, patient = single.normal, 0, gross - single.normal
            details = [single]
        plans = [
            {**p, **detail.model_dump(exclude={"terms"})}
            for p, detail in zip(plans, details, strict=True)
        ]
    return {
        **(
            {"proof": ledger if len(plans) == 2 else single}
            if req.mode == "simulation"
            else {}
        ),
        "cost": {
            "gross": gross,
            "primary": primary,
            "secondary": secondary,
            "patient": patient,
            "eligible": eligible,
            "insured": primary + secondary,
        },
        "plans": plans,
    }


def route(state):
    if (state["status"] == "covered" and state["bill"]) or state["check"].statement:
        return "coordinate"
    return "critic"


def critic(state):
    req = state["check"]
    cost = state.get("cost")
    if len(state["plans"]) != len(req.plans) or bool(cost) != (
        route(state) == "coordinate"
    ):
        raise ValueError("The checks are incomplete. Review the selected plans.")
    if not cost:
        reason = (
            "No confirmed statement amounts."
            if req.mode == "personal"
            else (
                "No hospital cost supplied."
                if state["status"] == "covered"
                else "The selected treatment or date needs review."
            )
        )
        skip("coordinate", reason)
        return {"verified": True}
    bill = state["bill"]
    if req.mode == "simulation":
        terms = [p["terms"] for p in state["plans"]]
        proof = state["proof"]
        if len(terms) == 2:
            benefits.verify(proof, bill, terms)
            expected = (proof.primary, proof.secondary, proof.eligible)
        else:
            benefits.verify_standalone(proof, bill.gross, terms[0])
            expected = (proof.normal, 0, bill.gross)
    else:
        statement = req.statement
        eligible = parse_inr(statement.eligible)
        primary = parse_inr(statement.primary)
        expected = (
            primary,
            min(eligible - primary, parse_inr(statement.secondary or "0")),
            eligible,
        )
    if (
        (cost["primary"], cost["secondary"], cost["eligible"]) != expected
        or cost["gross"] != bill.gross
        or cost["primary"] + cost["secondary"] != cost["insured"]
        or cost["insured"] + cost["patient"] != bill.gross
        or min(cost.values()) < 0
    ):
        raise ValueError("The payment breakdown needs review.")
    return {"verified": True}


def communicate(state):
    from .outputs import request_letter

    if not state.get("verified"):
        raise ValueError("Independent verification is required.")

    req = state["check"]
    records = state["records"]
    needs = missing_fields(records)
    amount = state["bill"].gross if state["bill"] else None
    if not state["service_date"]:
        needs.append("planned treatment date")
    cost = state.get("cost")
    result = {
        "status": state["status"],
        "mode": req.mode,
        "plans": state["plans"],
        "treatment": state["treatment"],
        "date": state["service_date"],
        "amount": amount,
        "cost": cost,
        "needed": needs,
        "records": records,
        "codes": state.get("codes", []),
        "letters": [],
        "steps": [
            "Checked the question and source documents",
            "Checked each selected benefit schedule"
            if req.mode == "simulation"
            else "Searched each selected policy edition",
        ],
    }
    if cost:
        result["steps"].append(
            "Calculated payments and independently reconciled the total"
        )
        text = speech.script(cost, "en", bool(needs))
        if req.mode == "personal":
            text = text.replace("This simulation", "This estimate")
        result["transcript"] = text
        try:
            result["audio"] = base64.b64encode(speech.synthesize(text, "en")).decode()
        except (RuntimeError, OSError, HTTPException):
            result["audio_warning"] = (
                "Offline voice unavailable. Read the transcript below."
            )
    if not needs and state["status"] in {"covered", "review"} and not req.statement:
        for index, plan in enumerate(state["plans"]):
            pdf = request_letter(result, plan, index)
            result["letters"].append(
                {"issuer": plan["issuer"], "pdf": base64.b64encode(pdf).decode()}
            )
        result["steps"].append("Prepared draft requests for human review")
    return {"result": result}


def skip(role, summary):
    get_stream_writer()(
        {"type": "agent", "role": role, "status": "skipped", "summary": summary}
    )


def describe(role, state, out):
    if role == "supervisor":
        n = len(state["check"].plans)
        return f"Selected a {n}-plan review with " + (
            "uploaded evidence." if "documents" in out["tasks"] else "entered details."
        )
    if role == "documents":
        records = out["records"]
        return f"Read {len(records)} file(s) and checked {sum(len(r['fields']) for r in records)} labelled fields."
    if role == "coding":
        n = len(out["codes"])
        return (
            f"Found {n} documented code(s) for review."
            if n
            else "No code was printed in a recognised field. No code inferred."
        )
    if role == "insurance":
        if state["check"].mode == "personal":
            n = sum(len(p["evidence"]) for p in out["plans"])
            return f"Found {n} source passage(s). Personal eligibility still needs insurer confirmation."
        return (
            "Checked sample dates and treatment. Outcome · "
            + out["status"].replace("_", " ")
            + "."
        )
    if role == "coordinate":
        return (
            "Calculated both contributions, capped at the unpaid eligible balance."
            if len(state["plans"]) == 2
            else "Calculated one plan’s contribution and the patient share."
        )
    if role == "critic":
        return (
            "Independently checked the split and reconciled every paisa."
            if state.get("cost")
            else "Checked the review scope. No financial estimate released."
        )
    result = out["result"]
    return (
        "Prepared a report"
        + (", audio" if result.get("audio") else "")
        + (f" and {len(result['letters'])} draft(s)" if result["letters"] else "")
        + ". Nothing sent."
    )


def monitored(role, specialist):
    def execute(state):
        write = get_stream_writer()
        event = {"type": "agent", "role": role}
        write({**event, "status": "running"})
        start = perf_counter()
        try:
            result = specialist(state)
            summary = describe(role, state, result)
        except Exception:
            write(
                {
                    **event,
                    "status": "blocked",
                    "summary": "Stopped here. Check the details before continuing.",
                }
            )
            raise
        write(
            {
                **event,
                "status": "done",
                "summary": summary,
                "ms": round((perf_counter() - start) * 1000),
            }
        )
        return result

    return execute


def workflow():
    graph = StateGraph(State)
    for key, fn in [
        ("supervisor", supervise),
        ("documents", read_evidence),
        ("coding", documented_codes),
        ("insurance", verify_plans),
        ("coordinate", calculate),
        ("critic", critic),
        ("communicate", communicate),
    ]:
        graph.add_node(key, monitored(key, fn))
    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        lambda s: "documents" if "documents" in s["tasks"] else "insurance",
        ["documents", "insurance"],
    )
    graph.add_conditional_edges(
        "documents",
        lambda s: ["coding", "insurance"] if "coding" in s["tasks"] else ["insurance"],
        ["coding", "insurance"],
    )
    # Coding and insurance write separate channels in the same superstep.
    graph.add_conditional_edges("insurance", route, ["coordinate", "critic"])
    graph.add_edge("coordinate", "critic")
    graph.add_edge("critic", "communicate")
    graph.add_edge("communicate", END)
    return graph.compile()


flow = workflow()


def run_check(initial):
    agents = {}
    outcome = None
    for mode, update in flow.stream(initial, stream_mode=["custom", "updates"]):
        if mode == "custom":
            agents[update["role"]] = update
            yield update
        elif "communicate" in update:
            outcome = update["communicate"]["result"]
    if not outcome:
        raise ValueError("Review incomplete. Please try again.")
    yield {"type": "result", "result": {**outcome, "agents": list(agents.values())}}


def final_result(initial):
    for event in run_check(initial):
        if event["type"] == "result":
            return event["result"]
    raise ValueError("Review incomplete.")


def event_lines(initial):
    try:
        for event in run_check(initial):
            yield json.dumps(jsonable_encoder(event)) + "\n"
    except (ValidationError, RuntimeError):
        yield (
            json.dumps(
                {
                    "type": "error",
                    "detail": "Review unavailable. Check your inputs and retry.",
                }
            )
            + "\n"
        )
    except ValueError as exc:
        yield json.dumps({"type": "error", "detail": str(exc)}) + "\n"


@router.post("/simulation/coverage")
def simulated_coverage(query: insurers.SelectedCover):
    return insurers.check_selected(query)


@router.get("/simulation/example/{kind}")
def example(kind: Literal["estimate", "report", "conflict"]):
    folder = Path(__file__).resolve().parents[1] / "frontend/public/samples/clinical"
    source = (
        folder
        / {
            "estimate": "estimate.pdf",
            "report": "corrected.pdf",
            "conflict": "scan.pdf",
        }[kind]
    )
    if not source.is_file():
        raise HTTPException(404, "Practice documents unavailable.")
    return FileResponse(source, media_type="application/pdf")


@router.post("/check")
async def guided(request: Request):
    files = []
    async with request.form(max_files=3, max_fields=1, max_part_size=16000) as form:
        try:
            check = Check.model_validate_json(form["request"])
        except ValidationError as exc:
            err = exc.errors(include_input=False, include_context=False)[0]
            reason = (
                err["msg"].removeprefix("Value error, ")
                if err["type"] == "value_error"
                else "Choose your plan and check the treatment details."
            )
            raise HTTPException(422, reason) from None
        except (KeyError, TypeError):
            raise HTTPException(422, "Supply the plan and treatment details.") from None
        for key, item in form.multi_items():
            if key == "request" and isinstance(item, str):
                continue
            if (
                key != "files"
                or not isinstance(item, UploadFile)
                or item.content_type
                not in {"application/pdf", "image/png", "image/jpeg"}
                or not 0 < (item.size or 0) <= 5 * 1024**2
            ):
                raise HTTPException(
                    422, "Use up to three PDF, PNG or JPEG records of 5 MB each."
                )
            files.append(("record", Document(item.content_type, await item.read())))
    initial = {"check": check, "files": files}
    if request.headers.get("accept") == "application/x-ndjson":
        return StreamingResponse(
            event_lines(initial), media_type="application/x-ndjson"
        )
    return await run_in_threadpool(final_result, initial)
