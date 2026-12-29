"""Situation triage and personal settlement comparison. Local, stateless, no submission."""

from typing import Literal

from fastapi import APIRouter
from pydantic import Field

from . import care_route, finance, policy_qa, records
from .money import money_facts, normalize
from .provider import Strict

router = APIRouter(prefix="/api/records")
PAPERS = (
    "Final invoice",
    "Payment receipts",
    "Discharge summary",
    "Claim form",
    "Clinical report",
    "Prescriptions",
    "Diagnostic reports",
    "Settlement statement",
)


class Situation(Strict):
    question: str = Field(min_length=1, max_length=1200)
    edition: str = Field(default="", max_length=64)
    papers: dict[str, Literal["Available", "Needs correction", "Check requirement"]] = (
        Field(default_factory=dict, max_length=8)
    )


@router.post("/assistance")
def assistance(body: Situation):
    case = {"question": body.question, "treatment": "", "edition": body.edition}
    route = care_route.identify(case)
    state = route["state"]
    terms = body.question.casefold()
    facts = money_facts(body.question)
    if (
        route["kind"] == "clarify"
        and not state["conflict"]
        and not state["hypothetical"]
        and any(x in terms for x in ("at the hospital", "emergency", "at hospital"))
    ):
        route["kind"] = "cashless"
        state["journey"] = "CASHLESS_PREPARATION"
    action = care_route.next_action(route, [])
    target = "library"
    if route["kind"] in {"alternative", "cashless"}:
        target = "hospital"
    elif route["kind"] == "reimbursement":
        target = "paid"
    elif any(
        x in terms for x in ("bill", "balance", "settlement", "deposit", "discrepancy")
    ):
        target = "bill"
    elif any(x in terms for x in ("surgery", "treatment", "procedure", "scan", "mri")):
        target = "check"
    if state["journey"] == "REJECTION_REVIEW":
        target = "rejection"
    if state["journey"] == "SETTLEMENT_REVIEW":
        target = "settlement"
    if state["conflict"]:
        target = "hospital"
    evidence = []
    notice = "Select a policy to check its wording."
    if body.edition:
        query = (
            "What documents do I need for reimbursement?"
            if target == "paid"
            else body.question
        )
        try:
            result = policy_qa.prepare(body.edition, query, records.policy_db())
            evidence = result["evidence"]
            notice = result["conclusion"]
        except (ValueError, RuntimeError, TimeoutError):
            notice = "The selected edition is unavailable. Check the original policy or re-index it."
    return {
        "state": state,
        "action": action,
        "suggested": target,
        "money": facts,
        "papers": [
            {
                "title": title,
                "status": body.papers.get(title, "Check requirement"),
                "pages": sorted(
                    {
                        e["page"]
                        for e in evidence
                        if title.lower().rstrip("s") in e["quote"].lower()
                    }
                ),
            }
            for title in PAPERS
        ],
        "evidence": evidence,
        "notice": notice,
    }


class Settlement(Strict):
    gross: str = Field(max_length=40)
    eligible: str = Field(max_length=40)
    received: str = Field(max_length=40)
    deposit: str = Field(max_length=40)
    requested: str = Field(default="", max_length=40)
    confirmed: Literal[True]


@router.post("/settlement")
def settlement(body: Settlement):
    return finance.reconcile_statement(
        *(
            normalize(v)
            for v in (body.gross, body.eligible, body.received, body.deposit)
        ),
        normalize(body.requested) if body.requested.strip() else None,
    )


class PracticeReview(Strict):
    question: str = Field(min_length=3, max_length=500)
    treatment: str = Field(min_length=2, max_length=90)
    edition: str = Field(min_length=64, max_length=64)


@router.post("/simulation/review")
def practice_review(body: PracticeReview):
    from . import investigation, policy

    path = records.policy_db()
    if not any(
        p["id"] == body.edition and p["profile"] == "verified_public"
        for p in policy.catalog(path)
    ):
        raise ValueError("Choose a reviewed public edition for the exercise.")
    return investigation.run(
        {**body.model_dump(), "terms": "", "limit_paise": None}, path
    )


class OrderComparison(Strict):
    gross: str = Field(min_length=1, max_length=40)
    source_a: str = Field(min_length=1, max_length=100)
    source_b: str = Field(min_length=1, max_length=100)
    a_first: list[str] = Field(min_length=2, max_length=2)
    b_first: list[str] = Field(min_length=2, max_length=2)
    both_permitted: Literal[True]


@router.post("/compare-orders")
def compare_orders(body: OrderComparison):
    if not body.source_a.strip() or not body.source_b.strip():
        raise ValueError("Identify each written estimate before comparing.")

    def amounts(pair):
        if any(len(value) > 40 for value in pair):
            raise ValueError("Check the quoted payments.")
        return normalize(pair[0]), normalize(pair[1])

    return finance.compare_quotes(
        normalize(body.gross), amounts(body.a_first), amounts(body.b_first)
    )
