from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from pydantic import ValidationError
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import UploadFile

from .analysis import Inputs, Result, analyze
from .documents import Document

app = FastAPI(title="ClaimDesk", docs_url=None, redoc_url=None)
MAX_FILE = 5 * 1024 * 1024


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
