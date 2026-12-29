"""Public Stage 2 response contracts."""

from typing import Literal

from pydantic import Field
from pydantic.json_schema import SkipJsonSchema

from .coding import Reference
from .intake import Record
from .intent import Intent
from .policy import Metadata
from .provider import Strict


class Trace(Strict):
    request_id: str
    tool: str
    mode: Literal["local", "live"]
    latency_ms: int = Field(ge=0)
    agent: str | None = None
    model: str | None = None
    retries: int = 0
    started: str | None = None
    completed: str | None = None
    input_tokens: int | None = None
    output_tokens: int | None = None
    validation: str | None = None


class ExpenseMention(Strict):
    person: str | None
    treatment: str | None
    amount: str
    paise: int = Field(ge=0)
    excerpt: str


class MoneyEvidence(Strict):
    entity: str
    original: str
    span: str
    start: int
    end: int
    paise: int | None
    document: int | None
    page: int | None
    method: str
    status: str
    reason: str | None


class UserIntent(Intent):
    money: list[MoneyEvidence] = Field(default_factory=list)
    amounts_paise: list[int]
    expenses: list[ExpenseMention]


class IntentResult(Strict):
    intent: UserIntent
    trace: Trace


class CodingSuggestion(Reference):
    caution: str | None = None
    document: int
    page: int
    quote: str
    provenance: Literal["reference suggestion"]
    review_required: Literal[True]


class DocumentResult(Strict):
    records: list[Record]
    traces: list[Trace]
    mode: Literal["local", "live"]
    review_required: bool
    coding_suggestions: list[CodingSuggestion]


class RetrievedEvidence(Strict):
    document: str
    page: int = Field(ge=1)
    clause: str | None
    quote: str
    citation_verified: bool


class QuotedPoint(Strict):
    quote: str = Field(min_length=12, max_length=320)
    explanation: str = Field(min_length=12, max_length=280)


class SuggestedPoint(QuotedPoint):
    # Do not request an index from Gemini. Check any legacy index if supplied.
    index: SkipJsonSchema[int | None] = Field(default=None, ge=0, le=3)


class PolicyPoint(QuotedPoint):
    index: int = Field(ge=0, le=3)


class PolicyExplanation(Strict):
    points: list[SuggestedPoint] = Field(max_length=3)


class CoverageFinding(Strict):
    status: Literal[
        "COVERED",
        "NOT_COVERED",
        "CONDITIONALLY_COVERED",
        "INSUFFICIENT_EVIDENCE",
        "REQUIRES_HUMAN_REVIEW",
    ]
    conclusion: str
    required_information: list[str]
    evidence: list[RetrievedEvidence]
    points: list[PolicyPoint] = Field(default_factory=list, max_length=3)
    metadata: Metadata
    mode: Literal["local", "live"]
    model: str
    trace: Trace | None = None
