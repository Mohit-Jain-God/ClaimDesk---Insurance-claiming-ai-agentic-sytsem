"""English PDF exports rendered from a released snapshot."""

import io
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from .conversation import inr
from .insurers import LABEL
from .review import evidence_lines, grouped_records, values

_lock = Lock()
TITLES = {
    "report": "Financial analysis",
    "summary": "Contribution summary",
    "primary": "Pre-authorization request",
    "secondary": "Coordination request",
    "checklist": "Supporting document checklist",
    "reimbursement": "Reimbursement request",
}


def document(v, kind):
    with _lock:
        return build(v, kind)


def build(v, kind):
    path = next(
        (
            p
            for p in [
                Path("C:/Windows/Fonts/arial.ttf"),
                Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            ]
            if p.exists()
        ),
        None,
    )
    font = "Helvetica"
    if path:
        font = "ClaimDeskText"
        if font not in pdfmetrics.getRegisteredFontNames():
            pdfmetrics.registerFont(TTFont(font, str(path)))

    def money(n):
        return inr(n).replace("₹", "INR ")

    file = io.BytesIO()
    doc = SimpleDocTemplate(
        file,
        pagesize=A4,
        leftMargin=46,
        rightMargin=46,
        topMargin=86,
        bottomMargin=72,
        title="ClaimDesk | " + TITLES[kind],
    )
    navy = "#172442"
    indigo = "#414ec4"
    stamp = datetime.now(UTC).strftime("%d %b %Y  %H:%M UTC")

    def frame(c, d):
        c.saveState()
        c.setFillColor(colors.HexColor(indigo))
        c.setFont("Helvetica-Bold", 16)
        c.drawString(52, 790, "ClaimDesk")
        c.setFont("Helvetica-Bold", 10)
        c.drawRightString(543, 790, "DRAFT   /   FICTIONAL BENEFITS")
        c.setStrokeColor(colors.HexColor("#cad3e5"))
        c.line(52, 778, 543, 778)
        c.line(52, 56, 543, 56)
        c.setFont("Helvetica", 9)
        c.drawString(
            52, 38, "For review only   /   No authorization, payment or submission"
        )
        c.drawRightString(543, 38, f"Page {d.page}")
        c.restoreState()

    def text(s, size=10, color=navy):
        return Paragraph(
            escape(str(s)),
            ParagraphStyle(
                "body",
                fontName=font,
                fontSize=size,
                leading=size * 1.38,
                textColor=colors.HexColor(color),
                spaceAfter=5,
                splitLongWords=1,
            ),
        )

    story = [
        text(TITLES[kind], 23),
        text(f"Case {v['case_id']}   /   Revision {v['revision']}", 9, indigo),
        text(stamp, 9),
        Spacer(1, 9),
    ]

    def table(rows):
        tab = Table(
            [[text(k, 10) for k in row] for row in rows],
            colWidths=[270, 220],
            repeatRows=1,
            hAlign="LEFT",
        )
        tab.setStyle(
            TableStyle(
                [
                    (
                        "ROWBACKGROUNDS",
                        (0, 0),
                        (-1, -1),
                        [colors.HexColor("#f2f5fa"), colors.white],
                    ),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e1e6fc")),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("TOPPADDING", (0, 0), (-1, -1), 6),
                ]
            )
        )
        story.extend([tab, Spacer(1, 10)])

    t = v["totals"]
    if kind in ("report", "summary"):
        table(
            [
                ("Combined expenses", money(t["gross"])),
                ("Eligible", money(t["eligible"])),
                ("Primary contributions", money(t["primary"])),
                ("Secondary contributions", money(t["secondary"])),
                ("Estimated patient share", money(t["patient"])),
            ]
        )
    groups = grouped_records(v)
    for index, x in enumerate(v["output"]["ledgers"]):
        start = len(story)
        row = v["resolved"][index]
        patient = v["sources"][index][0]["patient"]
        a, b = x["first"], x["second"]
        if kind in ("primary", "secondary", "reimbursement"):
            side = "second" if kind == "secondary" else "first"
            p = x[side]["terms"]
            story.extend(
                [
                    text(f"To {LABEL[p['provider']]}  /  {p['policy_id']}", 13, indigo),
                    text(
                        f"Please review this {TITLES[kind].lower()} for {patient}. The estimated contribution requested is {money(x['secondary' if side == 'second' else 'primary'])}. Please verify eligibility, supporting evidence and any prior payments before a decision."
                    ),
                ]
            )
        story.append(
            text(
                f"{patient}  /  {row['treatment']}  /  {row['service_date'] or '1 Jun 2026 (demo default)'}",
                13,
                indigo,
            )
        )
        if hospitals := values(groups[index], "hospital"):
            story.append(text("Facility on file · " + ", ".join(sorted(hospitals))))
        table(
            [
                ("Submitted expense", money(x["bill"]["gross"])),
                ("Eligible expense", money(x["eligible"])),
                ("Employee · " + a["terms"]["policy_id"], money(x["primary"])),
                ("Dependent · " + b["terms"]["policy_id"], money(x["secondary"])),
                ("Estimated patient share", money(x["patient"])),
            ]
        )
        if kind != "summary":
            for item in (a, b):
                story.append(
                    text(
                        f"{item['terms']['policy_id']} · deductible applied {money(item['deductible_applied'])}, copay {money(item['copayment'])}, coinsurance {money(item['coinsurance'])}, OOP relief {money(item['oop_relief'])}, standalone benefit {money(item['normal'])}.",
                        9,
                    )
                )
            story.append(
                text(
                    f"Excluded {money(x['bill']['excluded'])} · Non-payable {money(x['bill']['nonpayable'])} · Adjustment {money(x['bill']['adjustment'])} · Advance {money(x['bill']['advance'])}",
                    9,
                )
            )
        story[start:] = [KeepTogether(story[start:])]
        if kind not in ("summary", "checklist"):
            story.extend(
                text(line, 9)
                for line in evidence_lines(groups[index], v.get("codes", []))
            )
    story.append(text("Supporting documents", 13, indigo))
    for r in v["records"]:
        pages = sorted({str(f["page"]) for f in r["fields"]})
        story.append(
            text(
                f"Document {r['document']} · {r['kind'].replace('_', ' ')} · pages "
                + ", ".join(pages)
            )
        )
    story.append(
        text(
            "Still needed · " + ", ".join(v["needed"])
            if v["needed"]
            else "Check the bill, clinical report, patient and treatment against the originals."
        )
    )
    story.append(
        text(
            "Synthetic campus-v1 M1, T1, B1 and B2. Employee plan first. Secondary benefit capped at the unpaid eligible amount. Advances affect settlement only. Confirm all details with both plans.",
            9,
        )
    )
    doc.build(story, onFirstPage=frame, onLaterPages=frame)
    return file.getvalue()


def request_letter(view, plan, index):
    """No schedule or coverage assertions beyond this check's validated inputs."""
    with _lock:
        file = io.BytesIO()
        doc = SimpleDocTemplate(
            file,
            pagesize=A4,
            title="ClaimDesk | Draft for insurer review",
            leftMargin=54,
            rightMargin=54,
            topMargin=70,
            bottomMargin=76,
        )
        simulated = view["mode"] == "simulation"
        title = (
            "Coordination request"
            if plan["role"] in ("dependent", "secondary") and len(view["plans"]) > 1
            else "Pre-authorization request"
        )

        def frame(canvas, d):
            canvas.setFillColor(colors.HexColor("#3637A7"))
            canvas.setFont("Helvetica-Bold", 10)
            canvas.drawString(
                54,
                797,
                "ClaimDesk    /    DRAFT    /    "
                + ("SIMULATED BENEFITS" if simulated else "FOR INSURER REVIEW"),
            )
            canvas.drawString(
                54,
                39,
                "Draft only. No submission or authorization.                                      Page "
                + str(d.page),
            )

        def line(value, size=11):
            return Paragraph(
                escape(str(value)),
                ParagraphStyle(
                    "request",
                    fontName="Helvetica",
                    fontSize=size,
                    leading=size * 1.4,
                    spaceAfter=10,
                    textColor=colors.HexColor("#142344"),
                ),
            )

        patient = next(iter(values(view["records"], "patient")))
        facilities = ", ".join(sorted(values(view["records"], "hospital")))
        parts = [
            line(title, 22),
            line(
                "To "
                + plan["issuer"]
                + "  /  "
                + plan.get("product", "")
                + "  /  "
                + plan["source"],
                12,
            ),
            line(
                f"Please review the proposed {view['treatment']} for {patient} on {view['date']}."
            ),
            line("Submitted expense   INR " + inr(view["amount"]).replace("₹", "")),
        ]
        if facilities:
            parts.append(line("Facility on file   " + facilities))
        if simulated and view.get("cost"):
            amount = view["cost"]["secondary" if index else "primary"]
            parts.append(
                line(
                    "Estimated contribution for review   INR "
                    + inr(amount).replace("₹", "")
                )
            )
        parts.append(
            line(
                "Please confirm membership, treatment eligibility, exclusions, remaining benefits and any further documents needed before authorization."
            )
        )
        parts.append(line("Supporting evidence", 14))
        parts.extend(
            line(fact.replace("“", '"').replace("”", '"'), 10)
            for fact in evidence_lines(view["records"], [])
        )
        parts.append(
            line("Member or representative signature    ________________________")
        )
        doc.build(parts, onFirstPage=frame, onLaterPages=frame)
        return file.getvalue()
