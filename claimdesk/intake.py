"""Evidence-first extraction for synthetic records. Output is a review preview."""

import io
import re
from collections import defaultdict
from datetime import date
from time import monotonic

import pymupdf
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import Field, field_validator

from .documents import MAX_PAGES, MAX_PIXELS, TYPES, Document, _reader, ocr, pages
from .intent import normalize
from .provider import Strict

TYPES_BY_TEXT = [
    ("settlement_letter", "settlement letter|settlement advice"),
    ("insurance_card", "insurance card|membership card"),
    ("policy", "policy wording|policy prospectus"),
    ("discharge_summary", "discharge summary"),
    ("mri_report", "mri report|magnetic resonance"),
    ("prescription", "prescription"),
    ("diagnostic_report", "diagnostic report|laboratory report"),
    ("surgery_estimate", "surgery estimate|cost estimate"),
    ("physiotherapy_invoice", "physiotherapy (?:bill|invoice)"),
    ("itemized_bill", "itemized bill|itemised bill"),
    ("hospital_invoice", "hospital invoice|hospital bill|invoice number|invoice no"),
]
ALIASES = {
    "patient": "patient name|patient",
    "patient_id": "patient id|uhid",
    "hospital": "hospital|facility",
    "invoice": "invoice no\\.?|invoice number|bill no\\.?",
    "invoice_date": "invoice date|bill date",
    "admission": "admission date",
    "discharge": "discharge date",
    "procedure_date": "procedure date",
    "doctor": "doctor|consultant",
    "diagnosis": "diagnosis",
    "symptoms": "symptoms",
    "procedure": "procedure|treatment",
    "site": "site|anatomical location",
    "findings": "findings|impression",
    "prescribed": "prescribed treatment|medication",
    "code": "documented code|procedure code|icd code",
    "member": "member id",
    "policy_number": "policy number",
    "insurer": "insurer",
    "gross": "gross amount|subtotal",
    "tax": "tax|gst",
    "discount": "discount",
    "advance": "advance paid|advance",
    "net": "net amount|grand total|invoice total",
    "outstanding": "outstanding balance|balance due",
    "estimate": "estimated cost|estimate amount",
    "eligible": "eligible amount",
    "primary": "primary paid",
    "secondary": "secondary normal",
    "currency": "currency",
}
FIELD_RX = re.compile(
    r"^("
    + "|".join(f"(?P<{k}>{v})" for k, v in ALIASES.items())
    + r")(?:\s*(?::|=|\|)\s*|[ \t]{2,}|\n)(.+?)\s*$",
    re.IGNORECASE,
)
MONEY = {
    "gross",
    "tax",
    "discount",
    "advance",
    "net",
    "outstanding",
    "estimate",
    "eligible",
    "primary",
    "secondary",
}
DATES = {"invoice_date", "admission", "discharge", "procedure_date"}
LABEL = re.compile("(?:" + "|".join(ALIASES.values()) + ")", re.IGNORECASE)


def field_lines(text):
    lines = text.splitlines()
    i = 0
    while i < len(lines):
        if (
            LABEL.fullmatch(lines[i].strip())
            and i + 1 < len(lines)
            and not LABEL.fullmatch(lines[i + 1].strip())
            and not FIELD_RX.fullmatch(lines[i + 1].strip())
        ):
            yield lines[i] + "\n" + lines[i + 1]
            i += 2
        else:
            yield lines[i]
            i += 1


def field_count(text):
    return sum(bool(FIELD_RX.fullmatch(line.strip())) for line in field_lines(text))


class QuotedField(Strict):
    field: str
    value: str
    page: int = Field(ge=1)
    quote: str


class Fact(QuotedField):
    method: str
    paise: int | None = None


class Proposal(Strict):
    facts: list[QuotedField]

    @field_validator("facts")
    @classmethod
    def bounded_output(cls, facts: list[QuotedField]) -> list[QuotedField]:
        # Enforce the bound here to avoid expanding Gemini's nested JSON grammar.
        if len(facts) > 100:
            raise ValueError("Too many proposed fields")
        return facts


class Item(Strict):
    label: str
    quantity: int = Field(ge=1, le=10000)
    unit_paise: int
    amount_paise: int
    page: int
    quote: str


class Record(Strict):
    document: int
    filename: str
    kind: str
    fields: list[Fact]
    items: list[Item]
    issues: list[str]
    trace: list[str]
    pages: list[str]


def read_pages(doc: Document, limit: int, deadline: float, *, retry=True):
    if not _reader.acquire(timeout=2):
        raise ValueError("Document reader busy. Retry shortly.")
    try:
        result = []
        for method, text in pages(doc, limit, deadline):
            if len(text) > 100000 or monotonic() > deadline:
                raise ValueError("Page budget exceeded")
            trace = [method]
            if retry and field_count(text) == 0 and doc.mime in TYPES:
                with Image.open(
                    io.BytesIO(doc.data), formats=[TYPES[doc.mime]]
                ) as image:
                    if image.width * image.height > MAX_PIXELS:
                        raise ValueError("Image exceeds size limit")
                    alternate = ImageOps.autocontrast(image.convert("L")).point(
                        lambda x: 255 if x > 160 else 0
                    )
                    if image.height > image.width * 1.6:
                        alternate = alternate.transpose(Image.Transpose.ROTATE_270)
                        trace.append(
                            "Tried clockwise rotation on tall image with no recognized fields"
                        )
                    other = ocr(alternate, deadline)
                trace.append(
                    "Retried image with no recognized fields using thresholding"
                )
                if field_count(other) > field_count(text) or (
                    not text.strip() and other.strip()
                ):
                    text = other
                    trace.append("Additional text evidence recovered")
            result.append((method, text, trace))
        return result
    except (
        OSError,
        RuntimeError,
        pymupdf.FileDataError,
        UnidentifiedImageError,
        Image.DecompressionBombError,
    ) as exc:
        raise ValueError("Unreadable document. Upload a clearer copy.") from exc
    finally:
        _reader.release()


def inspect_documents(files: list[tuple[str, Document]]) -> list[Record]:
    if not 1 <= len(files) <= 3:
        raise ValueError("Choose one to three files")
    result = []
    remaining = MAX_PAGES
    deadline = monotonic() + 24
    for number, (name, doc) in enumerate(files, 1):
        if remaining < 1:
            raise ValueError("Six-page batch limit exceeded")
        source = read_pages(doc, remaining, deadline)
        remaining -= len(source)
        texts = [s[1] for s in source]
        content = "\n".join(texts)
        kind = next(
            (k for k, p in TYPES_BY_TEXT if re.search(p, content, re.IGNORECASE)),
            "unknown",
        )
        record = Record(
            document=number,
            filename=name,
            kind=kind,
            fields=[],
            items=[],
            issues=[],
            trace=[],
            pages=texts,
        )
        seen = set()
        for page, (method, text, trace) in enumerate(source, 1):
            record.trace.extend(f"Page {page}: {event}" for event in trace)
            canonical = " ".join(text.lower().split())
            if canonical in seen:
                record.issues.append(f"Repeated page {page}. Check duplicate expenses.")
            seen.add(canonical)
            if not canonical:
                record.issues.append(
                    f"Page {page} unreadable. Supply a clearer document."
                )
            for line in field_lines(text):
                match = FIELD_RX.fullmatch(line.strip())
                if match:
                    field = next(k for k, v in match.groupdict().items() if v)
                    value = match.groups()[-1].strip()
                    fact = Fact(
                        field=field, value=value, page=page, quote=line, method=method
                    )
                    try:
                        if field in MONEY:
                            fact.paise = normalize(value)
                        if field in DATES:
                            date.fromisoformat(value)
                    except ValueError:
                        record.issues.append(f"Verify {field} on page {page}.")
                    record.fields.append(fact)
                elif m := re.fullmatch(
                    r"(.+?)\s*\|\s*(\d+)\s*\|\s*([^|]+)\|\s*([^|]+)", line
                ):
                    try:
                        item = Item(
                            label=m[1].strip(),
                            quantity=int(m[2]),
                            unit_paise=normalize(m[3]),
                            amount_paise=normalize(m[4]),
                            page=page,
                            quote=line,
                        )
                        record.items.append(item)
                        if item.quantity * item.unit_paise != item.amount_paise:
                            record.issues.append("Line item does not reconcile.")
                    except ValueError:
                        record.issues.append("Verify line item quantity and prices.")
        validate_record(record)
        result.append(record)
    cross_check(result)
    return result


def validate_record(record):
    groups = defaultdict(list)
    for fact in record.fields:
        groups[fact.field].append(fact)
    if any(
        f.value.casefold() not in {"inr", "rs", "rs.", "₹", "indian rupees"}
        for f in groups.get("currency", [])
    ):
        record.issues.append("Unsupported currency. Verify the original amounts.")
        for f in record.fields:
            f.paise = None
        record.items.clear()
    for field, items in groups.items():
        if (
            field in MONEY | DATES | {"patient", "patient_id", "invoice"}
            and len({f.value for f in items}) > 1
        ):
            record.issues.append(f"Conflicting {field}.")
    amounts = {k: v[0].paise for k, v in groups.items() if v[0].paise is not None}
    if (
        record.items
        and "gross" in amounts
        and sum(i.amount_paise for i in record.items) != amounts["gross"]
    ):
        record.issues.append("Line items do not match gross amount.")
    if {"gross", "net"} <= amounts.keys() and amounts["gross"] + amounts.get(
        "tax", 0
    ) - amounts.get("discount", 0) != amounts["net"]:
        record.issues.append("Gross, tax and discount do not reconcile to net.")
    if {"advance", "outstanding", "net"} <= amounts.keys() and amounts["net"] - amounts[
        "advance"
    ] != amounts["outstanding"]:
        record.issues.append("Hospital balance does not reconcile.")
    dates = {k: v[0].value for k, v in groups.items() if k in DATES}
    if dates.get("admission", "") > dates.get("discharge", "9999") or (
        "procedure_date" in dates
        and not dates.get("admission", "")
        <= dates["procedure_date"]
        <= dates.get("discharge", "9999")
    ):
        record.issues.append("Verify treatment dates.")
    if not record.fields:
        record.issues.append("No recognized labelled fields. Request confirmation.")
    if record.kind == "unknown":
        record.issues.append("Document type needs review.")


def cross_check(records):
    names = set()
    sites = defaultdict(set)
    seen = {}
    for r in records:
        fields = {f.field: f.value.casefold() for f in r.fields}
        if "patient" in fields:
            names.add(fields["patient"])
        for f in r.fields:
            if f.field in {"procedure", "findings", "diagnosis", "site"}:
                for side, site in re.findall(
                    r"\b(left|right)\s+(knee|hip|shoulder|ankle|arm|leg)\b",
                    f.value.lower(),
                ):
                    sites[site].add(side)
        keys = [("content", " ".join(" ".join(r.pages).casefold().split()))]
        if "invoice" in fields:
            keys.append(("invoice", fields["invoice"]))
        for key in keys:
            if key in seen:
                msg = "Possible duplicate document or invoice. Verify both sources."
                for other in (r, seen[key]):
                    if msg not in other.issues:
                        other.issues.append(msg)
            seen[key] = r
    for r in records:
        if len(names) > 1:
            r.issues.append("Multiple patient identities. Separate records for review.")
        if any(len(sides) > 1 for sides in sites.values()):
            r.issues.append(
                "Conflicting anatomical laterality. Verify original reports."
            )
