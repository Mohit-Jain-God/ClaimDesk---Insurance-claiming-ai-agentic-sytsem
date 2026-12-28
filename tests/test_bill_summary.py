"""Synthetic two-table statements. No patient or insurer data."""

import io
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
from tests_helpers import pdf

from claimdesk.api import app


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setenv("CLAIMDESK_RECORDS", "1")
    return TestClient(app, base_url="http://127.0.0.1:8000")


BODY = """BILL SUMMARY
In INR
Service Amount
Total Service Amount 96,600
Professional charges
Amount Paid to Consultant 21,900
Amount Paid to Elm Health 5,000
Total Professional Charges 26,900
Total 123,500
Receipt No Amount
1 0100 Received cheque 40,000
2 0101 Received cheque from sponsor 23,100
Total 63,100
Outstanding Amount 60,400"""


def upload(client, data, name="unknown.pdf", mime="application/pdf"):
    return (
        client.post(
            "/api/records/review",
            data={"kind": "bill"},
            files={"file": (name, data, mime)},
        )
        .raise_for_status()
        .json()
    )


def test_two_tables(client):
    for body in [
        BODY,
        BODY.replace("Total 123,500", "Total\n123,500").replace(
            "Total 63,100", "Total | 63,100"
        ),
    ]:
        r = upload(client, pdf(body))
        assert r["balance"] == {"status": "matched", "remaining": 6040000}
        assert r["figures"] == {
            "net": 12350000,
            "receipts": 6310000,
            "outstanding": 6040000,
        }
        assert {s["field"] for s in r["sources"]} == {"net", "receipts", "outstanding"}
        assert all(s["page"] == 1 and s["method"] == "PDF text" for s in r["sources"])
    for body in [
        BODY + "\nDeposit paid: 200",
        BODY.replace("Total 63,100", "Total 63,100\nTotal 63,100"),
        BODY.replace("In INR", "In USD"),
        BODY.replace("63,100", "6x,100"),
    ]:
        assert upload(client, pdf(body))["balance"]["remaining"] is None


def test_manual_summary(client):
    data = {
        "kind": "summary",
        "bill_total": "60,00,900.25",
        "receipt_total": "6000000",
        "balance_shown": "900.25",
        "asked": "905.25",
    }
    r = client.post("/api/records/review", data=data).raise_for_status().json()
    assert r["balance"] == {"status": "difference", "remaining": 90025}
    assert r["differences"][0]["amount"] == 500
    assert all(s["method"] == "Manual" for s in r["sources"])
    for bad in [
        {"receipt_total": ""},
        {"receipt_total": "-10"},
        {"bill_total": "1.015"},
    ]:
        assert client.post("/api/records/review", data=data | bad).status_code == 422


def fictional_scan():
    img = Image.new("RGB", (650, 795), "#f6efe5")
    draw = ImageDraw.Draw(img)
    font_path = next(
        (
            p
            for p in (
                "C:/Windows/Fonts/arialbd.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            )
            if Path(p).exists()
        ),
        None,
    )
    font = (
        ImageFont.truetype(font_path, 11)
        if font_path
        else ImageFont.load_default(size=11)
    )
    draw.text((260, 175), "BILL SUMMARY", fill="black", font=font)
    draw.text((545, 198), "In INR", fill="black", font=font)
    for y in [212, 232, 647, 664, 682, 699, 730, 747, 765]:
        draw.line((45, y, 620, y), fill="#514b47")
    for x in [45, 155, 245, 535, 620]:
        draw.line((x, 212, x, 647 if x in [155, 245] else 765), fill="#514b47")

    def row(y, name, cost):
        draw.text((258, y), name, fill="black", font=font)
        draw.text((612, y), cost, fill="black", font=font, anchor="ra")

    row(215, "Service", "Amount")
    row(257, "Total Service Amount", "96,600")
    row(426, "Professional Charges", "")
    row(449, "Amount paid to consultant", "26,900")
    row(622, "Total Professional Charges", "26,900")
    row(649, "Total", "123,500")
    row(684, "Receipt No", "Amount")
    row(700, "Received cheque", "40,000")
    row(715, "Received cheque", "23,100")
    row(732, "Total", "63,100")
    row(749, "Outstanding Amount", "60,400")
    out = io.BytesIO()
    img.rotate(-1, resample=Image.Resampling.BICUBIC, fillcolor="#f6efe5").save(
        out, "JPEG", quality=86
    )
    return out.getvalue()


def test_summary_ocr(client):
    result = upload(client, fictional_scan(), "scan.jpg", "image/jpeg")
    assert result["balance"] == {"status": "matched", "remaining": 6040000}, result[
        "issues"
    ]
    assert result["sources"][1]["method"] == "OCR"


def test_scan_mismatch(client, monkeypatch):
    def mismatch(*_):
        return BODY.replace("60,400", "60,401")

    monkeypatch.setattr("claimdesk.documents.ocr", mismatch)
    result = upload(client, fictional_scan(), "different.jpg", "image/jpeg")
    assert (
        result["held"]
        and not result["figures"]
        and result["balance"]["remaining"] is None
    )
    assert any("do not reconcile" in issue for issue in result["issues"])


def test_retry_preserves_credit_warning(client, monkeypatch):
    monkeypatch.setattr(
        "claimdesk.documents.ocr", lambda *_: "Bill summary\nDeposit paid: 8500"
    )
    monkeypatch.setattr("claimdesk.intake.ocr", lambda *_: BODY)
    r = upload(client, fictional_scan(), "challenging.jpg", "image/jpeg")
    assert r["held"] and not r["figures"]


def tight_grid():
    """Small faded type, close rules, a long line of words and dense columns."""
    img = Image.new("L", (660, 800), 227)
    draw = ImageDraw.Draw(img)
    fontfile = next(
        (
            path
            for path in (
                "C:/Windows/Fonts/arialbd.ttf",
                "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            )
            if Path(path).exists()
        ),
        None,
    )
    font = (
        ImageFont.truetype(fontfile, 10)
        if fontfile
        else ImageFont.load_default(size=10)
    )

    def row(y, title, amount, x=290):
        draw.text((x, y), title, fill=50, font=font, anchor="lt")
        draw.text((623, y), amount, fill=45, font=font, anchor="rt")

    for x in (55, 260, 558, 627):
        draw.line((x, 219, x, 658), fill=80)
    for y in [219, 238, 658, 672, 686, 700, 727, 741, 755]:
        draw.line((55, y, 627, y), fill=80)
    for x in (55, 558, 627):
        draw.line((x, 658, x, 755), fill=80)
    draw.text((308, 192), "BILL SUMMARY", font=font, fill=0)
    for i in range(26):
        row(244 + i * 15, "Professional services", "2,023,015")
    row(644, "Total Service Amount", "52,598,390")
    row(661, "Total", "52,598,390")
    draw.text(
        (90, 674),
        "Amount in words   Five crore twenty five lakh ninety eight thousand three hundred and ninety only",
        fill=40,
        font=font,
    )
    row(689, "Receipt No", "Amount", 130)
    row(703, "01388      Received cheque", "4,259,140", 145)
    row(716, "01402      Received cheque", "40,000,000", 145)
    row(730, "Total", "44,259,140")
    row(744, "Outstanding Amount", "8,339,250", 255)
    out = io.BytesIO()
    img.rotate(-1.1, resample=Image.Resampling.BICUBIC, fillcolor=227).save(
        out, "JPEG", quality=75
    )
    return out.getvalue()


def test_tight_scan(client):
    result = upload(client, tight_grid(), "another.jpg", "image/jpeg")
    assert result["balance"] == {"status": "matched", "remaining": 833925000}, result[
        "issues"
    ]


def test_ocr_grouping_is_local_to_verified_table():
    from claimdesk.bill_summary import summary_rows

    data = "Total 7,101,250\nReceipt No Amount\nTotal 5.100.250\nOutstanding Amount 2.001.000"
    assert not summary_rows(data)
    assert summary_rows(data, scan=True)["receipts"] == (510025000, "Total 5.100.250")
    assert not summary_rows(data.replace("5.100.250", "5100.250"), scan=True)
    assert not summary_rows(data.replace("5.100.250", "5.1.250"), scan=True)
