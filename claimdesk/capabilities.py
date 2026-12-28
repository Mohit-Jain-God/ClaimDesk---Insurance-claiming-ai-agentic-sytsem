"""Read-only graph capabilities. Only the host constructs arguments."""

from pathlib import Path
from typing import Literal

from pydantic import Field

from . import benefits, insurers, policy
from .coding import suggest
from .documents import Document
from .intake import Record, inspect_documents
from .provider import Strict
from .tools import READ_TOOLS, Tool


class Files(Strict):
    refs: list[tuple[Path, str]] = Field(min_length=1, max_length=3)


class Records(Strict):
    records: list[Record]


class Suggestions(Strict):
    suggestions: list[dict]


class Check(Strict):
    provider: benefits.Provider
    query: insurers.Lookup


class Financial(Strict):
    bill: benefits.Bill
    plans: list[benefits.Plan] = Field(min_length=2, max_length=2)


class Audit(Financial):
    ledger: benefits.Ledger


class Valid(Strict):
    passed: Literal[True]


class Search(Strict):
    edition: str = Field(pattern="^[a-f0-9]{64}$")
    question: str = Field(max_length=600)


class Citation(Strict):
    document: str
    page: int = Field(ge=1)
    clause: str
    quote: str
    citation_verified: Literal[True]


class Clauses(Strict):
    evidence: list[Citation]
    metadata: dict
    status: str
    required_information: list[str]
    conclusion: str
    model: str


def audit(args):
    benefits.verify(args.ledger, args.bill, args.plans)
    return {"passed": True}


def read(args):
    records = inspect_documents(
        [(path.name, Document(mime, path.read_bytes())) for path, mime in args.refs],
        defer_identity=True,
    )
    for r in records:
        r.pages = []
    return {"records": records}


REGISTRY = {
    "classify_intent": ("Supervisor", READ_TOOLS["classify_intent"]),
    "extract": (
        "Document",
        Tool("Read labelled fields and reconcile invoices", Files, Records, read),
    ),
    "suggest": (
        "Coding",
        Tool(
            "Find review-only code references",
            Records,
            Suggestions,
            lambda a: {"suggestions": suggest(a.records)},
        ),
    ),
    "benefits": (
        "Insurance",
        Tool(
            "Verify member and treatment",
            Check,
            insurers.Evidence,
            lambda a: insurers.lookup(a.provider, a.query),
        ),
    ),
    "clauses": (
        "Insurance",
        Tool(
            "Find edition-scoped citations",
            Search,
            Clauses,
            lambda a: policy.search(a.edition, a.question),
        ),
    ),
    "estimate": (
        "COB",
        Tool(
            "Apply campus-v1 to the original expense",
            Financial,
            benefits.Ledger,
            lambda a: benefits.estimate(a.bill, a.plans),
        ),
    ),
    "reconcile": (
        "Critic",
        Tool("Independently verify payer and patient shares", Audit, Valid, audit),
    ),
}


def run(role, name, **args):
    if name not in REGISTRY or role != REGISTRY[name][0]:
        raise PermissionError("Capability denied")
    tool = REGISTRY[name][1]
    result = tool.execute(tool.inputs.model_validate(args))
    if hasattr(result, "model_dump"):
        result = result.model_dump()
    return tool.outputs.model_validate(result).model_dump(mode="json")
