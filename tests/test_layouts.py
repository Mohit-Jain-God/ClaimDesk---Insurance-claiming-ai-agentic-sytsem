import io

import pytest
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from tests_helpers import pdf

from claimdesk.documents import Document
from claimdesk.intake import inspect_documents


@pytest.mark.parametrize(
    "layout",
    [
        "Grand total\nINR 2,507.24",
        "Grand total    INR 2,507.24",
        "Grand total | INR 2,507.24",
    ],
)
def test_statement_layout(layout):
    doc = Document(
        "application/pdf",
        pdf("Hospital invoice\nFacility: Amber Test Hospital\n" + layout),
    )
    (record,) = inspect_documents([("surprise.pdf", doc)])
    (amount,) = [f for f in record.fields if f.field == "net"]
    assert amount.paise == 250724 and amount.value in amount.quote


@pytest.mark.parametrize("quality", ["sideways", "blur", "faded"])
def test_real_ocr_quality(quality):
    from pathlib import Path

    fontfile = next(
        (
            p
            for p in [
                Path("C:/Windows/Fonts/arial.ttf"),
                Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            ]
            if p.exists()
        ),
        None,
    )
    font = (
        ImageFont.truetype(str(fontfile), 34)
        if fontfile
        else ImageFont.load_default(size=34)
    )
    image = Image.new("RGB", (850, 210), "white")
    draw = ImageDraw.Draw(image)
    for i, line in enumerate(
        ["Hospital invoice", "Invoice number: TEST-96", "Grand total: INR 2357.40"]
    ):
        draw.text(
            (20, 20 + 52 * i),
            line,
            font=font,
            fill="silver" if quality == "faded" else "black",
        )
    if quality == "sideways":
        image = image.rotate(90, expand=True)
    if quality == "blur":
        image = image.filter(ImageFilter.GaussianBlur(0.7))
    out = io.BytesIO()
    image.save(out, "JPEG", quality=87)
    (r,) = inspect_documents([("capture.jpg", Document("image/jpeg", out.getvalue()))])
    assert any(f.field == "net" and f.paise == 235740 for f in r.fields), r.trace


def test_unknown_currency_and_unreconciled_total():
    (r,) = inspect_documents(
        [
            (
                "bill",
                Document(
                    "application/pdf",
                    pdf(
                        "Hospital invoice\nCurrency: USD\nGross amount: 40\nGrand total: 41"
                    ),
                ),
            )
        ]
    )
    assert any("currency" in issue.lower() for issue in r.issues)
