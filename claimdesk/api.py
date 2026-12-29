import os
from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from . import assistance, document_review, group, guided, records
from .analysis import Inputs, Result, analyze
from .cases import Store
from .cases import router as cases
from .documents import Document
from .insurers import router as insurers
from .intelligence_api import router
from .planning import Request as Analysis
from .provider import ProviderError
from .workspace import router as workspace

app = FastAPI(title="ClaimDesk", docs_url=None, redoc_url=None)
MAX_FILE = 5 * 1024 * 1024
app.include_router(router)
app.include_router(records.router)
app.include_router(assistance.router)
app.include_router(guided.router)
app.include_router(document_review.router)
app.include_router(group.router)
app.include_router(cases)
app.include_router(workspace)
app.include_router(insurers)


def demo():
    return os.getenv("CLAIMDESK_DEMO") == "1"


@app.get("/health")
def health():
    return {
        "status": "ok",
        "demo": demo(),
        "records": records.active(),
        "guided": records.active(),
        "document_review": records.active(),
    }


@lru_cache(maxsize=1)
def example():
    """Only a fixed, locally evaluated example may cross the demo boundary."""
    with TemporaryDirectory() as directory:
        db = Store(Path(directory))
        try:
            key = str(uuid4())
            req = Analysis.model_validate(
                {
                    "question": "How much will I pay?",
                    "sample": True,
                    "entries": [
                        {
                            "member_id": "M101",
                            "treatment": "physiotherapy",
                            "bill": {"gross": 3000000},
                        },
                        {
                            "member_id": "M102",
                            "treatment": "ACL reconstruction",
                            "bill": {"gross": 45000000},
                        },
                    ],
                }
            )
            db.claim(key, -1)
            db.execute(key, req)
            view = db.snapshot(key)
            if view["status"] != "COMPLETED":
                raise HTTPException(503, "Example unavailable.")
            return {k: view[k] for k in ("sources", "output", "totals")}
        finally:
            db.conn.close()


@app.get("/api/demo")
def public_example():
    if not demo():
        raise HTTPException(404)
    return example()


@app.middleware("http")
async def bound_intelligence_requests(request, call_next):
    path = request.url.path
    if records.active():
        host = request.url.hostname
        origin = request.headers.get("origin")
        if (
            host not in {"localhost", "127.0.0.1", "127.0.0.2", "::1"}
            or (origin and origin != str(request.base_url).rstrip("/"))
            or request.headers.get("sec-fetch-site") == "cross-site"
        ):
            return JSONResponse({"detail": "Use the local workspace."}, status_code=403)
        if (
            not (
                path in {"/", "/index.html", "/health", "/mark.svg", "/illustration.svg", "/api/analyze"}
                or path.startswith(("/api/records/", "/api/intelligence/", "/assets/"))
            )
            or ".." in path
            or "\\" in path
            or path.startswith("/assets/Legacy-")
        ):
            return JSONResponse(
                {"detail": "Unavailable in records mode."}, status_code=404
            )
    elif path.startswith("/api/records/"):
        return JSONResponse({"detail": "Use the records workspace."}, status_code=404)
    if demo() and not (
        request.method in {"GET", "HEAD"}
        and (
            path in {"/", "/index.html", "/health", "/api/demo", "/mark.svg"}
            or path.startswith("/assets/")
        )
    ):
        return JSONResponse({"detail": "Synthetic read-only demo."}, status_code=403)
    if path.startswith("/api/") and request.method in ("POST", "DELETE"):
        length = request.headers.get(
            "content-length", "0" if request.method == "DELETE" else ""
        )
        if not length.isdecimal() or int(length) > MAX_FILE * 3 + 65536:
            return JSONResponse(
                {"detail": "Request exceeds intake limit."}, status_code=413
            )
        origin = request.headers.get("origin")
        if origin and urlsplit(origin).hostname not in {
            "127.0.0.1",
            "127.0.0.2",
            "localhost",
            "::1",
        }:
            return JSONResponse({"detail": "Use the local workspace."}, status_code=403)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "SAMEORIGIN"
    if path.startswith("/api/") or path in {"/", "/health", "/index.html"}:
        response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(RequestValidationError)
async def validation_failure(request, error):
    # FastAPI's default error includes input values and sometimes the whole body.
    return JSONResponse(
        {"detail": "Check request fields, types and limits."}, status_code=422
    )


@app.exception_handler(ProviderError)
async def provider_failure(request, error):
    return JSONResponse({"detail": str(error)}, status_code=503)


@app.exception_handler(ValueError)
async def invalid_input(request, error):
    return JSONResponse({"detail": str(error)}, status_code=422)


@app.post("/api/analyze")
async def estimate(request: Request) -> Result:
    size = request.headers.get("content-length", "")
    if not size.isdecimal() or int(size) > MAX_FILE * 3 + 65536:
        raise HTTPException(413, "Use up to three files of 5 MB each.")
    documents: list[Document] = []
    fields: dict[str, str] = {}
    async with request.form(max_files=4, max_fields=5, max_part_size=4096) as form:
        for name, item in form.multi_items():
            if isinstance(item, UploadFile):
                if (
                    name != "documents"
                    or len(documents) >= 3
                    or (item.size or 0) > MAX_FILE
                ):
                    raise HTTPException(413, "Use up to three files of 5 MB each.")
                documents.append(Document(item.content_type or "", await item.read()))
            elif name in fields:
                raise HTTPException(422, "Supply each field once.")
            else:
                fields[name] = item
    try:
        inputs = Inputs.model_validate(fields)
    except ValidationError:
        raise HTTPException(
            422, "Check the form and enter a question of 1 to 500 characters."
        ) from None
    try:
        return await run_in_threadpool(analyze, inputs, documents)
    except ValueError as error:
        raise HTTPException(422, str(error)) from None


dist = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if dist.is_dir():
    app.mount("/", StaticFiles(directory=dist, html=True))
