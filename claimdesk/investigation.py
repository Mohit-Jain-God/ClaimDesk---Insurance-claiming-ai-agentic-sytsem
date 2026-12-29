"""Read-only officer investigation. Local embeddings route searches, never decide cover."""

import re
from hashlib import sha256
from time import monotonic
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from . import care_route, policy, review_guidance
from .review_guidance import excerpt

WAIT = re.compile(
    r"specified\s+(?:disease|procedure)[^\n]{0,70}waiting period", re.IGNORECASE
)
CAP = re.compile(
    r"sub[- ]?limit(?:s)? on (?:treatments?|surgeries|illness)", re.IGNORECASE
)
DURATION = re.compile(
    r"expiry of (\d{1,3})\s+(days?|months?|years?) of continuous coverage",
    re.IGNORECASE,
)
REFERRAL = re.compile(r"requires? (?:a |an )?(?:medical )?referral\b", re.IGNORECASE)


class State(TypedDict, total=False):
    case: dict
    path: str
    deadline: float
    matches: list
    clauses: tuple
    findings: list
    tasks: list[str]
    trail: list[str]
    topics: list[str]
    gaps: list[str]
    route: dict
    report: dict


def check_time(state):
    if monotonic() >= state["deadline"]:
        raise TimeoutError


def locate(state):
    check_time(state)
    case = state["case"]
    key, treatment = case["edition"], case["treatment"]
    raw = policy.original(key, state["path"])
    # Search for the named condition even when a form value ends in "treatment".
    condition = re.sub(
        r"^treatment\s+for\s+|\s+treatment$", "", treatment, flags=re.IGNORECASE
    ).strip()
    if len(condition) >= 4 and condition.lower() not in {
        "medical",
        "hospital",
        "general",
        "patient",
        "inpatient",
        "outpatient",
        "surgical",
        "care",
        "health",
        "emergency",
        "dental",
    }:
        treatment = condition
    result = policy.search(key, treatment, state["path"])
    digest = sha256(raw).hexdigest()
    if (
        sha256(
            (
                policy.Metadata(**result["metadata"]).model_dump_json()
                + digest
                + policy.MODEL
            ).encode()
        ).hexdigest()
        != key
    ):
        raise ValueError("Source changed")
    clauses = policy.ordered_source_clauses(raw)
    sites = policy.procedure_sites(treatment)
    phrase = re.compile(
        r"\b" + r"[\s-]+".join(map(re.escape, treatment.strip().split())) + r"\b",
        re.IGNORECASE,
    )
    hits = []
    for item in result["evidence"]:
        target = (item["page"], item["clause"], item["quote"])
        if (
            item["document"] != key
            or not item["citation_verified"]
            or target not in clauses
        ):
            continue
        for match in (policy.JOINT_PROCEDURE if sites else phrase).finditer(
            item["quote"]
        ):
            if sites and not policy.procedure_sites(match[0]) & (sites | {"joint"}):
                continue
            hits.append((clauses.index(target), match.start()))
            break
    return {
        "matches": sorted(hits),
        "clauses": clauses,
        "trail": [
            f"MiniLM and keyword search found {len(hits)} verified treatment matches in {result['metadata']['version']}."
        ],
    }


def context(clauses, i, offset):
    # A list may start on the previous page. Stop at a different numbered section.
    for j in range(i, max(-1, i - 17), -1):
        page, label, body = clauses[j]
        if page < clauses[i][0] - 1:
            break
        before = body[:offset] if j == i else body
        headings = [
            (m.start(), kind)
            for kind, pattern in (("wait", WAIT), ("cap", CAP))
            for m in pattern.finditer(before)
        ]
        if headings:
            pos, kind = max(headings)
            return kind, excerpt(clauses[j], pos), before[pos:]
        if (label and "." in label) or re.search(
            r"annexure\s+[ivx]+\b", before, re.IGNORECASE
        ):
            break
    return "", None, ""


def follow(state):
    check_time(state)
    findings, tasks = [], []
    order=review_guidance.coordination(state["clauses"],state["case"]["question"])
    if order:
        findings.append(order)
        tasks.append("Confirm the permitted primary insurer and whether the other policy accepts a balance claim.")
    for i, offset in state["matches"]:
        clause = state["clauses"][i]
        kind, heading, _ = context(state["clauses"], i, offset)
        sources = [excerpt(clause, offset)]
        if heading and heading != sources[0]:
            sources.insert(0, heading)
        title = "Treatment mentioned"
        message = "The wording mentions this treatment. A mention alone cannot establish eligibility."
        if kind == "wait":
            title = "Waiting period to verify"
            duration = DURATION.search(heading["quote"])
            if duration:
                title = f"{duration[1]} {duration[2].lower()} in the standard wording"
            message = "The procedure appears in a list near a waiting-period clause. Confirm the applicable period and any employer waiver."
            tasks.append(
                "Check the first date of continuous cover and any waiting-period waiver."
            )
            if re.search(r"\baccident\b", heading["quote"], re.IGNORECASE):
                tasks.append(
                    "Check whether treatment follows an accident and whether the exception applies."
                )
        elif kind == "cap":
            title = "Possible treatment limit"
            message = "The procedure appears in a sublimit list. The group schedule must confirm whether a cap applies and its amount."
            tasks.append(
                "Find the procedure limit in the signed schedule and check remaining benefits."
            )
        if REFERRAL.search(sources[-1]["quote"]):
            tasks.append("Check the referral and treatment plan with the hospital.")
        existing = next(
            (
                f
                for f in findings
                if heading and f["sources"][0] == heading and f["kind"] == kind
            ),
            None,
        )
        if existing:
            existing["sources"].extend(
                s for s in sources if s not in existing["sources"]
            )
            continue
        findings.append(
            {
                "kind": kind or "mention",
                "title": title,
                "message": message,
                "sources": sources,
            }
        )
    trail = list(state["trail"])
    if findings:
        trail.append(
            f"Checked nearby PDF headings for {len(state['matches'])} matches across page boundaries."
        )
    else:
        trail.append(
            "No direct treatment match. Checked general benefits and the employee’s other questions separately."
        )
    route = care_route.identify(state["case"])
    trail.append(
        f"Care setting from the request · {route['setting']}. Suggested next step · {route['kind']}."
    )
    topics = review_guidance.plan(
        state["case"], bool(findings), any(f["kind"] == "wait" for f in findings), route
    )
    if "expenses" in topics and not findings and route["setting"] != "outpatient":
        topics.append("initial")
    if route["kind"] == "cashless":
        topics.sort(key=lambda topic: topic != "cashless")
    if route["kind"] == "reimbursement":
        topics.sort(key=lambda topic: topic != "documents")
    return {
        "findings": findings,
        "tasks": tasks,
        "topics": topics,
        "trail": trail,
        "route": route,
    }


def probe(state):
    findings = list(state["findings"])
    tasks = list(state["tasks"])
    trail = list(state["trail"])
    gaps = []
    for topic in state["topics"]:
        check_time(state)
        result = (
            review_guidance.expenses(state["clauses"], state["route"]["setting"])
            if topic == "expenses"
            else review_guidance.LOOKUPS[topic](state["clauses"])
        )
        if not result:
            if topic in review_guidance.GAPS:
                gaps.append(topic)
                tasks.append(review_guidance.GAPS[topic])
                trail.append(
                    f"No verified {topic} guidance found. Flagged for manual review."
                )
            continue
        findings.append(result)
        if topic in ("initial", "exclusions"):
            tasks.append(result["message"])
        pages = ", ".join(
            str(p) for p in dict.fromkeys(s["page"] for s in result["sources"])
        )
        trail.append(
            f"{result['title']} · verified on {'pages' if ',' in pages else 'page'} {pages}."
        )
    return {"findings": findings, "tasks": tasks, "trail": trail, "gaps": gaps}


def concise_reply(state, action, tasks, periods):
    """Prioritize the member's next action. Keep officer research out of the reply."""
    route = state["route"]
    kind = route["kind"]
    findings = state.get("findings", [])
    by_kind = {item["kind"]: item for item in findings}

    def cite(topic):
        pages = list(
            dict.fromkeys(
                str(s["page"])
                for f in findings
                if f["kind"] == topic
                for s in f["sources"]
            )
        )
        if not pages:
            return ""
        prefix = "p." if len(pages) == 1 else "pp."
        return f" (policy {prefix} {', '.join(pages)})"

    lines = []
    if kind != "clarify":
        topic = {"reimbursement": "documents", "outpatient": "expenses"}.get(kind, kind)
        lines.append(action["action"].rstrip(".") + cite(topic) + ".")
    elif not state["matches"]:
        if not findings:
            lines.append(
                "Could you share the exact treatment name from the hospital? I couldn’t verify it in the plan wording."
            )
        lines.append(
            "Were you admitted, treated in day care or seen as an outpatient? Have you paid the bill or a deposit?"
        )
    elif not {"wait", "cap"} & by_kind.keys():
        lines.append(
            "The policy mentions this treatment"
            + cite("mention")
            + ". We need to confirm the benefit selected by your employer."
        )

    if "wait" in by_kind:
        if len(periods) > 1:
            lines.append(
                "The policy lists different waiting periods"
                + cite("wait")
                + ". We need to confirm which applies."
            )
        else:
            duration = " of " + " ".join(next(iter(periods))) if periods else ""
            lines.append(
                f"A waiting period{duration} may apply{cite('wait')}. Please confirm when continuous cover began"
                + (
                    " and whether treatment follows an accident."
                    if any("accident" in t for t in tasks)
                    else "."
                )
            )
    if "cap" in by_kind:
        lines.append(
            "Your employer’s plan may set a separate limit for this treatment"
            + cite("cap")
            + "."
        )
    if any("referral" in t for t in tasks):
        lines.append("Please ask the hospital about the referral and treatment plan.")
    if "documents" in by_kind:
        # This message is built from the supported rows in the cited document table.
        lines.append(
            by_kind["documents"]["message"].split(". ")[0].rstrip(".")
            + cite("documents")
            + "."
        )
    if "contact" in by_kind and kind != "reimbursement":
        lines.append(
            "Ask the insurer’s claims team about deadlines using the contact on your policy certificate"
            + cite("contact")
            + "."
        )
    if "cashless" in by_kind and kind == "clarify":
        lines.append(
            "Still in hospital? Ask the insurance desk about direct payment"
            + cite("cashless")
            + "."
        )
    if "exclusions" in by_kind:
        lines.append(
            "We also need to check the pre-existing condition clause"
            + cite("exclusions")
            + "."
        )
    elif "initial" in by_kind and "wait" not in by_kind:
        lines.append("An illness waiting period may apply" + cite("initial") + ".")
    gaps = state.get("gaps", [])
    if "contact" in gaps:
        lines.append("Ask your benefits team for the current claims contact.")
    if "documents" in gaps and kind != "cashless":
        lines.append("Confirm the list of required documents with the insurer.")
    if gaps and not findings and "contact" not in gaps:
        lines.append("Please ask your benefits team for the current plan.")

    ending = "Coverage and payment still need confirmation."
    # Fit whole paragraphs without splitting a citation. All sources remain visible.
    selected = []
    for line in lines:
        if len("\n\n".join([*selected, line, ending])) <= 575:
            selected.append(line)
    return "\n\n".join([*selected, ending])


def prepare(state):
    check_time(state)
    case = state["case"]
    findings = state.get("findings", [])
    tasks = list(state.get("tasks", []))
    direct = bool(state["matches"])
    route = state["route"]
    action = care_route.next_action(route, findings)
    if route["kind"] == "cashless" and route["follow_up"]:
        tasks.insert(
            0,
            "Check the claim reference, receipt of the final bill and any outstanding request from the insurer.",
        )
    elif route["kind"] == "cashless":
        tasks.insert(
            0,
            "Check the hospital’s network status and whether it has sent a cashless request.",
        )
    elif route["kind"] == "outpatient":
        tasks.insert(
            0,
            "Check the selected outpatient benefit, provider conditions and claim route.",
        )
    elif route["kind"] in ("alternative", "reimbursement"):
        tasks.insert(
            0, "Confirm the claim deadline and supporting records for reimbursement."
        )
    elif not direct:
        tasks.insert(
            0,
            "Confirm where the employee received care and whether they made a payment.",
        )
    if not case["terms"]:
        tasks.append(
            "Obtain the employer schedule and endorsements. No schedule notes were supplied."
        )
    else:
        tasks.append(
            "Compare the employer notes with the signed schedule and endorsements."
        )
    if case["limit_paise"] is None:
        tasks.append("Confirm the sum insured. It is missing from the employer record.")
    if not any(f["kind"] == "cap" for f in findings):
        tasks.append(
            "Verify the applicable limit and available balance with the insurer."
        )
    periods = {
        (match[1], match[2].lower())
        for f in findings
        if f["kind"] == "wait"
        for match in DURATION.finditer(f["sources"][0]["quote"])
    }
    if len(periods) > 1:
        tasks.insert(
            0,
            "Multiple waiting periods found. Resolve the applicable clause before quoting a duration.",
        )
        # A single highlighted duration would hide the conflict from the employee.
        findings = [
            {
                **f,
                "title": "Different waiting periods found",
                "message": "The wording lists more than one period. Ask your benefits team to check which clause applies to you.",
            }
            if f["kind"] == "wait"
            else f
            for f in findings
        ]
    if "wait" in {f["kind"] for f in findings} and route["kind"] == "clarify":
        action = {
            "kind": "clarify",
            "setting": route["setting"],
            "title": "Check whether a waiting period applies",
            "action": "Your plan may require you to be insured for a certain time before it covers this treatment. Ask your benefits team if your employer changed or removed that requirement.",
            "ask": "When did my continuous cover start? Does a waiting period apply on my treatment date, and is there a limit for this treatment?",
        }
    draft = concise_reply(state, action, tasks, periods)
    trail = state["trail"] + [
        "Prepared a reply for officer review. Nothing was posted."
    ]
    return {
        "report": {
            "model": policy.MODEL,
            "direct_match": direct,
            "route": action,
            "findings": findings,
            "tasks": list(dict.fromkeys(tasks)),
            "trail": trail,
            "draft": draft,
        }
    }


def build():
    graph = StateGraph(State)
    for node in (locate, follow, probe, prepare):
        graph.add_node(node)
    graph.add_edge(START, "locate")
    graph.add_edge("locate", "follow")
    graph.add_conditional_edges(
        "follow", lambda s: "probe" if s["topics"] else "prepare"
    )
    graph.add_edge("probe", "prepare")
    graph.add_edge("prepare", END)
    return graph.compile()


workflow = build()


def run(case, path):
    return workflow.invoke(
        {"case": case, "path": path, "deadline": monotonic() + 40},
        {"recursion_limit": 6},
    )["report"]
