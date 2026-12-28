"""Case-local, single-process SQLite store with atomic revision claims."""

import json
import os
import sqlite3
from contextlib import closing
from pathlib import Path
from threading import Lock
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.types import Command
from pydantic import UUID4, ValidationError
from starlette.datastructures import UploadFile

from .conversation import details, fill, initial, totals
from .planning import Request as Analysis
from .workflow import Workflow, now

router = APIRouter(prefix="/api/cases")
WAIT = ("WAITING_FOR_DOCUMENTS", "WAITING_FOR_CLARIFICATION")


class Store:
    def __init__(self, root: Path, steps=30, retries=2):
        root.mkdir(exist_ok=True, parents=True)
        self.root = root
        self.db = root / "cases.sqlite"
        self.steps = steps
        with closing(self.connect()) as con:
            con.executescript("""
            PRAGMA journal_mode=WAL;
            CREATE TABLE IF NOT EXISTS cases(id TEXT PRIMARY KEY,revision INTEGER,status TEXT);
            CREATE TABLE IF NOT EXISTS events(id INTEGER PRIMARY KEY,case_id TEXT,event TEXT);
            CREATE INDEX IF NOT EXISTS timeline ON events(case_id,id);
            CREATE TABLE IF NOT EXISTS workspace(
                id TEXT PRIMARY KEY, title TEXT, created TEXT, updated TEXT,
                summary TEXT, messages TEXT DEFAULT '[]', scenario TEXT,
                labels TEXT DEFAULT '{}', artifacts TEXT DEFAULT '[]',
                last_revision INTEGER DEFAULT -1);
            """)
        self.conn = sqlite3.connect(
            root / "checkpoints.sqlite", check_same_thread=False
        )
        self.flow = Workflow(root, self.log, SqliteSaver(self.conn), retries)
        # Single local worker. Never replay live requests after an unclean exit.
        with closing(self.connect()) as con:
            for key, rev in con.execute(
                "SELECT id,revision FROM cases WHERE status IN ('CREATED','PROCESSING')"
            ).fetchall():
                state = self.flow.graph.get_state(self.config(key))
                status = state.values.get("status")
                if state.values.get("revision") != rev or not (
                    status == "COMPLETED"
                    and state.values.get("validated")
                    or status in WAIT
                    and state.interrupts
                ):
                    status = "FAILED"
                con.execute("UPDATE cases SET status=? WHERE id=?", (status, key))

    def connect(self):
        return sqlite3.connect(self.db, timeout=10, isolation_level=None)

    def log(self, key, event):
        with closing(self.connect()) as con:
            con.execute(
                "INSERT INTO events(case_id,event) VALUES(?,?)",
                (key, json.dumps(dict(event, case_id=key))),
            )

    def config(self, key):
        return {"configurable": {"thread_id": key}, "recursion_limit": self.steps}

    def claim(self, key, revision, edit=False):
        with closing(self.connect()) as con:
            con.execute("BEGIN IMMEDIATE")
            if revision == -1:
                n = con.execute(
                    "INSERT OR IGNORE INTO cases VALUES(?,0,'CREATED')", (key,)
                ).rowcount
            else:
                n = con.execute(
                    "UPDATE cases SET revision=revision+1,status='PROCESSING' WHERE id=? AND revision=? AND status IN (?,?,?)",
                    (key, revision, *WAIT, "COMPLETED" if edit else WAIT[0]),
                ).rowcount
            if not n:
                raise HTTPException(
                    409, "Case already started or revision no longer waiting."
                )
            con.execute(
                "INSERT OR IGNORE INTO workspace(id,created) VALUES(?,?)", (key, now())
            )
            con.execute(
                "UPDATE workspace SET summary=NULL,scenario=NULL,updated=?,artifacts='[]' WHERE id=?",
                (now(), key),
            )
            con.commit()

    def execute(self, key, req, files=(), revision=-1):
        try:
            with closing(self.connect()) as con:
                con.execute("UPDATE cases SET status='PROCESSING' WHERE id=?", (key,))
            folder = self.root / key
            folder.mkdir(exist_ok=True)
            refs = []
            for mime, raw in files:
                uid = uuid4().hex
                (folder / uid).write_bytes(raw)
                refs.append({"id": uid, "mime": mime})
            fields = {"request": req.model_dump(mode="json"), "uploads": refs}
            if revision >= 0:
                previous = self.flow.graph.get_state(self.config(key))
                if previous.interrupts:
                    payload = Command(resume=fields)
                else:
                    old = previous.values
                    payload = {
                        **fields,
                        "revision": revision + 1,
                        "status": "PROCESSING",
                        "uploads": refs or old["uploads"],
                        "records": [] if refs else old["records"],
                        "candidate": [],
                        "output": {},
                        "validated": False,
                        "corrections": [
                            *old["corrections"],
                            {
                                "revision": revision + 1,
                                "source": "user-confirmed",
                                "replaced_documents": bool(refs),
                                "fields": [
                                    k
                                    for k in fields["request"]
                                    if old["request"].get(k) != fields["request"][k]
                                ],
                            },
                        ],
                    }
            else:
                payload = dict(
                    case_id=key,
                    session_id=uuid4().hex,
                    revision=0,
                    status="CREATED",
                    records=[],
                    corrections=[],
                    **fields,
                )
            result = self.flow.graph.invoke(payload, self.config(key))
            status = result["status"]
        except Exception as e:  # noqa: BLE001 - background boundary must close failed cases without logging inputs
            self.log(
                key,
                {
                    "agent": "Supervisor",
                    "tool": "workflow",
                    "status": "error",
                    "started": now(),
                    "failure": type(e).__name__,
                },
            )
            status = "FAILED"
        with closing(self.connect()) as con:
            con.execute("UPDATE cases SET status=? WHERE id=?", (status, key))
        self.snapshot(key)

    def snapshot(self, key):
        view = self.read(key)
        if not view.get("request") or view["status"] not in (
            *WAIT,
            "COMPLETED",
            "REQUIRES_REVIEW",
        ):
            return view
        view.update(details(view))
        with closing(self.connect()) as con:
            con.execute("BEGIN IMMEDIATE")
            if con.execute(
                "SELECT revision,status FROM cases WHERE id=?", (key,)
            ).fetchone() != (view["revision"], view["status"]):
                return {
                    "case_id": key,
                    "status": "PROCESSING",
                    "events": [],
                    "revision": view["revision"],
                }
            times = [ev["started"] for ev in view["events"]]
            con.execute(
                "INSERT OR IGNORE INTO workspace(id,created,updated) VALUES(?,?,?)",
                (key, min(times, default=now()), max(times, default=now())),
            )
            title, raw, scenario, labels, artifacts, last = con.execute(
                "SELECT title,messages,scenario,labels,artifacts,last_revision FROM workspace WHERE id=?",
                (key,),
            ).fetchone()
            messages = json.loads(raw)
            req = view["request"]
            members = [p[0]["patient"] for p in view.get("sources") or [] if p]
            title = title or (
                " & ".join(members)
                + " · "
                + (
                    "Household"
                    if len(members) > 1
                    else view["resolved"][0]["treatment"] or "Benefits"
                )
                if members
                else req["question"][:70]
            )
            if last != view["revision"]:
                if last >= 0:
                    messages = [
                        {
                            "question": m["question"],
                            "answer": "Superseded by a correction.",
                            "revision": m["revision"],
                        }
                        for m in messages
                    ]
                if (
                    view.get("corrections")
                    and view["corrections"][-1]["replaced_documents"]
                ):
                    labels = "{}"
                messages.append(
                    {
                        "question": req.get("note") or req["question"],
                        "answer": initial(view),
                        "revision": view["revision"],
                        "mode": req["mode"],
                        "clauses": view.get("clauses") or None,
                    }
                )
                summary = {
                    "members": members,
                    "totals": view["totals"],
                    "sample": req.get("sample", False),
                    "pending": messages[-1]["answer"] if view.get("findings") else "",
                    "documents": len(view.get("records") or []),
                }
                con.execute(
                    "UPDATE workspace SET title=?,messages=?,summary=?,labels=?,last_revision=? WHERE id=?",
                    (
                        title,
                        json.dumps(messages),
                        json.dumps(summary),
                        labels,
                        view["revision"],
                        key,
                    ),
                )
            con.commit()
        hypothetical = json.loads(scenario) if scenario else None
        if hypothetical:
            hypothetical["totals"] = totals(hypothetical["ledgers"])
        return dict(
            view,
            title=title,
            messages=messages,
            scenario=hypothetical,
            labels=json.loads(labels),
            artifacts=json.loads(artifacts),
        )

    def read(self, key):
        with closing(self.connect()) as con:
            row = con.execute(
                "SELECT revision,status FROM cases WHERE id=?", (key,)
            ).fetchone()
            if not row:
                raise HTTPException(404, "Unknown case")
            rev, status = row
            events = [
                json.loads(r[0])
                for r in con.execute(
                    "SELECT event FROM events WHERE case_id=? ORDER BY id", (key,)
                )
            ]
        view = {"case_id": key, "revision": rev, "status": status, "events": events}
        if status in ("CANCELLED", "FAILED"):
            return view
        state = self.flow.graph.get_state(self.config(key)).values
        if state.get("revision") != rev:
            return view
        for name in ("session_id", "plan", "model", "corrections", "request"):
            view[name] = state.get(name)
        if status in ("CREATED", "PROCESSING"):
            if events and events[-1].get("retry"):
                view["status"] = "RETRYING"
            elif events and events[-1]["agent"] == "Critic":
                view["status"] = "VALIDATING"
            return view
        for name in (
            "findings",
            "records",
            "document_groups",
            "sources",
            "resolved",
            "clauses",
            "codes",
        ):
            view[name] = state.get(name)
        if status == "COMPLETED" and state.get("validated"):
            view["output"] = state["output"]
        return view


_lock = Lock()
_instance = None


def store():
    global _instance
    with _lock:
        if _instance is None:
            _instance = Store(
                Path(__file__).resolve().parents[1]
                / "local-output"
                / (
                    "cases-stage4"
                    if os.getenv("CLAIMDESK_ISOLATED_DEMO") == "1"
                    else "cases"
                )
            )
        return _instance


@router.post("/{case_id}", status_code=202)
async def submit(
    case_id: UUID4,
    request: Request,
    background: BackgroundTasks,
    db: Annotated[Store, Depends(store)],
):
    files = []
    async with request.form(max_files=3, max_fields=3, max_part_size=20000) as form:
        for name, value in form.multi_items():
            if name != "documents" and (
                name not in {"request", "revision", "edit"}
                or isinstance(value, UploadFile)
                or len(form.getlist(name)) != 1
            ):
                raise HTTPException(
                    422, "Supply each case field once and attach files as documents."
                )
        try:
            req = Analysis.model_validate_json(form["request"])
            revision = int(form.get("revision", -1))
            edit = form.get("edit") == "true"
            if not -1 <= revision < 3:
                raise ValueError
            if req.conversation:
                req = fill(
                    req,
                    req.note or req.question,
                    has_documents=bool(form.getlist("documents")),
                )
        except (ValueError, KeyError, ValidationError, TypeError):
            raise HTTPException(
                422, "Check question, member details and amounts."
            ) from None
        for f in form.getlist("documents"):
            if (
                not isinstance(f, UploadFile)
                or f.content_type not in ("application/pdf", "image/png", "image/jpeg")
                or not 0 < (f.size or 0) <= 5242880
            ):
                raise HTTPException(422, "Supply PDFs, PNGs or JPEGs up to 5 MB each.")
            data = await f.read()
            if not data.startswith(
                {
                    "application/pdf": b"%PDF-",
                    "image/png": b"\x89PNG\r\n\x1a\n",
                    "image/jpeg": b"\xff\xd8\xff",
                }[f.content_type]
            ):
                raise HTTPException(422, "Choose a valid PDF, PNG or JPEG file.")
            files.append((f.content_type, data))
    key = str(case_id)
    db.claim(key, revision, edit)
    background.add_task(db.execute, key, req, files, revision)
    return {"case_id": key, "revision": revision + 1, "status": "PROCESSING"}


@router.get("/{case_id}")
def show(case_id: UUID4, db: Annotated[Store, Depends(store)]):
    return db.snapshot(str(case_id))


@router.post("/{case_id}/explain")
def explain(case_id: UUID4, db: Annotated[Store, Depends(store)]):
    key = str(case_id)
    view = db.snapshot(key)
    if not view.get("output", {}).get("ledgers"):
        raise HTTPException(409, "No validated estimate.")
    return db.flow.call(
        view, "Communication", "explain_saved", lambda: view["output"]["explanations"]
    )


@router.delete("/{case_id}")
def cancel(case_id: UUID4, db: Annotated[Store, Depends(store)]):
    with closing(db.connect()) as con:
        if not con.execute(
            "UPDATE cases SET status='CANCELLED' WHERE id=? AND status IN (?,?)",
            (str(case_id), *WAIT),
        ).rowcount:
            raise HTTPException(409, "Case is not waiting.")
    return {"status": "CANCELLED"}
