"""Generate the fictional household records served by the local demo."""

from pathlib import Path

import pymupdf

ROOT = (
    Path(__file__).resolve().parents[1]
    / "frontend"
    / "public"
    / "samples"
    / "household"
)
RECORDS = {
    "invoice.png": (
        "Physiotherapy invoice",
        [
            "Hospital: Willow Therapy Centre",
            "Patient: Priya",
            "Member ID: M101",
            "Invoice number: W728",
            "Procedure: Physiotherapy",
            "Findings: left knee stiffness",
            "Service: Therapeutic exercise for strength, 30 minutes",
            "Grand total: INR 30,000",
        ],
    ),
    "report.pdf": (
        "MRI report",
        [
            "Hospital: Lakeside Medical Centre",
            "Patient: Aarav",
            "Member ID: M102",
            "Site: right knee",
            "Findings: right knee ACL tear",
        ],
    ),
    "estimate.jpg": (
        "Surgery estimate",
        [
            "Hospital: Lakeside Medical Centre",
            "Patient: Aarav",
            "Member ID: M102",
            "Site: right knee",
            "Treatment: ACL reconstruction",
            "Estimated cost: INR 4,50,000",
        ],
    ),
}


def generate():
    ROOT.mkdir(parents=True, exist_ok=True)
    for name, (title, lines) in RECORDS.items():
        with pymupdf.open() as doc:
            page = doc.new_page(width=600, height=500)
            page.insert_text(
                (38, 50), title, fontsize=23, fontname="hebo", color=(0.06, 0.16, 0.3)
            )
            page.draw_line((38, 72), (558, 72), color=(0, 0.54, 0.50), width=2)
            for i, line in enumerate(lines):
                page.insert_text((38, 112 + 39 * i), line, fontsize=16)
            page.insert_text(
                (38, 466),
                "FICTIONAL RECORD    /    CLAIMDESK TRAINING SAMPLE",
                fontsize=11,
                color=(0.24, 0.32, 0.4),
            )
            if name.endswith(".pdf"):
                doc.save(ROOT / name, no_new_id=True)
            else:
                page.get_pixmap(dpi=180).save(str(ROOT / name))


if __name__ == "__main__":
    generate()
