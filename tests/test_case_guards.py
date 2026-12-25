from uuid import uuid4

import pymupdf
import pytest
from test_orchestration import row, start
from tests_helpers import pdf

from claimdesk import insurers, policy
from claimdesk.cases import Store
from claimdesk.planning import Request


@pytest.fixture
def db(tmp_path):
    instance = Store(tmp_path)
    yield instance
    instance.conn.close()


def test_unknown_scope(db):
    v = start(db, q="What is my policy's room rent limit?")
    assert "output" not in v


def test_edition_cannot_be_used_as_campus_coverage(db):
    v = start(db, edition="a" * 64)
    assert "output" not in v


def test_model_cannot_expand_explicit_request_to_draft():
    from claimdesk.planning import Proposal, decide

    with pytest.raises(ValueError):
        decide(
            Request(question="What is the waiting period?"),
            ["POLICY_QUESTION"],
            True,
            Proposal(intents=["PRE_AUTHORIZATION_PREPARATION"], actions=["draft"]),
        )


def test_abandoned_job_is_recoverable_as_failed_after_restart(db, tmp_path):
    k = str(uuid4())
    db.claim(k, -1)
    db.conn.close()
    new = Store(tmp_path)
    assert new.snapshot(k)["status"] == "FAILED"
    new.conn.close()


def test_multiple_totals_in_one_document(db):
    d = pdf("Hospital Invoice\nInvoice total: INR 45000\nEstimated cost: INR 450000")
    v = start(db, row(gross=None), files=[d])
    assert "output" not in v


def test_no_silent_narrowing(db):
    v = start(db, row(treatment="MRI"), q="How much will I pay for physiotherapy?")
    assert "output" not in v


def test_no_stale_date(db):
    f = pdf(
        "Hospital Invoice\nPatient: Zoya\nInvoice date: 2025-10-01\nNet amount: INR 23456"
    )
    v = start(db, row(gross=None), files=[f])
    assert "output" not in v


def test_conflicting_side_cannot_drop_report(db):
    a = pdf("MRI report\nFindings: left knee")
    b = pdf("Surgery estimate\nSite: right knee\nEstimated cost: INR 40000")
    v = start(db, row(gross=None), files=[a, b])
    w = start(db, row(gross=None), files=[b], key=v["case_id"], rev=0)
    assert "output" not in w


def test_missing_schedule_does_not_expose_benefits(db):
    v = start(db, row("M108"))
    assert all(
        "terms" not in p
        for group in v["sources"]
        for p in group
        if p["status"] == "schedule missing"
    )


def test_weak_clause(db, monkeypatch):
    questions = []

    def weak(key, question):
        questions.append(question)
        return {
            "status": "INSUFFICIENT_EVIDENCE",
            "conclusion": "",
            "evidence": [],
            "metadata": {},
            "required_information": [],
            "model": "test",
        }

    monkeypatch.setattr(policy, "search", weak)
    v = start(db, q="What does the policy cover?", edition="b" * 64)
    assert len(set(questions)) == 2 and v["status"] == "REQUIRES_REVIEW"


def test_corrected_amount(db):
    d = pdf("Hospital Invoice\nInvoice total: INR 45000")
    v = start(db, row(gross=45000000), files=[d])
    assert v["status"] == "WAITING_FOR_CLARIFICATION"
    w = start(db, row(gross=4500000), key=v["case_id"], rev=0)
    assert w["output"]["ledgers"][0]["bill"]["gross"] == 4500000


def test_revision_limit(db):
    v = start(db, {})
    for rev in range(3):
        v = start(db, {}, key=v["case_id"], rev=rev)
    assert v["status"] == "REQUIRES_REVIEW"


def test_recover_transient(db, monkeypatch):
    saved = insurers.lookup
    attempts = []

    def recover(provider, q):
        attempts.append(provider)
        if len(attempts) == 1:
            raise TimeoutError()
        return saved(provider, q)

    monkeypatch.setattr(insurers, "lookup", recover)
    assert start(db)["status"] == "COMPLETED" and attempts == [
        "cedar",
        "cedar",
        "harbour",
    ]


def test_real_cross_format_duplicate(db):
    raw = pdf(
        "Hospital Invoice\nInvoice number: 98765\nPatient: Zoya\nInvoice total: INR 12345"
    )
    with pymupdf.open(stream=raw, filetype="pdf") as doc:
        image = doc[0].get_pixmap(dpi=180).tobytes("png")
    k = str(uuid4())
    db.claim(k, -1)
    db.execute(
        k,
        Request(question="How much will I owe?", entries=[row(gross=None)]),
        [("application/pdf", raw), ("image/png", image)],
    )
    v = db.snapshot(k)
    assert v["status"] == "WAITING_FOR_DOCUMENTS" and any(
        "duplicate" in x["reason"] for x in v["findings"]
    ), v["findings"]
