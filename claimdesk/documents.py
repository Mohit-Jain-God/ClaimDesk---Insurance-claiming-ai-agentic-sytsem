"""Read bounded, synthetic assessment statements. Never execute document content."""

import io
import os
import re
import shutil
import subprocess
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path
from threading import Lock
from time import monotonic
from typing import Literal

import pymupdf
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel

from .money import normalize as parse_inr

__all__ = ["Document", "Evidence", "extract", "ocr", "pages", "parse_inr"]

MAX_PAGES = 6
MAX_PIXELS = 12_000_000
PDF = "application/pdf"
TYPES = {"image/jpeg": "JPEG", "image/png": "PNG"}
LABELS = {
    "eligible": "Eligible amount",
    "primary": "Primary paid",
    "secondary": "Secondary normal",
}
LINE = re.compile(
    r"^(eligible (?:amount|bill|expense)|primary (?:paid|payment)|secondary normal(?: benefit)?)\s*[:=]\s*(.*)$",
    re.IGNORECASE,
)
# PyMuPDF cannot be used concurrently by multiple threads.
_reader = Lock()


@dataclass(frozen=True)
class Document:
    mime: str
    data: bytes


class Evidence(BaseModel):
    field: Literal["eligible", "primary", "secondary"]
    paise: int
    method: Literal["PDF text", "OCR", "Manual"]
    document: int | None = None
    page: int | None = None
    line: str


def align_photo(image: Image.Image) -> Image.Image:
    """Deskew a photographed page only when a strong linear paper edge is visible."""
    from math import atan, degrees

    import numpy as np

    gray = ImageOps.exif_transpose(image).convert("L")
    if min(gray.size) < 280:
        return gray
    # The paper must be lighter than the surround over most of its width.
    w, h = gray.size
    x = np.linspace(w // 8, 7 * w // 8, 51).astype(int)
    strip = np.asarray(gray.crop((0, 0, w, h // 6)))[:, x]
    if np.median(strip[0]) >= 150:
        return gray
    light = strip > 198
    if not light.any(axis=0).all():
        return gray
    y = light.argmax(axis=0)
    slope, intercept = np.polyfit(x, y, 1)
    angle = degrees(atan(slope))
    if not 0.45 <= abs(angle) <= 6 or np.median(abs(y - (slope * x + intercept))) > 1.4:
        return gray
    # A dark strip left at the edge can be interpreted as another text line.
    aligned = gray.rotate(angle, Image.Resampling.BICUBIC, expand=True, fillcolor=0)
    bounds = aligned.point(lambda p: 255 if p > 198 else 0).getbbox()
    if bounds:
        left, top, right, bottom = bounds
        if right - left >= w * 0.8 and bottom - top >= h * 0.8:
            return aligned.crop(bounds)
    return gray


def ocr(image: Image.Image, deadline: float) -> str:
    executable = os.getenv("TESSERACT_CMD") or shutil.which("tesseract")
    if not executable:
        executable = str(
            Path(os.getenv("ProgramFiles", "C:/Program Files"))
            / "Tesseract-OCR/tesseract.exe"
        )
    buf = io.BytesIO()
    ImageOps.autocontrast(align_photo(image)).save(buf, "PNG")
    try:
        result = subprocess.run(
            [executable, "stdin", "stdout", "-l", "eng", "--psm", "6"],
            input=buf.getvalue(),
            env={
                "OMP_THREAD_LIMIT": "1",
                **{
                    k: v
                    for k, v in os.environ.items()
                    if k.upper()
                    not in {"GEMINI_API_KEY", "GOOGLE_API_KEY", "OMP_THREAD_LIMIT"}
                },
            },
            capture_output=True,
            check=True,
            timeout=min(8, max(0.01, deadline - monotonic())),
        )
    except subprocess.TimeoutExpired:
        raise ValueError("Scan timed out. Try a smaller, clearer document.") from None
    except (OSError, subprocess.CalledProcessError):
        raise ValueError(
            "OCR is unavailable. Check Tesseract or use a text PDF."
        ) from None
    return result.stdout.decode("utf-8", errors="replace")


def pages(doc: Document, remaining: int, deadline: float) -> Iterator[tuple[str, str]]:
    if doc.mime in TYPES:
        with Image.open(io.BytesIO(doc.data), formats=[TYPES[doc.mime]]) as image:
            if (
                image.width * image.height > MAX_PIXELS
                or getattr(image, "n_frames", 1) != 1
            ):
                raise ValueError("Use a single image up to 12 megapixels.")
            yield "OCR", ocr(image, deadline)
        return
    if doc.mime != PDF or not doc.data.startswith(b"%PDF-"):
        raise ValueError("Choose a valid PDF, PNG or JPEG.")
    with pymupdf.open(stream=doc.data, filetype="pdf") as pdf:
        if pdf.needs_pass or not pdf.page_count:
            raise ValueError("Use a readable, unlocked PDF.")
        if pdf.page_count > remaining:
            raise ValueError("Use at most six pages in total.")
        for page in pdf:
            text = page.get_text()
            if text.strip():
                yield "PDF text", text
            else:
                width, height = page.rect.width, page.rect.height
                if max(width, height) > 4000 or width * height * 4 > MAX_PIXELS:
                    raise ValueError("Scanned page is too large. Reduce the page size.")
                pix = page.get_pixmap(dpi=144, colorspace=pymupdf.csGRAY)
                yield (
                    "OCR",
                    ocr(
                        Image.frombytes("L", (pix.width, pix.height), pix.samples),
                        deadline,
                    ),
                )


def extract(documents: list[Document]) -> list[Evidence]:
    if not _reader.acquire(timeout=2):
        raise ValueError("Another document is being read. Please retry shortly.")
    try:
        return _read_all(documents, monotonic() + 20)
    except (
        pymupdf.FileDataError,
        UnidentifiedImageError,
        Image.DecompressionBombError,
        OSError,
        RuntimeError,
        SyntaxError,
        OverflowError,
    ):
        raise ValueError(
            "Unreadable document. Check its format and try a clearer copy."
        ) from None
    finally:
        _reader.release()


def _read_all(documents: list[Document], deadline: float) -> list[Evidence]:
    evidence: list[Evidence] = []
    remaining = MAX_PAGES
    for number, doc in enumerate(documents, 1):
        if not remaining:
            raise ValueError("Use at most six pages in total.")
        if doc in documents[: number - 1]:
            raise ValueError("Duplicate document. Remove the extra copy.")
        for page, (method, text) in enumerate(pages(doc, remaining, deadline), 1):
            remaining -= 1
            if monotonic() > deadline or len(text) > 100_000:
                raise ValueError(
                    "Document processing limit exceeded. Try a smaller file."
                )
            start = len(evidence)
            for raw in text.splitlines():
                line = raw.strip()
                match = LINE.fullmatch(line)
                if match:
                    field = match[1].lower().split()[0]
                    if any(e.document == number and e.field == field for e in evidence):
                        raise ValueError(
                            f"Repeated {LABELS[field]} in document {number}. Check for duplicates."
                        )
                    evidence.append(
                        Evidence(
                            field=field,
                            paise=parse_inr(match[2]),
                            method=method,
                            document=number,
                            page=page,
                            line=line,
                        )
                    )
            if len(evidence) == start:
                raise ValueError(
                    f"Document {number}, page {page} has no readable assessment fields. "
                    "Check the required labels under How it works."
                )
    return evidence
