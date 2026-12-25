import pytest
from tests_helpers import pdf

from claimdesk.documents import Document
from claimdesk.intake import inspect_documents


@pytest.mark.parametrize(
    "title,label,value,kind,field",
    [
        ("Hospital bill", "Patient name", "Uma Ray", "hospital_invoice", "patient"),
        ("Hospital invoice", "Grand total", "INR 1,234.56", "hospital_invoice", "net"),
        ("Itemised bill", "Subtotal", "450", "itemized_bill", "gross"),
        (
            "Surgery estimate",
            "Estimated cost",
            "4.5 lakh",
            "surgery_estimate",
            "estimate",
        ),
        (
            "Physiotherapy invoice",
            "Invoice number",
            "ABC-72",
            "physiotherapy_invoice",
            "invoice",
        ),
        ("MRI report", "Findings", "Left knee swelling", "mri_report", "findings"),
        (
            "Diagnostic report",
            "Diagnosis",
            "Documented observation",
            "diagnostic_report",
            "diagnosis",
        ),
        (
            "Prescription",
            "Medication",
            "Synthetic example",
            "prescription",
            "prescribed",
        ),
        (
            "Discharge summary",
            "Discharge date",
            "2025-12-31",
            "discharge_summary",
            "discharge",
        ),
        ("Insurance card", "Member ID", "S-55", "insurance_card", "member"),
        ("Policy wording", "Insurer", "Fictional Mutual", "policy", "insurer"),
        (
            "Settlement letter",
            "Primary paid",
            "Rs. 9800",
            "settlement_letter",
            "primary",
        ),
        ("Discharge summary", "Procedure code", "DEMO-Z", "discharge_summary", "code"),
        ("MRI report", "Site", "right knee", "mri_report", "site"),
        ("Laboratory report", "Doctor", "Dr Fiction", "diagnostic_report", "doctor"),
        (
            "Discharge summary",
            "Symptoms",
            "documented fatigue",
            "discharge_summary",
            "symptoms",
        ),
        ("Insurance card", "Policy number", "Q5", "insurance_card", "policy_number"),
        ("Hospital invoice", "Advance paid", "205.60", "hospital_invoice", "advance"),
        ("Hospital bill", "Balance due", "10", "hospital_invoice", "outstanding"),
        ("Unfamiliar statement", "Consultant", "Dr Fiction", "unknown", "doctor"),
    ],
)
def test_page_evidence(title, label, value, kind, field):
    line = f"{label}: {value}"
    raw = pdf(title, line)
    (record,) = inspect_documents([("unrelated.png", Document("application/pdf", raw))])
    assert record.kind == kind
    (fact,) = record.fields
    assert (fact.field, fact.value, fact.page, fact.quote) == (field, value, 2, line)


def test_conflicts_and_financial_validation():
    first = pdf(
        "Itemized bill\nInvoice no: A1\nPatient: Ada\nProcedure: Right knee surgery\nGross amount: 150\nNet amount: 130\nConsult | 2 | 60 | 100"
    )
    second = pdf("MRI report\nInvoice no: A1\nPatient: Bea\nFindings: Left knee lesion")
    a, b = inspect_documents(
        [
            ("a", Document("application/pdf", first)),
            ("b", Document("application/pdf", second)),
        ]
    )
    for term in ["laterality", "duplicate", "identities", "Line item", "Gross"]:
        assert term in " ".join(a.issues)
    assert b.issues
