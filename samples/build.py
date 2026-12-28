"""Rebuild the fictional, input-only statements served by the web app."""

from pathlib import Path

import pymupdf

DEST = Path(__file__).resolve().parents[1] / "frontend/public/samples"
CASES = [
    ("hospital", "Hospital stay", "68,500", "38,000", "22,000"),
    ("surgery", "Day surgery", "1,24,000", "84,000", "50,000"),
    ("diagnostics", "Diagnostic tests", "9,750.50", "5,250", "2,100.25"),
]


def clinical_examples() -> None:
    clinical = DEST / "clinical"
    clinical.mkdir(parents=True, exist_ok=True)
    for slug, body in {
        "scan": "MRI report\nPatient: Zoya\nFindings: Left knee pain",
        "corrected": "MRI report\nPatient: Zoya\nFindings: Right knee pain",
        "estimate": "Surgery estimate\nPatient: Zoya\nHospital: Oak Clinic\nMember ID: M103\nTreatment: Knee surgery\nSite: Right knee\nEstimated cost: INR 164325.20",
    }.items():
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text(
                (45, 65),
                "CLAIMDESK   /   FICTIONAL RECORD",
                fontsize=13,
                color=(0.2, 0.3, 0.8),
            )
            page.insert_text((45, 130), body, fontsize=15, lineheight=1.7)
            (clinical / f"{slug}.pdf").write_bytes(doc.tobytes(no_new_id=True))


def build() -> None:
    clinical_examples()
    DEST.mkdir(parents=True, exist_ok=True)
    for slug, title, eligible, primary, secondary in CASES:
        with pymupdf.open() as doc:
            page = doc.new_page()
            page.insert_text(
                (50, 65),
                "CLAIMDESK    /    SYNTHETIC ASSESSMENT",
                fontsize=12,
                color=(0.2, 0.3, 0.8),
            )
            page.insert_text((50, 135), title, fontsize=26, fontname="hebo")
            for index, (label, value) in enumerate(
                zip(
                    ["Eligible amount", "Primary paid", "Secondary normal"],
                    [eligible, primary, secondary],
                    strict=True,
                )
            ):
                page.insert_text(
                    (50, 205 + index * 46), f"{label}: INR {value}", fontsize=16
                )
            page.insert_text(
                (50, 380),
                "Fictional inputs only. Both plan amounts refer to the original eligible bill.",
            )
            page.insert_text(
                (50, 405),
                "This statement does not verify treatment coverage or authorize payment.",
            )
            (DEST / f"{slug}.pdf").write_bytes(doc.tobytes(no_new_id=True))


if __name__ == "__main__":
    build()
