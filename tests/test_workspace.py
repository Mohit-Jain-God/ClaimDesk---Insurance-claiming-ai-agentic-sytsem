import io
import wave
from uuid import uuid4

import pymupdf
import pytest
from fastapi.testclient import TestClient
from test_orchestration import row, start
from tests_helpers import pdf

from claimdesk.api import app
from claimdesk.cases import Store, store


@pytest.fixture
def db(tmp_path):
    db = Store(tmp_path)
    app.dependency_overrides[store] = lambda: db
    yield db
    app.dependency_overrides.pop(store)
    db.conn.close()


client = TestClient(app)


def test_spoken_units():
    from claimdesk.speech import spoken

    assert spoken(101, "en") == "1 rupee and 1 paisa"
    assert (
        spoken(9876543201, "en")
        == "9 crore 87 lakh 65 thousand 4 hundred 32 rupees and 1 paisa"
    )
    assert spoken(10000, "mr") == "शंभर रुपये"
    assert spoken(6712345, "hi") == "67 हज़ार 1 सौ 23 रुपये 45 पैसे"


@pytest.mark.parametrize(
    "member,cost,treatment,expected",
    [
        (
            "M101",
            30000,
            "Physiotherapy",
            [(4000, 1000, 2500, 0, 18000, 18000), (9000, 500, 4100, 0, 16400, 12000)],
        ),
        (
            "M102",
            450000,
            "ACL reconstruction",
            [
                (9000, 500, 88100, 0, 352400, 352400),
                (4000, 1000, 44500, 500, 280000, 97600),
            ],
        ),
    ],
)
def test_campus_v1_independent(db, member, cost, treatment, expected):
    v = start(db, row(member, cost * 100, treatment))
    ledger = v["output"]["ledgers"][0]
    for position, paid, vector in zip(
        ("first", "second"), ("primary", "secondary"), expected, strict=True
    ):
        info = ledger[position]
        assert [
            info[k]
            for k in (
                "deductible_applied",
                "copayment",
                "coinsurance",
                "oop_relief",
                "normal",
            )
        ] + [ledger[paid]] == [n * 100 for n in vector]
    assert ledger["patient"] == 0


def test_scenario_isolation(db, tmp_path):
    first = start(db, row("M103", 8712301))
    other = start(db, row("M104", 91234))
    root = "/api/cases/" + first["case_id"]
    turn = {"revision": 0, "turn": 1, "text": "What if surgery costs 550000 instead?"}
    assert client.post(root + "/turn", json=turn).status_code == 200
    assert client.post(root + "/turn", json=turn).status_code == 409
    reopened = Store(tmp_path)
    view = reopened.snapshot(first["case_id"])
    reopened.conn.close()
    assert view["scenario"]["ledgers"][0]["bill"]["gross"] == 55000000
    assert view["output"] == first["output"]
    assert not db.snapshot(other["case_id"]).get("scenario")
    assert (
        client.post(
            root + "/turn",
            json=dict(turn, turn=2, text="Why did the second insurer contribute less?"),
        ).status_code
        == 200
    )
    assert "₹2,70,000" in db.snapshot(first["case_id"])["messages"][-1]["answer"]
    assert (
        client.post(
            root + "/turn",
            json=dict(turn, turn=3, text="Go back to the original calculation"),
        ).status_code
        == 200
    )
    assert not db.snapshot(first["case_id"])["scenario"]


def test_outputs(db):
    v = start(
        db,
        {},
        files=[
            pdf(
                "Hospital Invoice\nPatient: Zoya\nMember ID: M103\nTreatment: MRI\nInvoice total: INR 67123.45\nFindings: knee pain"
            )
        ],
    )
    root = "/api/cases/" + v["case_id"]
    for kind in (
        "primary",
        "secondary",
        "report",
        "summary",
        "checklist",
        "reimbursement",
    ):
        r = client.get(root + "/pdf/" + kind)
        assert r.status_code == 200
        with pymupdf.open(stream=r.content, filetype="pdf") as doc:
            text = " ".join(p.get_text() for p in doc)
            assert "67,123.45" in text and "Zoya" in text
    for lang in ("en", "hi", "mr"):
        r = client.get(root + "/audio/" + lang)
        with wave.open(io.BytesIO(r.content)) as audio:
            assert audio.getnframes() > 5 * audio.getframerate()
            assert len(set(audio.readframes(audio.getnframes()))) > 100


def test_hold_blocks_outputs(db):
    v = start(db, row("M108"))
    for path in ("pdf/primary", "pdf/report", "audio/en"):
        assert client.get("/api/cases/" + v["case_id"] + "/" + path).status_code == 409


def test_report_keeps_each_member_with_table(db):
    rows = [
        row(f"M{n}", 13252739 + n, schedule="S108" if n == 108 else "")
        for n in [101, 102, 103, 104, 107, 108]
    ]
    v = start(db, *rows)
    response = client.get("/api/cases/" + v["case_id"] + "/pdf/report")
    with pymupdf.open(stream=response.content, filetype="pdf") as doc:
        assert len(doc) > 1
        for i, page in enumerate(doc, 1):
            text = page.get_text()
            assert f"Page {i}" in text
            assert text.count(" / MRI / ") == text.count("Submitted expense")
            assert max(b[2] for b in page.get_text("blocks")) <= page.rect.width


def test_first_turn(db):
    root = "/api/cases/" + str(uuid4())
    assert (
        client.post(
            root,
            data={
                "request": '{"question":"My surgery estimate is 450000.","conversation":true}'
            },
        ).status_code
        == 202
    )
    v = client.get(root).json()
    assert v["request"]["entries"][0]["bill"]["gross"] == 45000000
    assert "member" in v["messages"][0]["answer"].lower()


def test_member_context_and_no_repeat_lookups(db):
    v = start(db, row("M103", 1778333), row("M104", 3333333))
    url = "/api/cases/" + v["case_id"] + "/turn"

    def ask(n, text):
        return client.post(url, json={"turn": n, "revision": 0, "text": text}).json()

    assert (
        "Which patient" in ask(1, "Which policy paid more?")["messages"][-1]["answer"]
    )
    answer = ask(2, "For Noor, which policy paid more?")["messages"][-1]
    assert "Harbour Care" in answer["answer"]
    assert answer["member"] == "M104"
    result = ask(3, "And what is the remaining deductible?")
    assert "Noor" in result["messages"][-1]["answer"]
    assert not ask(4, "What if the bill increases by -20%?").get("scenario")
    assert len(result["events"]) == len(v["events"])


def test_invalid_amount_never_becomes_scenario(db):
    v = start(db)
    url = "/api/cases/" + v["case_id"] + "/turn"
    for i, text in enumerate(
        (
            "What if it is 15000 or 26000?",
            "What if my bill decreases by 2.5%?",
            "What if coverage is -1000?",
            "What if I use only the secondary insurer?",
        ),
        1,
    ):
        res = client.post(url, json={"turn": i, "revision": 0, "text": text})
        assert res.status_code == 200
        assert not res.json().get("scenario")


def test_hypothetical_terms_and_split(db):
    v = start(
        db,
        {
            **row("M103"),
            "bill": {
                "gross": 12345678,
                "excluded": 81234,
                "nonpayable": 1,
                "adjustment": 20,
            },
        },
    )
    change = {
        "member": "M103",
        "remaining": 10000,
        "deductible": 0,
        "sublimit": 5000,
        "coinsurance_bps": 4000,
    }
    url = "/api/cases/" + v["case_id"] + "/turn"
    res = client.post(
        url, json={"turn": 1, "revision": 0, "text": "Compare", "change": change}
    ).json()
    assert res["scenario"]["ledgers"][0]["primary"] == 5000
    assert (
        res["scenario"]["totals"]["eligible_patient"][0] + 81235
        == res["scenario"]["totals"]["patient"]
    )
    assert client.get("/api/cases/" + v["case_id"] + "/pdf/report").status_code == 409


def test_denied_live_followup(db):
    v = start(db)
    r = client.post(
        "/api/cases/" + v["case_id"] + "/turn",
        json={"turn": 1, "revision": 0, "text": "Explain", "live": True},
    )
    assert r.status_code == 422
    assert len(db.snapshot(v["case_id"])["messages"]) == 1
