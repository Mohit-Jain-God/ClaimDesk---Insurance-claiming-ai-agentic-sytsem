"""Real-mode boundary checks use generated files and no provider network."""

import json

import pytest
from fastapi.testclient import TestClient
from tests_helpers import pdf

from claimdesk.api import app


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAIMDESK_RECORDS", "1")
    monkeypatch.setenv("CLAIMDESK_LIVE", "0")
    monkeypatch.setenv("CLAIMDESK_DEMO", "0")
    monkeypatch.setenv("CLAIMDESK_RECORDS_DIR", str(tmp_path))
    return TestClient(app, base_url="http://127.0.0.1:8000")


def test_no_demo_endpoints_or_legacy_records(client):
    assert client.get("/health").json()["records"]
    for path in [
        "/mock/cedar/members/M101",
        "/api/cases",
        "/api/demo",
        "/samples/household/invoice.png",
        "/openapi.json",
    ]:
        assert client.get(path).status_code == 404
    assert client.get("/api/intelligence/policies").json() == []
    assert client.get("/health", headers={"Host": "bad.invalid"}).status_code == 403
    assert (
        client.post(
            "/api/intelligence/intent",
            headers={"Origin": "http://127.0.0.1:7777"},
            json={"question": "test"},
        ).status_code
        == 403
    )


def packet(**changes):
    return {
        "confirmed": True,
        "eligible": "12345.67",
        "primary": "8754.98",
        "secondary": "4920.10",
        **changes,
    }


def compute(client, rows, documents=()):
    return client.post(
        "/api/records/estimate",
        data={"entries": json.dumps(rows)},
        files=[
            ("files" + str(i), ("renamed.pdf", pdf(t), "application/pdf"))
            for i, t in documents
        ],
    )


STATEMENT = "Settlement letter\nEligible amount: INR 12,345.67\nPrimary paid: 8754.98\nSecondary normal benefit: INR 4920.10"


def test_own_amounts_and_source_checks(client):
    result = compute(
        client,
        [packet(), packet(eligible="200.23", primary="0", secondary="155.01")],
        [(0, STATEMENT)],
    )
    assert result.status_code == 200, result.text
    data = result.json()
    assert data["estimates"][0]["ledger"]["secondary_paid_paise"] == 359069
    assert data["totals"]["patient_paise"] == 4522
    assert data["totals"]["eligible_paise"] == 1254590
    assert "campus" not in result.text.lower()
    for fields in [
        {"confirmed": False},
        {"primary": ""},
        {"secondary": "0"},
        {"primary": "8755"},
        {"primary": "30000"},
    ]:
        assert compute(client, [packet(**fields)], [(0, STATEMENT)]).status_code == 422
    assert (
        compute(
            client, [packet(), packet()], [(0, STATEMENT), (1, STATEMENT)]
        ).status_code
        == 422
    )
    assert (
        compute(
            client, [packet()], [(0, STATEMENT + "\nMember ID: AB98\nMember ID: AC09")]
        ).status_code
        == 422
    )
    assert compute(client, [packet(secondary="")]).status_code == 422


def test_records_require_explicit_consent(client, monkeypatch):
    from claimdesk.provider import Gemini

    calls = []

    async def denied(*args, **kwargs):
        calls.append(1)
        raise AssertionError

    monkeypatch.setattr(Gemini, "generate", denied)
    response = client.post(
        "/api/intelligence/documents",
        data={"mode": "live"},
        files={"files": ("statement.pdf", pdf(STATEMENT), "application/pdf")},
    )
    assert response.status_code in (403, 422, 503) and not calls


def test_code_contract_and_no_demo_suggestions(client):
    text = "Physiotherapy invoice\nProcedure: Physiotherapy\nService: Therapeutic exercise for strength, 30 minutes"
    response = client.post(
        "/api/intelligence/documents",
        files={"files": ("therapy.pdf", pdf(text), "application/pdf")},
    )
    assert response.status_code == 200 and not response.json()["coding_suggestions"]
    assert (
        client.post(
            "/api/intelligence/documents",
            files={"files": ("record.pdf", pdf(STATEMENT), "application/pdf")},
        ).json()["records"][0]["fields"][-1]["field"]
        == "secondary"
    )
