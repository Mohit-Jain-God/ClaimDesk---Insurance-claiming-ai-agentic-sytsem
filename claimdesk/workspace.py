"""Local workspace routes. Recheck status, revision and turn at the write boundary."""

import json
from contextlib import closing
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import UUID4, Field, ValidationError

from .benefits import Contract
from .cases import Store, store
from .conversation import Turn, answer
from .intake import TYPES_BY_TEXT
from .workflow import now

router = APIRouter(prefix="/api/cases")
Database = Annotated[Store, Depends(store)]


def lock_current(con, v):
    con.execute("BEGIN IMMEDIATE")
    if con.execute(
        "SELECT revision,status FROM cases WHERE id=?", (v["case_id"],)
    ).fetchone() != (v["revision"], v["status"]):
        raise HTTPException(409, "Analysis changed. Refresh this case.")


@router.get("")
def history(db: Database):
    with closing(db.connect()) as con:
        for (key,) in con.execute(
            "SELECT id FROM cases LEFT JOIN workspace USING(id) WHERE summary IS NULL AND status IN ('COMPLETED','REQUIRES_REVIEW','WAITING_FOR_DOCUMENTS','WAITING_FOR_CLARIFICATION')"
        ).fetchall():
            db.snapshot(key)
        return [
            dict(
                case_id=k,
                status=s,
                title=t or "Analysis " + k[:8],
                created=c,
                updated=u,
                artifacts=json.loads(files or "[]"),
                **(
                    json.loads(data)
                    if data and s not in ("CANCELLED", "FAILED")
                    else {}
                ),
            )
            for k, s, t, c, u, data, files in con.execute(
                "SELECT id,status,title,created,updated,summary,artifacts FROM cases LEFT JOIN workspace USING(id) ORDER BY updated DESC"
            )
        ]


class Metadata(Contract):
    revision: int = Field(ge=0)
    title: str | None = Field(default=None, min_length=1, max_length=80)
    document: int | None = Field(default=None, ge=1, le=3)
    kind: str = Field(default="", max_length=50)


@router.post("/{case_id}/metadata")
def metadata(case_id: UUID4, change: Metadata, db: Database):
    key = str(case_id)
    v = db.snapshot(key)
    if v["revision"] != change.revision:
        raise HTTPException(409, "Refresh before editing.")
    with closing(db.connect()) as con:
        lock_current(con, v)
        if change.title:
            con.execute(
                "UPDATE workspace SET title=?,updated=? WHERE id=?",
                (change.title, now(), key),
            )
        elif (
            change.document
            and change.kind in dict(TYPES_BY_TEXT)
            and change.document <= len(v.get("records") or [])
        ):
            labels = json.loads(
                con.execute(
                    "SELECT labels FROM workspace WHERE id=?", (key,)
                ).fetchone()[0]
            )
            labels[str(change.document)] = change.kind
            con.execute(
                "UPDATE workspace SET labels=?,updated=? WHERE id=?",
                (json.dumps(labels), now(), key),
            )
        else:
            raise HTTPException(422, "Choose a valid title or document type.")
        con.commit()
    return {"saved": True}


@router.get("/{case_id}/source/{number}")
def source(case_id: UUID4, number: int, revision: int, db: Database):
    key = str(case_id)
    v = db.snapshot(key)
    if revision != v["revision"] or not 1 <= number <= len(v.get("records") or []):
        raise HTTPException(404, "Source unavailable.")
    state = db.flow.graph.get_state(db.config(key)).values
    if state["revision"] != revision:
        raise HTTPException(409, "Refresh this record.")
    ref = state["uploads"][number - 1]
    return Response(
        (db.root / key / ref["id"]).read_bytes(),
        media_type=ref["mime"],
        headers={
            "Cache-Control": "no-store",
            "X-Content-Type-Options": "nosniff",
            "Content-Security-Policy": "sandbox",
        },
    )


@router.post("/{case_id}/turn")
def converse(case_id: UUID4, turn: Turn, db: Database):
    key = str(case_id)
    v = db.snapshot(key)
    if (
        "messages" not in v
        or turn.revision != v["revision"]
        or len(v["messages"]) != turn.turn
    ):
        raise HTTPException(409, "Conversation changed. Refresh the analysis.")
    try:
        result, scenario = answer(db.flow, v, turn)
    except (TimeoutError, ValidationError):
        raise HTTPException(
            422, "Check amounts, limits and patient selection, then retry."
        ) from None
    with closing(db.connect()) as con:
        lock_current(con, v)
        if (
            len(
                json.loads(
                    con.execute(
                        "SELECT messages FROM workspace WHERE id=?", (key,)
                    ).fetchone()[0]
                )
            )
            != turn.turn
        ):
            raise HTTPException(409, "Another message arrived. Refresh the analysis.")
        con.execute(
            "UPDATE workspace SET messages=?,scenario=?,updated=? WHERE id=?",
            (
                json.dumps([*v["messages"], result]),
                json.dumps(scenario) if scenario else None,
                now(),
                key,
            ),
        )
        con.commit()
    return db.snapshot(key)


def release(db, key, kind, revision, member=None):
    v = db.snapshot(key)
    if revision is not None and revision != v["revision"]:
        raise HTTPException(409, "Refresh this analysis.")
    if not v.get("totals") or v.get("scenario"):
        raise HTTPException(
            409, "Restore a validated original estimate to generate files."
        )
    if kind in ("primary", "secondary", "reimbursement"):
        choices = [
            (i, o)
            for i, o in enumerate(v["draft_options"])
            if member is None or o["member"] == member
        ]
        if len(choices) != 1:
            raise HTTPException(409, "Select a single member for this draft.")
        i, option = choices[0]
        if option["needed"] or (
            kind == "reimbursement" and not option["reimbursement"]
        ):
            raise HTTPException(
                409, "Supply the required invoice and clinical records first."
            )
        from .conversation import totals

        ledger = v["output"]["ledgers"][i]
        docs = option["documents"]
        v = {
            **v,
            "output": {"ledgers": [ledger]},
            "totals": totals([ledger]),
            "needed": [],
            "resolved": [v["resolved"][i]],
            "sources": [v["sources"][i]],
            "document_groups": [docs],
            "records": [r for r in v["records"] if r["document"] in docs],
            "codes": [c for c in v.get("codes", []) if c["document"] in docs],
        }
    elif member is not None:
        raise HTTPException(409, "Member selection applies only to insurer drafts.")
    return v


def artifact(db, v, kind, data, mime, extension):
    with closing(db.connect()) as con:
        lock_current(con, v)
        files, scenario = con.execute(
            "SELECT artifacts,scenario FROM workspace WHERE id=?", (v["case_id"],)
        ).fetchone()
        if scenario:
            raise HTTPException(409, "Restore the original first.")
        con.execute(
            "UPDATE workspace SET artifacts=? WHERE id=?",
            (json.dumps(sorted(set(json.loads(files) + [kind]))), v["case_id"]),
        )
        con.commit()
    return Response(
        data,
        media_type=mime,
        headers={
            "Content-Disposition": f'attachment; filename="ClaimDesk-{kind}.{extension}"',
            "Cache-Control": "no-store",
        },
    )


@router.get("/{case_id}/pdf/{kind}")
def pdf(
    case_id: UUID4,
    kind: Literal[
        "primary", "secondary", "report", "summary", "checklist", "reimbursement"
    ],
    db: Database,
    revision: int | None = None,
    member: str | None = None,
):
    from .outputs import document

    v = release(db, str(case_id), kind, revision, member)
    return artifact(db, v, kind, document(v, kind), "application/pdf", "pdf")


@router.get("/{case_id}/transcripts")
def transcripts(case_id: UUID4, db: Database, revision: int):
    from .speech import script, voices

    v = release(db, str(case_id), "audio", revision)
    return {k: script(v["totals"], k, bool(v["needed"])) for k in voices()}


@router.get("/{case_id}/audio/{language}")
def audio(
    case_id: UUID4,
    language: Literal["en", "hi", "mr"],
    db: Database,
    revision: int | None = None,
):
    from .speech import script, synthesize

    v = release(db, str(case_id), "audio", revision)
    return artifact(
        db,
        v,
        language,
        synthesize(script(v["totals"], language, bool(v["needed"])), language),
        "audio/wav",
        "wav",
    )
