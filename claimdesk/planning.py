"""Validated requests and supervisor decisions. User data never names an executable."""

from datetime import date
from typing import Literal, TypedDict

from pydantic import Field, model_validator

from .benefits import Bill, Contract
from .intent import Category
from .provider import Strict


class Entry(Contract):
    member_id: str = Field(default="", max_length=24)
    treatment: str = Field(default="", max_length=120)
    service_date: date | None = None
    schedule: str = Field(default="", max_length=50)
    bill: Bill | None = None


class Request(Contract):
    conversation: bool = False
    sample: bool = False
    note: str = Field(default="", max_length=500)
    question: str = Field(min_length=1, max_length=500)
    entries: list[Entry] = Field(
        default_factory=lambda: [Entry()], min_length=1, max_length=6
    )
    mode: Literal["local", "live"] = "local"
    consent: bool = False
    profile: Literal["campus", "verified", "unknown"] = "campus"
    edition: str = Field(default="", pattern="^([a-f0-9]{64})?$")

    @model_validator(mode="after")
    def consent_required(self):
        if self.mode == "live" and not self.consent:
            raise ValueError("Live planning requires consent")
        return self


Action = Literal[
    "documents", "coding", "insurance", "policy", "calculate", "draft", "checklist"
]


class Proposal(Strict):
    intents: list[Category] = Field(min_length=1, max_length=13)
    actions: list[Action] = Field(max_length=7)


class Plan(Contract):
    intents: list[Category]
    actions: list[Action]
    reason: str


Status = Literal[
    "CREATED",
    "PROCESSING",
    "WAITING_FOR_DOCUMENTS",
    "WAITING_FOR_CLARIFICATION",
    "RETRYING",
    "VALIDATING",
    "REQUIRES_REVIEW",
    "COMPLETED",
    "FAILED",
    "CANCELLED",
]


class Finding(Contract):
    category: str
    field: str
    reason: str
    action: Literal[
        "ASK_USER",
        "REQUEST_DOCUMENT",
        "REQUIRE_HUMAN_REVIEW",
        "RECALCULATE",
        "BLOCK_OUTPUT",
    ]
    document: int | None = None
    evidence: list[str] = Field(default_factory=list)
    severity: Literal["blocking"] = "blocking"
    automatic: bool = False


class State(TypedDict, total=False):
    case_id: str
    session_id: str
    revision: int
    request: dict
    status: Status
    plan: dict
    uploads: list[dict]
    records: list[dict]
    document_groups: list[list[int]]
    codes: list[dict]
    resolved: list[dict]
    sources: list[list[dict]]
    failures: list[dict]
    clauses: dict
    findings: list[dict]
    candidate: list[dict]
    output: dict
    corrections: list[dict]
    required_sites: list[str]
    recalculations: int
    validated: bool
    model: dict


MONEY = {
    "COST_ANALYSIS",
    "WHAT_IF_ANALYSIS",
    "FINANCIAL_EXPLANATION",
    "PRE_AUTHORIZATION_PREPARATION",
}


def decide(
    req: Request,
    labels: list[Category],
    uploads: bool,
    proposal: Proposal | None = None,
) -> Plan:
    import re

    labels = list(labels)
    if re.search(
        r"\b(estimate|calculate|patient liability|out of pocket|my cost|co-?pay|pay myself)\b",
        req.question,
        re.IGNORECASE,
    ) and not set(labels) & {
        "POLICY_QUESTION",
        "COVERAGE_VERIFICATION",
        "DOCUMENT_EXTRACTION",
    }:
        labels.append("COST_ANALYSIS")
    if (
        re.search(
            r"deductible|coinsurance|benefits|co-?pay|waiting period",
            req.question,
            re.IGNORECASE,
        )
        and not set(labels) & MONEY
    ):
        labels.append("POLICY_QUESTION")
    if proposal:
        if (
            "PRE_AUTHORIZATION_PREPARATION" in proposal.intents
            and "PRE_AUTHORIZATION_PREPARATION" not in labels
        ):
            raise ValueError("Draft requires explicit authorization in the question")
        if (
            set(labels)
            & {"POLICY_QUESTION", "DOCUMENT_EXTRACTION", "MEDICAL_INFORMATION_QUERY"}
            and not set(labels) & MONEY
            and set(proposal.intents) & MONEY
        ):
            raise ValueError("Cannot expand an evidence request into a calculation")
        labels.extend(proposal.intents)
    intents = list(dict.fromkeys(x for x in labels if x != "UNSUPPORTED_REQUEST")) or [
        "UNSUPPORTED_REQUEST"
    ]
    tasks = []
    if (
        req.conversation
        and not uploads
        and not req.edition
        and not any(e.member_id or e.bill for e in req.entries)
        and re.search(
            r"^(what (is|are)|explain|how does|can i use|who pays first|which .*pays first)\b",
            req.question,
            re.IGNORECASE,
        )
        and re.search(
            r"deductible|coinsurance|co-?pay|both .*polic|pays first|coordination of benefits",
            req.question,
            re.IGNORECASE,
        )
        and not re.search(r"\bmy\b", req.question, re.IGNORECASE)
    ):
        return Plan(
            intents=["POLICY_QUESTION"],
            actions=["checklist"],
            reason="General education only",
        )
    if uploads or set(intents) & {
        "DOCUMENT_EXTRACTION",
        "MEDICAL_INFORMATION_QUERY",
        "PROCEDURE_CODE_QUERY",
        "PRE_AUTHORIZATION_PREPARATION",
    }:
        tasks.append("documents")
    if (
        "PROCEDURE_CODE_QUERY" in intents
        or uploads
        and set(intents)
        & (MONEY | {"MEDICAL_INFORMATION_QUERY", "COVERAGE_VERIFICATION"})
    ):
        tasks.append("coding")
    if req.edition:
        tasks.append("policy")
    elif set(intents) & (
        MONEY
        | {"MULTI_POLICY_COORDINATION", "COVERAGE_VERIFICATION", "POLICY_QUESTION"}
    ):
        tasks.append("insurance")
    if "MISSING_DOCUMENT_ANALYSIS" in intents:
        tasks.append("checklist")
    if set(intents) & MONEY:
        tasks.append("calculate")
    if "PRE_AUTHORIZATION_PREPARATION" in intents:
        tasks.append("draft")
    if proposal:
        if not set(proposal.actions) <= set(tasks):
            raise ValueError("Unjustified capability")
        # Only allow the model to prioritize independent work. Mandatory dependencies remain.
        tasks = sorted(tasks, key=lambda t: t not in proposal.actions)
    return Plan(
        intents=intents,
        actions=tasks,
        reason="Validated live proposal"
        if proposal
        else "Local intent rules and evidence dependencies",
    )
