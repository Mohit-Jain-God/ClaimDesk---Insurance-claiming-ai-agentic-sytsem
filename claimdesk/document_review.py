"""Local document checks. No claims, decisions, account lookups or saved files."""

import json
import re
from collections import defaultdict
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, UploadFile
from starlette.concurrency import run_in_threadpool

from .bill_summary import RECEIPT, summary_evidence
from .documents import Document, parse_inr
from .finance import hospital_balance
from .intake import Item, field_lines, inspect_documents

router = APIRouter(prefix="/api/records")
REASON = re.compile(
    r"^(?:(?:claim\s+)?(?:reason(?:s)?(?: for (?:claim )?(?:denial|rejection|repudiation))?|(?:denial|rejection|repudiation) reason|grounds for rejection)\s*[:\-]|"
    r".{0,80}\b(?:rejected|denied|declined|repudiated)\s+(?:as |due to |because |for |on account of ))\s*(.*)$",
    re.IGNORECASE,
)
DECISION = re.compile(
    r"\b(?:denied|declined|rejected|repudiated|denial|rejection|repudiation)\b",
    re.IGNORECASE,
)
REQUEST = re.compile(
    r"\b(?:missing|incomplete|not (?:supplied|received|provided|submitted)|"
    r"(?:please|kindly|must|requested to) (?:provide|send|supply|submit|share|upload)|"
    r"(?:awaiting|pending|require[sd]?) (?:the |your )?(?:documents?|records?|discharge summary))\b",
    re.IGNORECASE,
)
NEGATED = re.compile(
    r"\b(?:not|never|no|may|might|could|if|avoid|withdrawn|reversed|partial(?:ly)?|unless|would|will be)\b",
    re.IGNORECASE,
)
WINDOW = re.compile(
    r"\b(?:by|before|within|no later than|deadline|last date)\s*[:\-]?\s*"
    r"(\d{1,3}\s+(?:(?:working|business|calendar)\s+)?(?:days?|hours?|weeks?)|"
    r"\d{1,2}[- /][a-z]{3,9}[- ,]+[0-9]{4}|\d{1,4}[-./]\d{1,2}[-./]\d{2,4})\b",
    re.IGNORECASE,
)
ACTIONS = {
    "documents": (
        "Requested documents",
        "Please confirm the outstanding documents and how to submit them securely.",
    ),
    "cashless": (
        "Cashless request",
        "Can this cashless request be reviewed, and is a reimbursement claim still possible?",
    ),
    "denial": (
        "Request for review",
        "Please reconsider the claim decision and explain the reasons in writing.",
    ),
}
TOPICS = [
    (
        r"non[- ]?disclosure",
        "Which answer on the signed proposal or enrolment form is in question?",
    ),
    (
        r"discharge summary",
        "Which pages of the discharge summary do you need, and how can I send them?",
    ),
    (
        r"waiting period",
        "Which waiting period applies, and what dates and prior coverage did you use?",
    ),
    (
        r"pre[- ]?existing",
        "What records and policy wording support the pre-existing condition finding?",
    ),
    (
        r"exclu",
        "Which exclusion was applied and how does it relate to the treatment billed?",
    ),
    (
        r"(missing|incomplete|documents?)",
        "Which records are missing or incomplete, and what format do you accept?",
    ),
    (
        r"authori[sz]ation",
        "Which authorization was required and what records did you check?",
    ),
    (
        r"(limit|exhaust)",
        "Can you share a breakdown of the available limit and how it was used?",
    ),
]


def rejection(pages):
    """Classify explicit wording conservatively. Only fixed questions enter a draft."""
    reasons, deadlines = [], []
    decisions = set()
    requested = False
    for page, content in enumerate(pages, 1):
        lines = [s.strip() for s in content.splitlines() if s.strip()]
        for i, line in enumerate(lines):
            if (window := WINDOW.search(line)) and len(deadlines) < 5:
                deadlines.append(
                    {
                        "page": page,
                        "date": window[1],
                        "quote": line[
                            max(0, window.start() - 160) : window.end() + 120
                        ],
                    }
                )
            label = REASON.match(line)
            if re.fullmatch(
                r"claim (?:denial|rejection|repudiation)", line, re.IGNORECASE
            ):
                continue
            quote = line
            if label and not label[1].strip() and i + 1 < len(lines):
                quote += "\n" + lines[i + 1]
            relevant = bool(label)
            for sentence in re.split(r"(?<=[.!?])\s+", quote):
                if re.search(
                    r"\b(?:approved|accepted|reversed|reopened|withdrawn|overturned)\b",
                    sentence,
                    re.IGNORECASE,
                ):
                    decisions.add("unclear")
                    relevant = True
                if REQUEST.search(sentence) and not re.search(
                    r"\b(?:no|nothing|not|none) (?:is |are )?(?:missing|incomplete|documents?|required)",
                    sentence,
                    re.IGNORECASE,
                ):
                    requested = relevant = True
                if not DECISION.search(sentence):
                    continue
                relevant = True
                if NEGATED.search(sentence):
                    decisions.add("unclear")
                elif re.search(
                    r"\bcash[- ]?less\b|\bpre[- ]?authori[sz]ation\b",
                    sentence,
                    re.IGNORECASE,
                ):
                    decisions.add("cashless")
                elif (
                    decisions == {"cashless"}
                    and label
                    and re.match(
                        r"^(?:reason for (?:denial|rejection)|rejection reason)\s*[:\-]",
                        sentence,
                        re.IGNORECASE,
                    )
                    and not re.search(
                        r"\b(?:claim|reimbursement)\b", sentence, re.IGNORECASE
                    )
                ):
                    # A reason heading on the next line explains the same event.
                    continue
                elif re.search(
                    r"\bclaim\b|reason (?:for|of) |grounds for |(?:denial|rejection|repudiation) reason",
                    sentence,
                    re.IGNORECASE,
                ):
                    decisions.add("denial")
                else:
                    decisions.add("unclear")
            if relevant and len(reasons) < 6:
                reasons.append({"page": page, "quote": quote[:500]})
    notice = "documents" if requested else "unclear"
    if decisions:
        notice = next(iter(decisions)) if len(decisions) == 1 else "unclear"
    evidence = " ".join(r["quote"] for r in reasons)
    questions = [
        q for pattern, q in TOPICS if re.search(pattern, evidence, re.IGNORECASE)
    ]
    if notice == "unclear":
        questions.insert(
            0,
            "Is the claim pending, awaiting documents or closed? Please confirm the status in writing.",
        )
    elif notice == "cashless":
        questions.insert(
            0, "Can I still apply for reimbursement, and which originals should I keep?"
        )
    elif notice == "denial":
        questions.append(
            "Which policy clause and edition did you use, and how can I request review?"
        )
    questions.append("What is the deadline and which official channel should I use?")
    draft = ""
    if notice in ACTIONS:
        subject, opening = ACTIONS[notice]
        draft = (
            f"Subject: {subject} for claim [reference]\n\nDear claims team,\n\n{opening}\n\n"
            + "\n".join("- " + q for q in questions)
            + "\n\nThank you,\n[Name]"
        )
    return {
        "notice": notice,
        "reasons": reasons,
        "deadlines": deadlines,
        "questions": questions,
        "draft": draft,
    }


def read_table(record):
    """Require a consistent header before interpreting space-separated rows."""
    header = re.compile(
        r".*\b(?:quantity|qty\.?)\s+(?:unit (?:rate|price)|rate|price)\s+(?:amount|total)(?:\s*\(inr\))?",
        re.IGNORECASE,
    )
    row = re.compile(r"(.{1,130}?)\s+(\d{1,5})\s+([\d,.]{1,20})\s+([\d,.]{1,20})")
    for page, content in enumerate(record.pages, 1):
        active = False
        for raw in content.splitlines():
            line = raw.strip()
            if not line:
                continue
            if len(line) < 200 and header.fullmatch(line):
                active = True
                continue
            if not active:
                continue
            match = row.fullmatch(line) if len(line) <= 200 else None
            if not match:
                active = False
                continue
            try:
                record.items.append(
                    Item(
                        label=match[1],
                        quantity=int(match[2]),
                        unit_paise=parse_inr(match[3]),
                        amount_paise=parse_inr(match[4]),
                        page=page,
                        quote=raw,
                    )
                )
            except ValueError:
                record.issues.append("Verify line item quantity and prices.")


BILL_FIELDS = {
    "gross",
    "net",
    "tax",
    "discount",
    "advance",
    "outstanding",
    "posted",
    "authorized",
}
CREDITS = {"posted", "advance", "authorized"}
PAYMENT = re.compile(
    r"\b(?:paid|payment|refund\w*|deposit|advance|credited|received|approved|authori[sz]ed|approval|adjustment|reversal)\b",
    re.IGNORECASE,
)


def collect_bill(records, confirmed, text):
    facts, sources, issues = summary_evidence(records[0])
    summary_quotes = {s["quote"] for s in sources}
    identities = defaultdict(set)
    anchor = set()
    for record in records:
        for issue in record.issues:
            # A statement may omit a receipt supplied separately. Recheck all credits below.
            if issue.startswith(
                (
                    "Hospital balance does not",
                    "Document type needs",
                    "No recognized labelled",
                    "Possible duplicate document or invoice",
                )
            ):
                continue
            issues.append(issue)
        keys = set()
        recognized = set()
        for f in record.fields:
            if f.field in {
                "patient",
                "patient_id",
                "invoice",
                "member",
                "hospital",
                "admission",
                "discharge",
            }:
                value = " ".join(f.value.casefold().split())
                identities[f.field].add(value)
                if f.field in {"patient", "patient_id", "invoice", "member"}:
                    keys.add((f.field, value))
            if f.field not in BILL_FIELDS:
                continue
            recognized.add(f.quote)
            if (
                record.document == 1
                and f.quote.strip() in summary_quotes
                and facts.get(f.field) == f.paise
            ):
                continue
            sources.append(
                {
                    "field": f.field,
                    "page": f.page,
                    "document": record.document,
                    "quote": f.quote,
                    "method": f.method,
                }
            )
            if f.field in facts:
                issues.append(
                    "Repeated or conflicting amounts. Use one statement for each payment."
                )
            if f.paise is None:
                issues.append(
                    "An amount could not be read. Check the currency and digits."
                )
            if record.document > 1 and f.field not in CREDITS:
                issues.append(
                    "Use one invoice first, followed only by receipts or an approval."
                )
            facts[f.field] = f.paise
        if record.document == 1:
            anchor = keys
        else:
            if not confirmed and not (keys & anchor):
                issues.append(
                    "Confirm that all records belong to the same person and visit."
                )
            if not recognized or record.items:
                issues.append(
                    "A supporting file needs a clearly labelled payment or approval amount."
                )
        for page, raw in enumerate(record.pages, 1):
            receipts_section = False
            professional_fees = False
            for line in field_lines(raw):
                if record.document == 1 and "receipts" in facts:
                    if re.search(r"\bprofessional charges\b", line, re.IGNORECASE):
                        professional_fees = not re.search(
                            r"\btotal\b", line, re.IGNORECASE
                        )
                    if RECEIPT.search(line):
                        receipts_section = True
                    if (
                        receipts_section
                        and re.search(
                            r"\breceived (cheque|cash|payment)\b", line, re.IGNORECASE
                        )
                        and not re.search(
                            r"refund|reversal|pending|adjustment", line, re.IGNORECASE
                        )
                    ):
                        continue
                    if (
                        not receipts_section
                        and professional_fees
                        and re.match(
                            r"\s*amount paid to \S",
                            line,
                            re.IGNORECASE,
                        )
                    ):
                        continue
                if (
                    line not in recognized
                    and PAYMENT.search(line)
                    and (
                        re.search(r"\d|[:=]", line)
                        or re.search(
                            r"refund|reversal|pending|awaiting|not (?:yet )?(?:paid|received)",
                            line,
                            re.IGNORECASE,
                        )
                    )
                ):
                    issues.append(
                        "An adjustment or payment is unclear. Ask for a statement of credits and refunds."
                    )
                    sources.append(
                        {
                            "document": record.document,
                            "page": page,
                            "quote": line,
                            "field": "unverified",
                        }
                    )
    if "receipts" in facts and CREDITS & facts.keys():
        issues.append(
            "The receipt total may already include other credits. Use the summary by itself."
        )
    if any(len(values) > 1 for values in identities.values()):
        issues.append(
            "Patient, visit or invoice details conflict. Separate the records."
        )
    if set(facts) & CREDITS and any(
        s["field"] == "net" and s["quote"].strip().lower().startswith("total payable")
        for s in sources
    ):
        issues.append("Confirm the invoice total before any advance or balance due.")
    if PAYMENT.search(text) and re.search(r"\d", text):
        issues.append(
            "Verify the payment or approval in the message against a hospital statement. Text alone cannot confirm a credit."
        )
    return facts, sources, list(dict.fromkeys(issues))


def bill(records, confirmed, asked, text):
    record = records[0]
    read_table(record)
    figures, sources, issues = collect_bill(records, confirmed, text)
    return bill_report(record.items, figures, sources, issues, asked, text)


def bill_report(items, figures, sources, issues, asked, text):
    if asked is not None:
        figures["asked"] = asked
    held = any(
        issue
        not in {
            "Line item does not reconcile.",
            "Line items do not match gross amount.",
            "Gross, tax and discount do not reconcile to net.",
        }
        for issue in issues
    )
    balance = (
        {"status": "held", "remaining": None} if held else hospital_balance(figures)
    )
    if (
        "receipts" in figures
        and not held
        and any(s.get("method") == "OCR" for s in sources)
        and balance["remaining"] != figures["outstanding"]
    ):
        issues.append(
            "The scanned totals do not reconcile. Check all three figures against the original."
        )
        balance = {"status": "held", "remaining": None}
        held = True
    if balance["status"] == "held":
        if not held:
            issues.append(
                "Recorded credits exceed the bill. Check for duplicate credits or refunds."
            )
        held = True
        figures = {}
    checks = []
    differences = []
    duplicates = []
    groups = defaultdict(list)

    def compare(label, actual, expected):
        checks.append(label)
        if actual != expected:
            differences.append(
                {
                    "label": label,
                    "shown": actual,
                    "expected": expected,
                    "amount": abs(actual - expected),
                }
            )

    if not held:
        for i, item in enumerate(items, 1):
            groups[
                (
                    " ".join(item.label.lower().split()),
                    item.quantity,
                    item.unit_paise,
                    item.amount_paise,
                )
            ].append(item)
            compare(
                f"Row {i} · {item.label}",
                item.amount_paise,
                item.quantity * item.unit_paise,
            )
        for group in groups.values():
            if len(group) > 1:
                duplicates.append(
                    {
                        "quote": group[0].quote,
                        "count": len(group),
                        "pages": [i.page for i in group],
                    }
                )
        if items and "gross" in figures:
            compare(
                "Sum of readable rows",
                figures["gross"],
                sum(i.amount_paise for i in items),
            )
        if {"gross", "net"} <= figures.keys():
            compare(
                "Subtotal plus tax less discount",
                figures["net"],
                figures["gross"] + figures.get("tax", 0) - figures.get("discount", 0),
            )
        if balance["remaining"] is not None:
            for key, label in (
                ("outstanding", "Balance on bill"),
                ("asked", "Amount requested"),
            ):
                if key in figures:
                    compare(label, figures[key], balance["remaining"])
    sources.extend(
        {"document": 1, "page": item.page, "quote": item.quote, "field": "item"}
        for item in items
    )
    notice = rejection([text]) if text else None
    if notice and held:
        notice["draft"] = ""
    return {
        "figures": figures,
        "balance": balance,
        "checks": checks,
        "differences": differences,
        "duplicates": duplicates,
        "held": held,
        "sources": sources[:100],
        "issues": issues,
        "notice_review": notice,
    }


def review_files(kind, docs, confirmed, asked, text, corrections=None):
    records = inspect_documents(
        [("attachment", doc) for doc in docs], bill_scan=kind == "bill"
    )
    if kind == "bill":
        from .intake import validate_record

        # Only a single, labelled amount may be replaced for each field.
        # The original line and page remain unchanged. Never change a field
        # category, turn an approval into a credit, or erase a global hold.
        edits = corrections or {}
        fields = {}
        for key in sorted(BILL_FIELDS):
            hits = [(r, f) for r in records for f in r.fields if f.field == key]
            if len(hits) != 1:
                continue
            record, f = hits[0]
            issue = f"Verify {key} on page {f.page}."
            original = f.value
            status = (
                "Needs review"
                if f.method == "OCR" or f.paise is None
                else "Confirmed by document"
            )
            if key in edits:
                if any(
                    "currency" in i.lower() or "conflict" in i.lower()
                    for i in record.issues
                ):
                    raise ValueError(
                        "Resolve conflicting sources or currency before editing."
                    )
                f.paise = parse_inr(edits[key])
                if issue in record.issues:
                    record.issues.remove(issue)
                status = "Confirmed by user"
            fields[key] = {
                "original": original,
                "value": edits.get(key, original),
                "paise": f.paise,
                "method": f.method,
                "page": f.page,
                "document": record.document,
                "quote": f.quote,
                "status": status,
            }
        if edits.keys() - fields.keys():
            raise ValueError(
                "Edit only a single labelled figure in the original records."
            )
        if edits:
            for record in records:
                validate_record(record)
        result = bill(records, confirmed, asked, text)
        result["review_fields"] = fields
        return result
    return rejection(records[0].pages)


@router.post("/review")
async def review(
    kind: Annotated[Literal["bill", "rejection", "summary"], Form()],
    file: Annotated[list[UploadFile] | None, File()] = None,
    text: Annotated[str, Form(max_length=12000)] = "",
    same_episode: Annotated[bool, Form()] = False,
    asked: Annotated[str, Form(max_length=40)] = "",
    bill_total: Annotated[str, Form(max_length=40)] = "",
    receipt_total: Annotated[str, Form(max_length=40)] = "",
    balance_shown: Annotated[str, Form(max_length=40)] = "",
    corrections: Annotated[str, Form(max_length=800)] = "{}",
):
    text = text.strip()
    edits = json.loads(corrections)
    if (
        not isinstance(edits, dict)
        or (edits and kind != "bill")
        or any(not isinstance(v, str) or len(v) > 40 for v in edits.values())
    ):
        raise ValueError("Check the edited amounts.")
    if kind == "summary":
        if file or text:
            raise ValueError(
                "Check the three printed figures separately from the upload."
            )
        values = {
            "net": bill_total,
            "receipts": receipt_total,
            "outstanding": balance_shown,
        }
        figures = {k: parse_inr(v) for k, v in values.items()}
        sources = [
            {"field": k, "method": "Manual", "quote": value}
            for k, value in values.items()
        ]
        return bill_report(
            [], figures, sources, [], parse_inr(asked) if asked.strip() else None, ""
        )
    if kind == "rejection" and text and not file:
        return rejection([text])
    if not file or len(file) > 3 or (kind == "rejection" and (text or len(file) != 1)):
        raise ValueError(
            "Use one letter or pasted text, or one bill with up to two supporting files."
        )
    docs = []
    for upload in file:
        if (
            upload.content_type not in {"application/pdf", "image/png", "image/jpeg"}
            or not 0 < (upload.size or 0) <= 5 * 1024**2
        ):
            raise ValueError("Use PDF, JPG or PNG files up to 5 MB each.")
        docs.append(Document(upload.content_type, await upload.read()))
    amount = parse_inr(asked) if asked.strip() else None
    return await run_in_threadpool(
        review_files, kind, docs, same_episode, amount, text, edits
    )
