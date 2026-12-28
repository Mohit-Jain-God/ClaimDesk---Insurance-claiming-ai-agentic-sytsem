"""Local group workflow with invented records and an isolated library."""

import json

import pytest
from fastapi.testclient import TestClient
from tests_helpers import pdf

from claimdesk import policy
from claimdesk.api import app

ROOT = "/api/records/group"
PASS = "temporary-credential-for-test"


def browser():
    return TestClient(
        app, base_url="http://127.0.0.1:8000", headers={"X-ClaimDesk": "group"}
    )


def post(c, path, code=200, **body):
    r = c.post(ROOT + "/" + path, json=body)
    assert r.status_code == code, r.text[:160]
    return r.json()


def state(c):
    return c.get(ROOT + "/session").raise_for_status().json()


def accept(invitation):
    c = browser()
    post(
        c,
        "activate",
        email=invitation["email"],
        token=invitation["token"],
        password=PASS,
    )
    return c


@pytest.fixture
def owner(tmp_path, monkeypatch):
    monkeypatch.setenv("CLAIMDESK_RECORDS", "1")
    monkeypatch.setenv("CLAIMDESK_RECORDS_DIR", str(tmp_path))
    edition = policy.ingest(
        pdf("1.1 Physiotherapy requires a referral and a treatment plan."),
        policy.Metadata(
            insurer="Unit Test",
            product="Group A",
            version="G1",
            profile="uploaded",
            title="Test",
        ),
        tmp_path / "policies.sqlite",
    )
    c = browser()
    assert state(c)["setup"]
    post(c, "setup", email="operator@example.org", password=PASS)
    post(browser(), "setup", 409, email="other@example.org", password=PASS)
    assert state(c)["user"]["role"] == "insurer"
    return c, {
        "edition": edition,
        "reference": "R-58",
        "start": "2026-01-01",
        "end": "2026-12-31",
        "limit": "125000.50",
        "terms": "See schedule page 4",
    }


def company(owner, label):
    c, body = owner
    return accept(
        post(c, "companies", **body, name=label, hr=label + "@example.org")["invites"][
            0
        ]
    )


def test_roles_and_isolation(owner):
    officer, body = owner
    post(
        officer,
        "companies",
        422,
        **(body | {"end": "2025-01-02"}),
        name="No",
        hr="no@example.org",
    )
    h1 = company(owner, "north")
    h2 = company(owner, "south")
    row = {"name": "Jay", "email": "jay@example.org", "member": "E57"}
    stale = h2.post(
        ROOT + "/enroll",
        json={"people": [row]},
        headers={"X-Group-Account": str(state(h1)["user"]["id"])},
    )
    assert stale.status_code == 401
    assert not state(h2)["roster"]
    post(h1, "enroll", 409, people=[row, row])
    assert not state(h1)["roster"]
    invite = post(h1, "enroll", people=[row])["invites"][0]
    emp = accept(invite)
    post(browser(), "activate", 403, **invite, password=PASS)
    s = state(emp)
    assert (
        s["company"]["limit_paise"] == 12500050 and s["members"][0]["member"] == "E57"
    )
    assert "roster" not in s and "reviews" not in state(h1)
    post(emp, "enroll", 403, people=[row])
    ident = state(h1)["roster"][0]["id"]
    post(h2, "disable", 404, id=ident)
    post(h1, "dependents", id=ident, member="D61", name="Rey", relation="Parent")
    assert len(state(emp)["members"]) == 2
    post(h1, "disable", id=ident)
    assert state(emp)["user"] is None
    post(browser(), "login", 403, email=row["email"], password=PASS)
    post(officer, "logout")
    assert state(officer)["user"] is None
    post(officer, "login", email="operator@example.org", password=PASS)
    assert len(state(officer)["companies"]) == 2


def test_review_roundtrip(owner):
    operator, _ = owner
    hr = company(owner, "east")
    invite = post(
        hr,
        "enroll",
        people=[{"name": "Jay", "email": "jay@example.org", "member": "E57"}],
    )["invites"][0]
    emp = accept(invite)
    beneficiary = state(emp)["members"][0]["id"]
    data = {
        "member": beneficiary,
        "treatment": "Physiotherapy",
        "date": "2026-07-04",
        "question": "Are sessions included?",
        "share": True,
    }

    def check(payload, doc=None):
        return emp.post(
            ROOT + "/check",
            data={"request": json.dumps(payload)},
            files={"files": ("bill.pdf", pdf(doc), "application/pdf")} if doc else None,
        )

    assert check(data | {"date": "2027-01-01"}).status_code == 422
    assert check(data | {"member": beneficiary + 200}).status_code == 404
    assert check(data | {"edition": "unassigned"}).status_code == 422
    assert check(data, "Member ID: WRONG\nEstimated cost: INR 2500").status_code == 422
    assert not state(operator)["reviews"]
    r = check(data | {"share": False})
    assert r.status_code == 200 and r.json()["cost"] is None
    plain = check(
        data
        | {
            "treatment": "",
            "question": "They admitted me. How does cashless work?",
            "share": False,
        }
    )
    assert plain.status_code == 200
    guide = plain.json()["guidance"]
    assert guide["route"]["setting"] == "admitted"
    assert "draft" not in guide and "tasks" not in guide
    assert not state(operator)["reviews"]
    paid = check(
        data
        | {
            "share": False,
            "amount": "3456.19",
            "statement": {"eligible": "3000", "primary": "2756.01", "confirmed": True},
        }
    )
    assert paid.status_code == 200 and paid.json()["cost"]["patient"] == 70018
    assert paid.json()["cost"]["primary"] == 275601
    assert not paid.json()["letters"]
    assert not state(operator)["reviews"]
    r = check(
        data,
        "Hospital invoice\nMember ID: E57\nGrand total: INR 2500\nTreatment: Physiotherapy",
    )
    assert r.status_code == 200, r.text[:180]
    assert r.json()["plans"][0]["evidence"][0]["page"] == 1
    review = state(operator)["reviews"][0]
    assert "bill.pdf" not in str(review) and "Grand total" not in str(review)
    assert "sessions" not in str(state(hr))
    target = {"id": review["id"]}
    for client in (hr, emp):
        post(client, "investigate", 403, **target)
    post(operator, "investigate", 422, **target, edition="another")
    report = post(operator, "investigate", **target)
    assert report["findings"][0]["sources"][0]["page"] == 1
    assert "referral" in report["draft"]
    assert "Jay" not in str(report)
    assert state(emp)["reviews"][0]["reply"] is None
    body = {"id": review["id"], "reply": "Please request the referral."}
    post(hr, "reply", 403, **body)
    post(operator, "reply", **body)
    assert state(emp)["reviews"][0]["reply"] == body["reply"]
    post(operator, "reply", 409, **body)
    post(operator, "investigate", 409, **target)
