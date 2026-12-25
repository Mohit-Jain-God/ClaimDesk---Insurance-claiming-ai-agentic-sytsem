"""Optional local coding reference supplied by an authorized operator."""

import json
import os
from pathlib import Path

from pydantic import Field, TypeAdapter

from .provider import Strict


class Reference(Strict):
    term: str = Field(min_length=1, max_length=180)
    code: str = Field(min_length=1, max_length=60)
    system: str = Field(min_length=1, max_length=100)
    version: str = Field(min_length=1, max_length=100)
    source: str = Field(min_length=1, max_length=300)


def suggest(records):
    filename = os.getenv("CLAIMDESK_CODE_REFERENCE")
    if not filename:
        return []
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
