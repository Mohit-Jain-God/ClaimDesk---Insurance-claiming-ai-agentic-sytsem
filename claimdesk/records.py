"""User-supplied benefits only. No fixture lookups or persistence of patient files."""

import os
from pathlib import Path
from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Request
from pydantic import Field, TypeAdapter, ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from .analysis import Inputs, analyze
from .documents import Document
from .intake import inspect_documents
from .provider import Strict

router = APIRouter(prefix="/api/records")


def active():
    return os.getenv("CLAIMDESK_RECORDS") == "1"


def records_directory():
    return Path(
        os.getenv(
            "CLAIMDESK_RECORDS_DIR",
            str(Path(__file__).resolve().parents[1] / "local-output/records"),
        )
    )


def policy_db():
    return records_directory() / "policies.sqlite" if active() else None


class Entry(Strict):
    confirmed: Literal[True]
    eligible: str = Field(min_length=1, max_length=32)
    primary: str = Field(min_length=1, max_length=32)
    secondary: str = Field(min_length=1, max_length=32)


Entries = Annotated[list[Entry], Field(min_length=1, max_length=6)]


def evaluate(entries, files):
    batch = [(name, doc) for _, name, doc in files]
    records = inspect_documents(batch, defer_identity=True) if batch else []
    from .intake import clinical_issues

    results = []
    for i, entry in enumerate(entries):
        group = [
            r for r, (index, _, _) in zip(records, files, strict=True) if index == i
        ]
        problems = list(
            clinical_issues((f.field, f.value) for r in group for f in r.fields)
        )
        members = {
            f.value.casefold() for r in group for f in r.fields if f.field == "member"
        }
        # Unknown layouts can be reviewed manually. Never ignore contradictory
        # evidence, unreadable pages or duplicate bills.
        problems.extend(
            msg
            for r in group
            for msg in r.issues
            if msg
            not in {
                "Document type needs review.",
                "No recognized labelled fields. Request confirmation.",
            }
        )
        if len(members) > 1 or problems:
            raise ValueError(
                f"Entry {i + 1} needs review. "
                + (problems[0] if problems else "Conflicting member IDs.")
            )
        inputs = Inputs(
            question="How much do I owe?", **entry.model_dump(exclude={"confirmed"})
        )
        result = analyze(inputs, [])
        seen = set()
        keys = {
            "eligible": "eligible_paise",
            "primary": "primary_paid_paise",
            "secondary": "secondary_normal_paise",
        }
        for r in group:
            for f in r.fields:
                if f.field in keys:
                    if f.field in seen or f.paise != getattr(
                        result.ledger, keys[f.field]
                    ):
                        raise ValueError(
                            f"Entry {i + 1} has a duplicate or conflicting {f.field} amount on document {r.document}, page {f.page}."
                        )
                    seen.add(f.field)
        results.append(result)
    totals = {
        k: sum(getattr(result.ledger, k) for result in results)
        for k in type(results[0].ledger).model_fields
    }
    return {"estimates": results, "totals": totals}


@router.post("/estimate")
async def estimate(request: Request):
    async with request.form(max_files=3, max_fields=1, max_part_size=16000) as form:
        try:
            entries = TypeAdapter(Entries).validate_json(form["entries"], strict=True)
        except (ValidationError, KeyError, TypeError):
            raise HTTPException(
                422, "Confirm the three amounts for every entry."
            ) from None
        files = []
        for key, item in form.multi_items():
            if key == "entries" and isinstance(item, str):
                continue
            if (
                key not in {f"files{i}" for i in range(len(entries))}
                or not isinstance(item, UploadFile)
                or item.content_type
                not in {"image/png", "image/jpeg", "application/pdf"}
                or not 0 < (item.size or 0) <= 5 * 1024**2
            ):
                raise HTTPException(
                    422, "Use one to three PDFs, PNGs or JPEGs up to 5 MB each."
                )
            files.append(
                (int(key[5:]), "record", Document(item.content_type, await item.read()))
            )
        return await run_in_threadpool(evaluate, entries, files)
