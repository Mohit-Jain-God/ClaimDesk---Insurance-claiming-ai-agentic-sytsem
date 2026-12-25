"""Public Stage 2 response contracts."""

from typing import Literal

from pydantic import Field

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


class UserIntent(Intent):
    amounts_paise: list[int]
    expenses: list[ExpenseMention]


class IntentResult(Strict):
    intent: UserIntent
    trace: Trace


class CodingSuggestion(Reference):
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
    metadata: Metadata
    mode: Literal["local", "live"]
    model: str
    trace: Trace | None = None
