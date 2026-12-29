"""Independent review cases for ClaimDesk main 7ed3b5c.

Copy to tests/ and run from the repository root with
python -m pytest -q tests/test_claimdesk_review.py
These are proposed acceptance checks. Failures expose discrepancies in this
revision. The first 15 tests use synthetic inputs with no Gemini calls. Four
optional checks use the installed MiniLM model and local PRUHealth Group index.
"""

import json

import pytest
from fastapi.testclient import TestClient

from claimdesk import care_route, policy_qa
from claimdesk.api import app
from claimdesk.contracts import PolicyExplanation
from claimdesk.provider import ProviderError


@pytest.fixture()
def check(monkeypatch, tmp_path):
    monkeypatch.setenv("CLAIMDESK_RECORDS", "1")
    monkeypatch.setenv("CLAIMDESK_RECORDS_DIR", str(tmp_path))
    monkeypatch.setenv("CLAIMDESK_LIVE", "0")
    monkeypatch.setenv("CLAIMDESK_DEMO", "0")
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:

        def submit(question):
            body = {
                "question": question,
                "mode": "simulation",
                "date": "2026-06-02",
                "plans": [
                    {"key": "cedar", "role": "employee"},
                    {"key": "harbour", "role": "dependent"},
                ],
            }
            return client.post("/api/records/check", data={"request": json.dumps(body)})

        yield submit


@pytest.mark.parametrize(
    "amount,rupees,required",
    [
        ("₹2 lakh", 200000, True),
        ("₹2,00,000", 200000, True),
        ("₹2 lakhs", 200000, False),
        ("₹1.5 lakhs", 150000, False),
        ("₹2L", 200000, False),
        ("₹2 lac", 200000, False),
        ("₹2 crores", 20000000, False),
        ("₹2 lakh 50,000", 250000, False),
    ],
)
def test_no_silent_truncation(check, amount, rupees, required):
    r = check(f"My knee surgery bill is {amount}. How much do I pay?")
    if not required and r.status_code == 422:
        assert r.json().get("detail") and not r.json().get("cost")
        return
    assert r.status_code == 200
    result = r.json()
    if not required and not result.get("cost"):
        assert result.get("needed") and not result.get("letters")
        return
    assert result["cost"]["gross"] == rupees * 100, amount


@pytest.mark.parametrize("pair", ["MRI and knee surgery", "MRI and chemotherapy"])
def test_one_expense_needs_one_confirmed_treatment(check, pair):
    r = check(f"I need {pair}. My bill is ₹2 lakh.")
    assert r.status_code in (200, 422)
    result = r.json()
    assert not result.get("cost") and not result.get("letters"), pair
    assert result.get("status") != "covered"


@pytest.mark.parametrize("status", ["was rejected", "has been rejected"])
def test_do_not_restart_a_rejected_cashless_request(status):
    route = care_route.identify(
        {
            "treatment": "",
            "question": f"I am admitted and my cashless request {status}.",
        }
    )
    assert route["kind"] in {"alternative", "clarify"}, route


@pytest.mark.parametrize("payment", ["a deposit", "only part of the bill"])
def test_partial_payment_is_not_a_paid_final_bill(payment):
    route = care_route.identify(
        {
            "treatment": "",
            "question": f"I am admitted. I have paid {payment}.",
        }
    )
    assert not route["paid"], route


def test_exact_quote_does_not_justify_reversing_a_waiting_period():
    # Exercise the validator directly with synthetic output. No model is invoked.
    quote = "A waiting period applies to hip replacement surgery."
    wrong = "No waiting period applies to hip replacement surgery."
    proposal = PolicyExplanation(
        points=[{"index": 0, "quote": quote, "explanation": wrong}]
    )
    try:
        points = policy_qa.check_points(proposal, [{"quote": quote}])
    except ProviderError:
        return
    assert all(point.explanation != wrong for point in points)


@pytest.mark.parametrize(
    "question,required_pages",
    [
        ("Which insurer pays first when I have two policies?", {40}),
        ("I have multiple policies. Can I choose the primary insurer?", {40}),
        ("Does a waiting period or exclusion apply to hip replacement?", {32, 33}),
        ("What documents do I need for reimbursement?", {43}),
    ],
)
def test_pru_group_evidence(question, required_pages):
    """Optional local integration checks. Page labels apply to one exact PDF only."""
    import hashlib

    from claimdesk import policy, records

    db = records.records_directory() / "policies.sqlite"
    if not db.is_file():
        pytest.skip("Optional PRUHealth Group index is absent.")
    digest = "75c667a6e9efae76e4163a22c80ecc8795de5050ffee982a75e5317f89b500a6"
    key = next(
        (
            p["id"]
            for p in policy.catalog(db)
            if p["profile"] == "verified_public"
            and p["version"] == "PRUHLGP27037V012627"
            and hashlib.sha256(policy.original(p["id"], db)).hexdigest() == digest
        ),
        None,
    )
    if not key:
        pytest.skip("Optional PRUHealth Group edition PRUHLGP27037V012627 is absent.")
    result = policy_qa.prepare(key, question, db)
    pages = {e["page"] for e in result["evidence"] if e["citation_verified"]}
    assert required_pages <= pages, (question, pages)
