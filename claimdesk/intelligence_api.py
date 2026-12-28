"""Request boundaries for Stage 2. Each operation is explicit and stateless except policy indexing."""

import json
import re
from time import perf_counter
from typing import Annotated, Literal
from uuid import uuid4

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response
from pydantic import Field
from starlette.concurrency import run_in_threadpool

from . import policy_qa
from .coding import suggest
from .contracts import CoverageFinding, DocumentResult, IntentResult, PolicyExplanation
from .documents import Document
from .intake import ALIASES, Proposal, inspect_documents
from .intent import Intent, grounded_intent
from .policy import Metadata, catalog, ingest, original
from .provider import Config, Gemini, ProviderError, Strict
from .records import active, policy_db
from .tools import invoke

router = APIRouter(prefix="/api/intelligence")
Mode = Literal["local", "live"]


class Question(Strict):
    question: str = Field(min_length=1, max_length=500)
    mode: Mode = "local"
    consent: bool = False


class PolicyQuestion(Question):
    edition: str = Field(pattern=r"^[a-f0-9]{64}$")


class Selection(Strict):
    indices: list[int] = Field(max_length=3)


@router.get("/status")
def status():
    cfg = Config.environment()
    return {
        "local": True,
        "live_configured": bool(
            cfg.enabled and cfg.key.get_secret_value() and cfg.model
        ),
        "default_mode": "local",
    }


@router.post("/intent", response_model=IntentResult)
async def intent(query: Question):

    if query.mode == "live" and not query.consent:
        raise HTTPException(503, "Live processing requires consent.")
    if query.mode == "live":
        result, trace = await Gemini(Config.environment()).generate(
            "intent", query.question, Intent, consent=query.consent
        )
    else:
        classified, trace = await invoke(
            "classify_intent",
            {"text": query.question},
            allowed=frozenset({"classify_intent"}),
        )
        return {"intent": classified, "trace": trace}
    return {"intent": grounded_intent(result, query.question), "trace": trace}


async def upload(file, limit):
    if file.size is None or file.size > limit:
        raise HTTPException(413, "File exceeds size limit.")
    return Document(file.content_type or "", await file.read(limit + 1))


@router.post("/documents", response_model=DocumentResult)
async def documents(
    files: Annotated[list[UploadFile], File()],
    mode: Annotated[Mode, Form()] = "local",
    consent: Annotated[bool, Form()] = False,
):
    if mode == "live" and not consent:
        raise HTTPException(403, "Select the document consent option first.")
    if not 1 <= len(files) <= 3:
        raise HTTPException(413, "Choose up to three files.")
    batch = [
        (
            (f.filename or "file").replace("\\", "/").split("/")[-1][:180],
            await upload(f, 5 * 1024**2),
        )
        for f in files
    ]
    start = perf_counter()
    records = await run_in_threadpool(inspect_documents, batch)
    traces = [
        {
            "tool": "inspect_documents",
            "agent": "Document intake",
            "request_id": str(uuid4()),
            "mode": "local",
            "latency_ms": round((perf_counter() - start) * 1000),
            "validation": "review"
            if any(r.issues for r in records)
            else "fields checked",
        }
    ]
    if mode == "live":
        if len(records) != 1:
            raise ValueError("Select one document for a live review.")
        r = records[0]
        doc = batch[0][1]
        proposal, trace = await Gemini(Config.environment()).generate(
            "vision",
            "Extract visible evidence for: " + ", ".join(ALIASES),
            Proposal,
            media=(doc.mime, doc.data),
            consent=consent,
        )
        traces.append(trace)
        for f in proposal.facts:
            if (
                f.field not in ALIASES
                or f.page > len(r.pages)
                or not f.quote.strip()
                or not f.value.strip()
                or f.quote not in r.pages[f.page - 1]
                or f.value not in f.quote
            ):
                r.issues.append(
                    "Vision proposed an unverified field. Check the original page."
                )
            elif not any(
                (x.field, x.value, x.page) == (f.field, f.value, f.page)
                for x in r.fields
            ):
                # Independent evidence matching proves the text exists, not the clinical interpretation.
                r.issues.append(
                    f"Review vision suggestion on page {f.page}: {f.field} = {f.value}"
                )
    return {
        "mode": mode,
        "records": records,
        "coding_suggestions": [] if active() else suggest(records),
        "traces": traces,
        "review_required": any(r.issues for r in records),
    }


@router.get("/policies")
def policies():
    return catalog(policy_db())


@router.post("/policies")
async def index_policy(
    file: Annotated[UploadFile, File()],
    insurer: Annotated[str, Form(min_length=1, max_length=120)],
    product: Annotated[str, Form(min_length=1, max_length=120)],
    version: Annotated[str, Form(min_length=1, max_length=64)],
):
    doc = await upload(file, 10 * 1024**2)
    if doc.mime != "application/pdf":
        raise ValueError("Use a policy PDF.")
    meta = Metadata(
        profile="uploaded",
        insurer=insurer,
        product=product,
        version=version,
        title=(file.filename or "Policy PDF")[:180],
    )
    key = await run_in_threadpool(ingest, doc.data, meta, policy_db())
    return {"edition": key}


class PolicyReviewFailure(Strict):
    detail: str
    local: CoverageFinding


@router.post(
    "/policy-answer",
    response_model=CoverageFinding,
    responses={503: {"model": PolicyReviewFailure}},
)
async def policy_answer(query: PolicyQuestion):
    if query.mode == "live" and not query.consent:
        raise HTTPException(403, "Select the policy consent option first.")
    result = await run_in_threadpool(
        policy_qa.prepare, query.edition, query.question, policy_db()
    )
    if query.mode == "live" and result["evidence"]:
        pool = result["evidence"]
        try:
            explanation, trace = await Gemini(Config.environment()).generate(
                "explain_policy",
                json.dumps(
                    {
                        "question": query.question,
                        "passages": [" ".join(e["quote"].split()) for e in pool],
                    },
                    ensure_ascii=False,
                ),
                PolicyExplanation,
                consent=query.consent,
            )
            points = policy_qa.check_points(explanation, pool)
        except ProviderError:
            # Only the verified local result from this request can survive failure.
            failure = PolicyReviewFailure(
                detail="Gemini couldn’t provide a verified explanation. Showing the local policy search.",
                local=CoverageFinding.model_validate(result),
            )
            return JSONResponse(
                status_code=503, content=failure.model_dump(mode="json")
            )
        trace["validation"] = "quoted spans checked"
        result.update(mode="live", trace=trace, points=points)
    return result


@router.get("/policies/{edition}/source")
def source(edition: str):
    if not re.fullmatch(r"[a-f0-9]{64}", edition):
        raise HTTPException(404, "Unknown edition")
    return Response(
        original(edition, policy_db()),
        media_type="application/pdf",
        headers={
            "Content-Disposition": "inline; filename=policy.pdf",
            "Content-Security-Policy": "sandbox",
            "X-Content-Type-Options": "nosniff",
        },
    )
