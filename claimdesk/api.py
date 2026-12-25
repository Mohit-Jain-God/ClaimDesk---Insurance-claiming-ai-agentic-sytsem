from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from .analysis import Inputs, Result, analyze
from .cases import router as cases
from .documents import Document
from .insurers import router as insurers
from .intelligence_api import router
from .provider import ProviderError

app = FastAPI(title="ClaimDesk", docs_url=None, redoc_url=None)
MAX_FILE = 5 * 1024 * 1024
app.include_router(router)
app.include_router(cases)
app.include_router(insurers)


@app.middleware("http")
async def bound_intelligence_requests(request, call_next):
    if request.url.path.startswith(
        ("/api/intelligence", "/api/cases")
    ) and request.method in ("POST", "DELETE"):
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
            "localhost",
            "::1",
        }:
            return JSONResponse({"detail": "Use the local workspace."}, status_code=403)
    return await call_next(request)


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
