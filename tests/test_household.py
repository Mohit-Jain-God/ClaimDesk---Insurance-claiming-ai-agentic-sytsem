"""Synthetic household acceptance checks. No real records or model calls."""

import json
from uuid import uuid4

import pymupdf
import pytest
from test_orchestration import row, start
from tests_helpers import pdf

from claimdesk import insurers
from claimdesk.coding import suggest
from claimdesk.documents import Document
from claimdesk.intake import inspect_documents

pytest_plugins = ["test_orchestration"]
ASK = "How much will I pay across both plans?"
QUESTION = "My husband needs knee surgery costing 4.5 lakh and I have physiotherapy bills of 30 thousand. We have two corporate insurance policies. How much will we need to pay?"
PT = "Physiotherapy invoice\nPatient: Priya\nMember ID: M101\nProcedure: Physiotherapy\nFindings: left knee stiffness\nService: Therapeutic exercise for strength, 30 minutes\nInvoice number: U709\nGrand total: INR 30,000"
REPORT = "MRI report\nPatient: Aarav\nFindings: right knee injury"
ESTIMATE = "Surgery estimate\nPatient: Aarav\nMember ID: M102\nSite: right knee\nTreatment: ACL reconstruction\nEstimated cost: INR 4,50,000"


def submit(
    client, files=(), question=ASK, entries=None, path=None, revision=None, note=""
):
    url = path or "/api/cases/" + str(uuid4())
    body = {
        "request": json.dumps(
            {
                "entries": entries or [{}],
                "question": question,
                "conversation": True,
                "note": note,
            }
        )
    }
    if revision is not None:
        body.update(revision=str(revision), edit="true")
    response = client.post(
        url,
        data=body,
        files=[
            ("documents", (str(uuid4()) + ".pdf", pdf(t), "application/pdf"))
            for t in files
        ],
    )
    assert response.status_code == 202, response.text
    return url, client.get(url).json()


def test_mixed_records_and_letters(client):
    path, v = submit(client, [REPORT, PT, ESTIMATE], QUESTION)
    assert v["status"] == "COMPLETED", v.get("findings")
    assert v["totals"]["gross"] == 48000000
    assert v["totals"]["patient"] == 0
    assert v["letters"]
    assert client.get(path + "/pdf/primary").status_code == 409
    assert client.get(path + "/pdf/primary?member=M104&revision=0").status_code == 409
    for member, recipient, amount, side, other in [
        ("M101", "Cedar Health", "18,000", "left knee stiffness", "Aarav"),
        ("M102", "Harbour Care", "3,52,400", "right knee injury", "Priya"),
    ]:
        for kind in ("primary", "secondary"):
            r = client.get(path + f"/pdf/{kind}?member={member}&revision=0")
            assert r.status_code == 200
            with pymupdf.open(stream=r.content, filetype="pdf") as d:
                text = " ".join(page.get_text() for page in d)
                assert side in text and other not in text and "DRAFT" in text
                assert ("97110" in text) == (member == "M101")
                if kind == "primary":
                    assert recipient in text and amount in text
                assert "4,80,000" not in text
    assert (
        client.get(path + "/pdf/reimbursement?member=M102&revision=0").status_code
        == 409
    )
    _, changed = submit(
        client, [PT, REPORT.replace("right", "left"), ESTIMATE], path=path, revision=0
    )
    assert "output" not in changed
    for revision in [0, 1]:
        assert (
            client.get(
                path + f"/pdf/primary?member=M101&revision={revision}"
            ).status_code
            == 409
        )
    _, fixed = submit(client, [PT, ESTIMATE, REPORT], path=path, revision=1)
    assert fixed["status"] == "COMPLETED"
    assert client.get(path + "/pdf/primary?member=M101&revision=0").status_code == 409


def test_explicit_order_and_unseen_member(db, monkeypatch):
    monkeypatch.setitem(insurers.NAMES, "N958", "Dara")
    monkeypatch.setitem(insurers.EMPLOYER, "N958", "harbour")
    other = pdf(
        "Hospital invoice\nPatient: Dara\nMember ID: N958\nTreatment: MRI\nInvoice total: 8142.07"
    )
    v = start(
        db,
        row("N958", 814207),
        row("M101", 3000000, "Physiotherapy"),
        files=[pdf(PT), other],
    )
    assert v["status"] == "COMPLETED"
    assert v["document_groups"] == [[2], [1]]
    assert v["draft_options"][0]["needed"]
    assert not v["draft_options"][1]["needed"]
    assert v["output"]["ledgers"][0]["primary"] == 0
    assert v["output"]["ledgers"][0]["secondary"] == 282786


def test_ask_for_ids_then_resume(client):
    path, v = submit(client, question=QUESTION)
    assert v["status"] == "WAITING_FOR_CLARIFICATION" and "output" not in v
    assert len(v["request"]["entries"]) == 2
    assert sorted(r["bill"]["gross"] for r in v["request"]["entries"]) == [
        3000000,
        45000000,
    ]
    _, v = submit(
        client,
        question=QUESTION,
        entries=v["request"]["entries"],
        path=path,
        revision=0,
        note="Physiotherapy M101, knee surgery M102",
    )
    assert v["status"] == "COMPLETED" and v["totals"]["gross"] == 48000000
    assert not v["letters"]


def test_explicit_question_ids(client):
    _, v = submit(
        client,
        question="M103 needs MRI costing INR 48001 and M104 needs physiotherapy costing INR 12000. How much will I owe?",
    )
    assert v["status"] == "COMPLETED" and v["totals"]["gross"] == 6000100


@pytest.mark.parametrize(
    "files",
    [
        [PT, ESTIMATE, "MRI report\nFindings: right knee injury"],
        [PT, ESTIMATE, REPORT.replace("Aarav", "Unknown")],
        [PT, ESTIMATE.replace("Aarav", "Priya")],
        [PT, ESTIMATE, PT.replace("U709", "U710")],
        [PT, ESTIMATE, REPORT + "\nMember ID: M101"],
        [PT, ESTIMATE + "\nInvoice number: U709"],
        [PT, ESTIMATE, REPORT.replace("right", "left")],
    ],
)
def test_unresolved_or_duplicate_evidence(db, files):
    v = start(db, {}, files=list(map(pdf, files)))
    assert "output" not in v and not v["letters"]


def test_no_cross_patient_financial_match(client):
    _, v = submit(
        client,
        [PT.replace("30,000", "4,50,000"), ESTIMATE.replace("4,50,000", "30,000")],
        QUESTION,
    )
    assert "output" not in v and any(f["field"] == "bill" for f in v["findings"])


def test_missing_draft_evidence_is_local(db):
    v = start(db, {}, q="Prepare pre-authorization", files=[pdf(PT), pdf(ESTIMATE)])
    assert "output" not in v
    assert any("M102" in f["reason"] for f in v["findings"])


def test_pt_scope_and_uncertainty(monkeypatch):
    monkeypatch.delenv("CLAIMDESK_CODE_REFERENCE", raising=False)

    def proposals(text):
        return suggest(
            inspect_documents([("x", Document("application/pdf", pdf(text)))])
        )

    hints = proposals(PT)
    assert (
        len(hints) == 1 and hints[0]["code"] == "97110" and hints[0]["review_required"]
    )
    assert "strength" in hints[0]["quote"] and hints[0]["source"]
    assert proposals(PT + "\nDocumented code: PT-88") == []
    assert not proposals(PT.replace("Therapeutic exercise", "No therapeutic exercise"))
    assert not proposals(
        PT.replace("Therapeutic exercise for strength, 30 minutes", "exercise")
    )
    assert (
        proposals(
            PT.replace(
                "Therapeutic exercise for strength, 30 minutes",
                "Low complexity initial physical therapy evaluation",
            )
        )[0]["code"]
        == "97161"
    )


def test_ambiguous_followup_cannot_bind_two_ids_to_one_person(client):
    path, v = submit(client, question=QUESTION)
    _, res = submit(
        client,
        question=QUESTION,
        entries=v["request"]["entries"],
        path=path,
        revision=0,
        note="Physiotherapy M101, physiotherapy M103, knee surgery M102",
    )
    assert "output" not in res
    assert not res["request"]["entries"][1]["member_id"]


def test_member_named_in_question_must_match_evidence(client):
    _, v = submit(
        client,
        [PT, ESTIMATE, REPORT],
        "How much will M102 pay for physiotherapy and M101 for knee surgery?",
    )
    assert "output" not in v


def test_checklist_cannot_borrow_report_from_another_member(client):
    path, v = submit(client, [PT, ESTIMATE], "What documents are missing?")
    assert any("M102" in item and "clinical" in item for item in v["needed"])
    assert any("M102" in item for item in v["output"]["missing"])
    path, v = submit(client, [PT, ESTIMATE])
    assert v["letters"] and v["reimbursement"]
    assert client.get(path + "/pdf/reimbursement?member=M101").status_code == 200
    assert client.get(path + "/pdf/primary?member=M102").status_code == 409


def test_code_request_uses_specific_cited_evidence(client):
    _, v = submit(client, [PT], "Which CPT code should I review?")
    assert v["status"] == "COMPLETED" and v["codes"][0]["code"] == "97110"
    assert not v["totals"]
    _, v = submit(
        client,
        [PT.replace("Therapeutic exercise for strength, 30 minutes", "physiotherapy")],
        "Which CPT code should I review?",
    )
    assert v["status"] == "WAITING_FOR_DOCUMENTS" and not v["codes"]


def test_dropped_conflicting_household_report_stays_on_hold(client):
    path, v = submit(client, [PT, ESTIMATE, REPORT.replace("right", "left")])
    assert v["status"] == "WAITING_FOR_DOCUMENTS"
    _, v = submit(client, [PT, ESTIMATE], path=path, revision=0)
    assert v["status"] == "WAITING_FOR_DOCUMENTS" and "output" not in v


def test_question_only_then_add_records(client):
    path, v = submit(client, question=QUESTION)
    _, v = submit(
        client,
        [PT, REPORT, ESTIMATE],
        question=QUESTION,
        entries=v["request"]["entries"],
        path=path,
        revision=0,
    )
    assert v["status"] == "COMPLETED" and v["totals"]["gross"] == 48000000
    assert v["letters"]


def test_household_title_covers_both_members(client):
    _, v = submit(client, [PT, REPORT, ESTIMATE])
    assert v["title"] == "Priya & Aarav · Household"


def test_bare_bill_totals_cannot_be_exchanged(client):
    _, v = submit(
        client,
        [PT, REPORT, ESTIMATE],
        "My husband needs knee surgery, bill 30000 and I have physiotherapy, bill 450000. How much will I pay?",
    )
    assert "output" not in v and any(f["field"] == "bill" for f in v["findings"])
