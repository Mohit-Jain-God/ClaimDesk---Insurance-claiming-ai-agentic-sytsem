"""Review-only suggestions from an operator reference or narrow demo patterns."""

import json
import os
import re
from pathlib import Path

from pydantic import Field, TypeAdapter

from .provider import Strict


class Reference(Strict):
    term: str = Field(min_length=1, max_length=180)
    code: str = Field(min_length=1, max_length=60)
    system: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=100)
    source: str = Field(min_length=1, max_length=300)


# Full-line matches exclude uncertain, negated and unrelated services.
PT_RULES = [
    (
        r"therapeutic exercise(?:s)? for (?:strength|flexibility|endurance|range of motion),? [1-9]\d? (?:min|minutes)",
        "97110",
        "CMS A56566 · therapeutic exercise",
        "Confirm timing, direct contact and treatment notes.",
    ),
    (
        r"low[- ]complexity initial (?:physical therapy|physiotherapy|pt) evaluation",
        "97161",
        "CMS MM9782 p. 4 · PT evaluation",
        "Confirm complexity and the full evaluation record.",
    ),
]


def pt_suggestions(records):
    for record in records:
        if record.issues or any(f.field == "code" for f in record.fields):
            continue
        if not any(
            f.field == "procedure"
            and f.value.casefold() in {"physiotherapy", "physical therapy"}
            for f in record.fields
        ):
            continue
        for fact in record.fields:
            if fact.field != "service":
                continue
            for pattern, code, source, caution in PT_RULES:
                if re.fullmatch(pattern, fact.value.strip().rstrip("."), re.IGNORECASE):
                    yield {
                        "term": fact.value,
                        "code": code,
                        "system": "CPT",
                        "version": "demo-pt-v1",
                        "source": source,
                        "document": record.document,
                        "page": fact.page,
                        "quote": fact.quote,
                        "provenance": "reference suggestion",
                        "review_required": True,
                        "caution": caution,
                    }


def suggest(records):
    filename = os.getenv("CLAIMDESK_CODE_REFERENCE")
    if not filename:
        return list(pt_suggestions(records))
    path = Path(filename)
    try:
        if path.stat().st_size > 1024**2:
            raise ValueError("Oversized reference")
        rows = TypeAdapter(list[Reference]).validate_python(
            json.loads(path.read_text(encoding="utf8"))
        )
    except (OSError, ValueError) as exc:
        raise ValueError(
            "Invalid operator coding reference. Check the local configuration."
        ) from exc
    result = []
    for r in records:
        for f in r.fields:
            if f.field != "procedure":
                continue
            for row in rows:
                if row.term.casefold() == f.value.casefold():
                    result.append(
                        {
                            **row.model_dump(),
                            "document": r.document,
                            "page": f.page,
                            "quote": f.quote,
                            "provenance": "reference suggestion",
                            "review_required": True,
                        }
                    )
    return result
