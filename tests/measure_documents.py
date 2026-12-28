"""Frozen synthetic inputs. Last eight are reporting-only. Run pytest -qs."""

import io
import json
from pathlib import Path
from time import perf_counter
from uuid import uuid4

from PIL import Image, ImageDraw, ImageFilter, ImageFont
from tests_helpers import pdf

from claimdesk.documents import Document
from claimdesk.intake import inspect_documents
from claimdesk.planning import Request
from claimdesk.review import resolve

# template, synthetic name, printed number, printed total, expected paise, medium
ROWS = [
    ("Hospital invoice", "Yana", "G834", "INR 51,412.70", 5141270, "native"),
    ("Hospital bill", "Kavi", "T457", "Rs. 951", 95100, "native"),
    ("Itemised bill", "Eva", "F728", "650", 65000, "native"),
    ("Cost estimate", "Nuri", "", "1.4 lakh", 14000000, "native"),
    ("MRI report", "Dia", "", "", None, "native"),
    ("Laboratory report", "Ria", "", "", None, "native"),
    ("Insurance card", "Lin", "", "", None, "native"),
    ("Physiotherapy invoice", "Bina", "K921", "2,151.23", 215123, "native"),
    ("Itemized bill", "Dev", "H241", "1100", 110000, "multi"),
    ("Hospital invoice", "Ira", "G332", "1,23,456.89", 12345689, "multi"),
    ("Surgery estimate", "Asha", "", "4 lakh 15 thousand", 41500000, "multi"),
    ("Hospital invoice", "Omi", "A915", "", None, "native"),
    ("Physiotherapy bill", "Tia", "R185", "", None, "multi"),
    ("Hospital invoice", "Uma", "L482", "INR 4812.50", 481250, "scan"),
    ("Hospital invoice", "Sana", "D725", "INR 735.21", 73521, "rotate"),
    ("Hospital invoice", "Kiran", "C731", "INR 12418", 1241800, "fade"),
    ("Hospital invoice", "Neel", "V483", "INR 837.32", 83732, "blur"),
    ("Physiotherapy invoice", "Zara", "U362", "INR 1549.50", 154950, "photo"),
    ("Surgery estimate", "Raj", "", "INR 178231", 17823100, "scan"),
    ("Diagnostic report", "Leia", "", "", None, "photo"),
    ("MRI report", "Chin", "", "", None, "rotate"),
    ("Membership card", "Tej", "", "", None, "fade"),
    ("Itemized bill", "Reva", "P143", "900", 90000, "scan"),
    ("Hospital bill", "Ish", "W927", "INR 11001", 1100100, "photo"),
    ("Hospital invoice", "Liza", "B182", "INR 7541.29", 754129, "rotate"),
    ("Physiotherapy bill", "Hana", "Y438", "INR 6211.05", 621105, "blur"),
    ("Hospital bill", "Ravi", "M257", "INR 7841.15", 784115, "fade"),
    ("Surgery estimate", "Mary", "", "INR 82573", 8257300, "photo"),
    ("Itemised bill", "Ada", "N615", "1450", 145000, "multi"),
    ("Hospital invoice", "Tanu", "Z317", "Rs 2,74,915.09", 27491509, "multi"),
    ("Insurance card", "Meena", "", "", None, "scan"),
    ("Diagnostic report", "Yuri", "", "", None, "native"),
]
KINDS = (
    ["hospital_invoice"] * 2
    + [
        "itemized_bill",
        "surgery_estimate",
        "mri_report",
        "diagnostic_report",
        "insurance_card",
        "physiotherapy_invoice",
        "itemized_bill",
        "hospital_invoice",
        "surgery_estimate",
        "hospital_invoice",
        "physiotherapy_invoice",
    ]
    + ["hospital_invoice"] * 4
    + [
        "physiotherapy_invoice",
        "surgery_estimate",
        "diagnostic_report",
        "mri_report",
        "insurance_card",
        "itemized_bill",
        "hospital_invoice",
        "hospital_invoice",
        "physiotherapy_invoice",
        "hospital_invoice",
        "surgery_estimate",
        "itemized_bill",
        "hospital_invoice",
        "insurance_card",
        "diagnostic_report",
    ]
)


def render(lines, mode):
    if mode == "native":
        return Document("application/pdf", pdf("\n".join(lines)))
    if mode == "multi":
        return Document(
            "application/pdf", pdf("\n".join(lines[:3]), "\n".join(lines[3:]))
        )
    canvas = Image.new("RGB", (1100, 640), "#fffbed" if mode == "photo" else "white")
    fontfile = next(
        p
        for p in (
            Path("C:/Windows/Fonts/arial.ttf"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        )
        if p.exists()
    )
    font = ImageFont.truetype(str(fontfile), 36)
    draw = ImageDraw.Draw(canvas)
    for i, line in enumerate(lines):
        draw.text(
            (50, i * 61 + 40),
            line,
            fill="silver" if mode == "fade" else "black",
            font=font,
        )
    if mode == "rotate":
        canvas = canvas.rotate(90, expand=True)
    if mode == "photo":
        canvas = canvas.rotate(-3, expand=True, fillcolor="#605c50")
    if mode == "blur":
        canvas = canvas.filter(ImageFilter.GaussianBlur(1.15))
    buf = io.BytesIO()
    canvas.save(buf, "JPEG", quality=78)
    return Document("image/jpeg", buf.getvalue())


def specimen(i, kind, row):
    title, name, number, total, paise, mode = row
    expected = {"patient": name}
    date = f"2026-{1 + i % 9:02}-1{i % 10}"
    labels = [("Patient", name)]
    if number:
        expected.update(invoice=number, invoice_date=date)
        labels.extend([("Invoice number", number), ("Bill date", date)])
    else:
        labels.append(("Member ID", f"X{512 + i}"))
    items = []
    if kind == "itemized_bill":
        rate = (int(total) - 150) // 2
        items = [("Visit", 1, 15000, 15000), ("Lab", 2, rate * 100, rate * 200)]
    if total:
        labels.append(
            ("Estimated cost" if "estimate" in kind else "Grand total", total)
        )
        expected["estimate" if "estimate" in kind else "net"] = paise
    elif not number:
        labels.append(
            ("Insurer", "Indigo")
            if kind == "insurance_card"
            else ("Findings", "Left knee pain")
        )
    sep = [": ", " = ", " | ", "\n"][i % 4] if mode in ("native", "multi") else ": "
    lines = [
        title,
        "Facility: " + ["Lake Clinic", "Moore Centre", "Star Regional"][i % 3],
    ]
    if i % 2:
        labels.reverse()
    lines.extend(a + sep + b for a, b in labels)
    lines.extend(f"{n} | {q} | {u // 100} | {a // 100}" for n, q, u, a in items)
    return render(lines, mode), expected, items


def inspect(doc):
    return inspect_documents([(str(uuid4()), doc)])[0]


def test_readout():
    data = []
    for i, (kind, row) in enumerate(zip(KINDS, ROWS, strict=True)):
        doc, expected, items = specimen(i, kind, row)
        t = perf_counter()
        r = inspect(doc)
        elapsed = round(1000 * (perf_counter() - t), 2)
        fields = {
            f.field: f.paise if f.paise is not None else f.value for f in r.fields
        }
        hits = {k: fields.get(k) == value for k, value in expected.items()}
        if "estimate" in hits:
            hits["net"] = hits.pop("estimate")
        if items:
            hits["items"] = [
                (x.label, x.quantity, x.unit_paise, x.amount_paise) for x in r.items
            ] == items
        if row[2] and not row[3]:
            rows, _ = resolve(Request(question="How much?"), [r.model_dump()])
            hits["missing"] = rows[0].bill is None and "net" not in fields
        data.append(
            dict(
                index=i + 1,
                kind=kind,
                mode=row[-1],
                ms=elapsed,
                classification=r.kind == kind,
                **hits,
            )
        )
    print(json.dumps(data))
    for group in ["all", "held", *sorted(set(KINDS)), *sorted({r[-1] for r in ROWS})]:
        rows = [
            r
            for r in data
            if group in {"all", r["mode"], r["kind"]}
            or group == "held"
            and r["index"] > 24
        ]
        print(
            group,
            round(sum(r["ms"] for r in rows) / len(rows), 1),
            *[
                f"{k}={sum(r.get(k, 0) for r in rows)}/{sum(k in r for r in rows)}"
                for k in (
                    "classification",
                    "patient",
                    "invoice",
                    "invoice_date",
                    "net",
                    "items",
                    "missing",
                )
                if any(k in r for r in rows)
            ],
        )
    for mode in ["scan", "photo"]:
        try:
            r = inspect(render([], mode))
            assert r.issues and not r.fields
        except ValueError as e:
            assert "unreadable" in str(e).lower()
    for a, b, word in [
        ("Patient: Kia", "Patient: Jo", "identities"),
        ("Invoice number: T708", "Invoice number: T708", "duplicate"),
        ("Findings: left hip", "Procedure: right hip", "laterality"),
    ]:
        pair = inspect_documents(
            [
                (str(uuid4()), render([title, field], "native"))
                for field, title in [(a, "Hospital bill"), (b, "MRI report")]
            ]
        )
        assert all(any(word in x for x in rec.issues) for rec in pair)
    assert sum(r["classification"] for r in data) >= 24
