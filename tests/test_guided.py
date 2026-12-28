"""Policy-first checks with synthetic, non-identifying evidence."""

import base64
import io
import json
import wave

import pymupdf
import pytest
from fastapi.testclient import TestClient
from tests_helpers import pdf

from claimdesk import policy
from claimdesk.api import app


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAIMDESK_RECORDS", "1")
    monkeypatch.setenv("CLAIMDESK_RECORDS_DIR", str(tmp_path))
    monkeypatch.setenv("CLAIMDESK_LIVE", "0")
    return TestClient(app, base_url="http://127.0.0.1:8000")


MOCK = {
    "mode": "simulation",
    "plans": [
        {"key": "harbour", "role": "dependent"},
        {"key": "cedar", "role": "employee"},
    ],
    "date": "2026-05-19",
}
BILL = "Surgery estimate\nPatient: Dana\nHospital: Willow Centre\nTreatment: Knee surgery\nFindings: left knee pain\nEstimated cost: INR 56,872.41"


def submit(client, files=(), **changes):
    return client.post(
        "/api/records/check",
        data={"request": json.dumps({**MOCK, **changes})},
        files=[("files", ("record.pdf", pdf(f), "application/pdf")) for f in files],
    )


def test_extract_order_verify_release(client):
    res = submit(client, [BILL], question="Can I claim for knee surgery?")
    assert res.status_code == 200, res.text[:200]
    data = res.json()
    assert data["status"] == "covered" and data["treatment"] == "Knee surgery"
    assert [s["issuer"] for s in data["plans"]] == ["Cedar Health", "Harbour Care"]
    x = data["cost"]
    assert (
        x["gross"] == 5687241
        and x["primary"] == 4668517
        and x["secondary"] == 1018724
        and x["patient"] == 0
    )
    assert data["plans"][0]["deductible_applied"] == 400000
    assert len(data["letters"]) == 2
    for i, letter in enumerate(data["letters"]):
        with pymupdf.open(stream=base64.b64decode(letter["pdf"]), filetype="pdf") as d:
            text = " ".join(p.get_text() for p in d)
            assert (
                "Dana" in text
                and "left knee pain" in text
                and data["plans"][i]["issuer"] in text
            )
            assert "56,872.41" in text and "DRAFT" in text
    with wave.open(io.BytesIO(base64.b64decode(data["audio"]))) as snd:
        assert (
            snd.getnframes() > snd.getframerate()
            and len(set(snd.readframes(100000))) > 20
        )
    assert "rupee" in data["transcript"]
    assert {e["role"] for e in data["agents"] if e["status"] == "done"} == {
        "supervisor",
        "documents",
        "coding",
        "insurance",
        "coordinate",
        "critic",
        "communicate",
    }
    assert "Dana" not in str(data["agents"])


def test_live_events_and_cost_gate(client, monkeypatch):
    from claimdesk import guided

    body = {**MOCK, "treatment": "MRI"}

    def events():
        response = client.post(
            "/api/records/check",
            headers={"Accept": "application/x-ndjson"},
            data={"request": json.dumps(body)},
        )
        return [json.loads(line) for line in response.iter_lines()]

    result = events()[-1]["result"]
    assert {e["role"] for e in result["agents"] if e["status"] == "skipped"} == {
        "documents",
        "coding",
        "coordinate",
    }
    original = guided.benefits.estimate

    def incorrect(*args):
        ledger = original(*args)
        return ledger.model_copy(update={"patient": ledger.patient + 1})

    monkeypatch.setattr(guided.benefits, "estimate", incorrect)
    body["amount"] = "12841.56"
    frames = events()
    assert frames[-1]["type"] == "error" and all("result" not in e for e in frames)
    assert any(
        e.get("role") == "critic" and e.get("status") == "blocked" for e in frames
    )
    assert all(e.get("role") != "communicate" for e in frames)


def test_example_runs_same_check(client):
    files = []
    for name in ("estimate", "report"):
        source = client.get("/api/records/simulation/example/" + name)
        assert source.status_code == 200 and source.content.startswith(b"%PDF")
        files.append(("files", (name + ".pdf", source.content, "application/pdf")))
    res = client.post(
        "/api/records/check", data={"request": json.dumps(MOCK)}, files=files
    )
    assert res.status_code == 200, res.text[:180]
    assert len(res.json()["letters"]) == 2
    assert client.get("/api/records/simulation/example/other").status_code in (404, 422)
    assert (
        client.post(
            "/api/records/simulation/coverage",
            json={
                "provider": "cedar",
                "relationship": "employee",
                "treatment": "MRI",
                "service_date": "2026-07-02",
            },
        ).json()["status"]
        == "active"
    )


def test_single_plan_query_check(client):
    v = submit(
        client,
        plans=[{"key": "harbour", "role": "employee"}],
        question="Is MRI covered? The bill is INR 17,212.08",
    ).json()
    assert v["status"] == "covered"
    assert v["cost"]["gross"] == 1721208 and v["cost"]["secondary"] == 0
    assert v["cost"]["patient"] == 1104242
    assert v["needed"] and not v["letters"]


def test_question_separates_expense_from_policy_limit(client):
    text = "Will the policy cover my cataract surgery bill of INR 46,200 if the limit is INR 5 lakh?"
    res = submit(client, question=text)
    assert res.status_code == 200, res.text[:200]
    assert res.json()["cost"]["gross"] == 4620000
    assert submit(client, question=text, amount="47000").status_code == 422
    assert (
        submit(client, question="Can I claim MRI and cataract surgery?").status_code
        == 422
    )
    assert (
        submit(
            client, question="My MRI bill is INR 5600. My premium is INR 7200."
        ).json()["cost"]["gross"]
        == 560000
    )


def test_scanned_estimate(client):
    with pymupdf.open(stream=pdf(BILL), filetype="pdf") as doc:
        image = doc[0].get_pixmap(dpi=200).tobytes("png")
    r = client.post(
        "/api/records/check",
        data={"request": json.dumps(MOCK)},
        files=[("files", ("scan.png", image, "image/png"))],
    )
    assert r.status_code == 200, r.text[:200]
    body = r.json()
    assert body["cost"]["gross"] == 5687241 and len(body["letters"]) == 2


@pytest.mark.parametrize(
    "changes",
    [
        {"plans": []},
        {"plans": [MOCK["plans"][0]] * 2},
        {"plans": [MOCK["plans"][0], {"key": "cedar", "role": "dependent"}]},
        {"mode": "personal"},
        {"amount": "12345"},
        {"question": "Does physiotherapy qualify?"},
        {"date": None},
    ],
)
def test_mismatch_never_releases(client, changes):
    res = submit(client, [BILL], **changes)
    assert res.status_code == 422 and "cost" not in res.json()


@pytest.mark.parametrize(
    "changes,status",
    [
        ({"date": "2026-01-04"}, "waiting"),
        ({"date": "2027-02-18"}, "outside_period"),
        ({"treatment": "Cosmetic surgery"}, "excluded"),
        ({"treatment": "Other service"}, "unknown"),
    ],
)
def test_noncovered(client, changes, status):
    v = submit(client, **{"treatment": "MRI", "amount": "100", **changes}).json()
    assert v["status"] == status and not v.get("cost") and not v.get("letters")


def test_evidence_hold(client):
    res = submit(
        client, [BILL, "MRI report\nPatient: Dana\nFindings: right knee injury"]
    )
    assert res.status_code == 422 and "laterality" in res.text
    assert submit(client, [BILL, BILL]).status_code == 422


def test_public_wording_never_receives_mock_benefits(client, tmp_path):
    meta = policy.Metadata(
        insurer="Training",
        product="Plan A",
        version="1",
        profile="uploaded",
        title="Contract",
    )
    key = policy.ingest(
        pdf("1.1 MRI treatment and scans require prior authorization."),
        meta,
        tmp_path / "policies.sqlite",
    )
    v = submit(
        client,
        mode="personal",
        plans=[{"key": key, "role": "unknown"}],
        treatment="MRI",
        amount="20000",
    ).json()
    assert v["status"] == "review" and v["plans"][0]["evidence"][0]["page"] == 1
    statement = {"eligible": "16000", "primary": "12000", "confirmed": True}
    paid = {
        "mode": "personal",
        "plans": [{"key": key, "role": "primary"}],
        "treatment": "MRI",
        "statement": statement,
    }
    assert submit(client, **paid).status_code == 422
    x = submit(client, **paid, amount="21000").json()
    assert x["cost"]["patient"] == 900000 and not x["letters"]
    assert not v.get("cost") and "cedar" not in str(v).lower()
    assert (
        submit(
            client,
            mode="personal",
            plans=[{"key": "a" * 64, "role": "unknown"}],
            treatment="MRI",
        ).status_code
        == 422
    )


def test_limit_is_not_cost(client):
    v = submit(client, question="Is MRI included with INR 5 lakh cover?").json()
    assert v["status"] == "covered" and not v.get("cost")
    assert submit(client, question="MRI bill -500 INR on 2026-04-15").status_code == 422
