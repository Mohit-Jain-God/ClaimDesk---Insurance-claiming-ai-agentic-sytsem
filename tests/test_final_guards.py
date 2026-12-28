import json
from uuid import uuid4

import pytest
from test_orchestration import row, start
from tests_helpers import pdf

pytest_plugins = ["test_orchestration"]


def test_query_reuse_scope(monkeypatch):
    from claimdesk import policy

    calls = []
    monkeypatch.setattr(policy, "embed", lambda texts: [calls.append(texts)])
    for edition, question in [
        ("edition1", "Q"),
        ("edition1", "Q"),
        ("edition1", "R"),
        ("edition2", "Q"),
    ]:
        policy.query_vector(edition, question)
    assert calls == [["Q"], ["R"], ["Q"]]


@pytest.mark.parametrize("amount", ["50000", "-INR 40000"])
def test_conflicting_question(db, amount):
    v = start(db, row(gross=4000000), q=f"My bill is {amount}. How much will I pay?")
    assert v["status"] == "WAITING_FOR_CLARIFICATION" and "output" not in v


def test_indian_units_are_not_truncated(db):
    v = start(
        db, row(gross=41500000), q="My bill is 4 lakh 15 thousand. How much will I pay?"
    )
    assert v["status"] == "COMPLETED"


def test_validation_does_not_echo_input(client):
    response = client.post(
        "/api/cases/" + str(uuid4()) + "/turn",
        json={"text": {"sensitive": "synthetic-private-marker"}},
    )
    assert (
        response.status_code == 422 and "synthetic-private-marker" not in response.text
    )


def test_amount_after_advance_needs_confirmation(db):
    v = start(
        db,
        row(gross=None),
        files=[pdf("Tax invoice\nTotal payable: INR 5,000\nAdvance paid: INR 700")],
    )
    assert "output" not in v


def test_no_redundant_benefit_reads(db):
    v = start(
        db,
        row(gross=None),
        files=[pdf("Hospital bill\nInvoice date: 2026-02-25\nInvoice total: 9876")],
    )
    assert v["status"] == "COMPLETED"
    assert (
        len(
            [
                e
                for e in v["events"]
                if e["status"] == "started" and e["tool"] == "benefits"
            ]
        )
        == 2
    )


def test_common_receipt_labels():
    from claimdesk.documents import Document
    from claimdesk.intake import inspect_documents

    raw = pdf(
        "Tax invoice\nPatient name: Indira\nInvoice #: AB-837\nDate of invoice: 2026-10-19\nTotal payable: INR 4,831.17"
    )
    rec = inspect_documents([("new", Document("application/pdf", raw))])[0]
    assert rec.kind == "hospital_invoice"
    assert {f.field: f.paise or f.value for f in rec.fields} == {
        "patient": "Indira",
        "invoice": "AB-837",
        "invoice_date": "2026-10-19",
        "net": 483117,
    }


def test_unexpected_file_cannot_be_ignored(client):
    reply = client.post(
        f"/api/cases/{uuid4()}",
        data={
            "request": json.dumps(
                {"question": "How much will I pay?", "entries": [row()]}
            )
        },
        files={
            "evidence": (
                "mismatch.pdf",
                pdf("Hospital invoice\nGrand total: INR 100"),
                "application/pdf",
            )
        },
    )
    assert reply.status_code == 422


def test_foreign_origin(client):
    assert (
        client.post(
            "/api/analyze",
            data={"question": "Explain"},
            headers={"origin": "https://example.org"},
        ).status_code
        == 403
    )


def test_demo_has_no_personal_routes(client, monkeypatch):
    monkeypatch.setenv("CLAIMDESK_DEMO", "1")
    assert client.get("/api/cases").status_code == 403
    assert client.post("/api/analyze", data={"question": "anything"}).status_code == 403
    assert client.get("/api/intelligence/policies").status_code == 403
    assert client.get("/health").json()["demo"]
    assert client.get("/api/demo").json()["output"]["ledgers"][0]["primary"] == 1800000
