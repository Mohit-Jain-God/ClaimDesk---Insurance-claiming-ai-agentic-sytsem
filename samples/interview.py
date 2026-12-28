"""Build the demonstration inputs with fictional data, no embedded expectations."""

from pathlib import Path

import pymupdf


def create():
    root = Path(__file__).parent / "interview"
    root.mkdir(exist_ok=True)
    for name, heading, rows in [
        (
            "invoice",
            "Hospital invoice",
            [
                "Hospital: Alder Teaching Hospital",
                "Patient: Zoya",
                "Member ID: M103",
                "Invoice number: ALD-735",
                "Invoice date: 2026-08-21",
                "Treatment: Hip replacement",
                "Findings: right hip pain",
                "Invoice total: INR 7,82,345.67",
            ],
        ),
        ("conflict", "MRI report", ["Patient: Zoya", "Findings: left hip pain"]),
        ("corrected", "MRI report", ["Patient: Zoya", "Findings: right hip pain"]),
    ]:
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.draw_rect((36, 42, 559, 144), fill=(0.08, 0.18, 0.29), color=None)
            page.insert_text(
                (58, 79),
                "ALDER   /   SYNTHETIC RECORD",
                fontsize=11,
                color=(0.58, 0.89, 0.84),
            )
            page.insert_text((58, 119), heading, fontsize=23, color=(1, 1, 1))
            for i, line in enumerate(rows):
                page.insert_text(
                    (60, 200 + i * 46), line, fontsize=14, color=(0.07, 0.16, 0.26)
                )
                page.draw_line(
                    (60, 214 + i * 46),
                    (530, 214 + i * 46),
                    color=(0.8, 0.84, 0.9),
                    width=0.6,
                )
            page.insert_text(
                (60, 768),
                "Training example only. No real patient, treatment or payment.",
                fontsize=10,
            )
            (root / (name + ".pdf")).write_bytes(doc.tobytes(no_new_id=True))


if __name__ == "__main__":
    create()
