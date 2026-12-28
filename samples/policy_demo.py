"""Create and index an original synthetic policy. Run python -m samples.policy_demo."""

import pymupdf

from claimdesk.policy import Metadata, ingest

CLAUSES = [
    (
        "1.1",
        "Physiotherapy",
        "Rehabilitation sessions require a referral and the outpatient rider in the member schedule.",
    ),
    (
        "1.2",
        "ACL reconstruction",
        "Ligament repair requires a surgical admission and the member schedule.",
    ),
    (
        "1.3",
        "Waiting period",
        "The fictional plan has a 60-day waiting period for scheduled treatments.",
    ),
    (
        "1.4",
        "Room rent",
        "Room rent is limited to the daily room allowance on the member schedule.",
    ),
    ("2.1", "OPD visits", "Outpatient consultations require the optional OPD benefit."),
    (
        "2.2",
        "Coordination of policies",
        "Two policies may coordinate only after confirming payer order.",
    ),
    (
        "2.3",
        "Reimbursement",
        "Reimbursement requests require an itemized invoice and payment receipt.",
    ),
    (
        "2.4",
        "Mandatory documents",
        "Mandatory documents include the discharge summary and final bill.",
    ),
    (
        "3.1",
        "Pre-hospitalization",
        "Pre-hospitalization investigations require a linked admission.",
    ),
    (
        "3.2",
        "Cosmetic exclusions",
        "Cosmetic treatments are excluded except reconstructive care after injury.",
    ),
    (
        "3.3",
        "Ambulance",
        "Emergency ambulance transport requires a hospital transfer record.",
    ),
    ("3.4", "Implants", "Implant charges require a manufacturer invoice."),
    ("4.1", "Dental", "Dental benefits require the dental rider."),
    ("4.2", "Maternity", "Maternity benefits require the maternity schedule."),
    ("4.3", "Pharmacy", "Pharmacy claims require a signed prescription."),
]


def sample():
    with pymupdf.open() as doc:
        for start in range(0, len(CLAUSES), 4):
            page = doc.new_page()
            for j, (label, title, body) in enumerate(CLAUSES[start : start + 4]):
                page.insert_textbox(
                    pymupdf.Rect(40, 50 + 120 * j, 550, 160 + 120 * j),
                    f"{label} {title}\n{body}",
                    fontsize=11,
                )
        return doc.tobytes(no_new_id=True)


if __name__ == "__main__":
    print(
        ingest(
            sample(),
            Metadata(
                profile="synthetic",
                insurer="Demo Mutual",
                product="Learning Plan",
                version="1",
                title="Learning Plan · synthetic wording",
            ),
        )
    )
