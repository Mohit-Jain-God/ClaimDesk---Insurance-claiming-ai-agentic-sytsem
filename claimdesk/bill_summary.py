"""Read a charges table followed by a receipts table on an INR bill."""

import re
from itertools import pairwise

import numpy as np
from PIL import Image, ImageFilter, ImageOps

from .documents import parse_inr


def prepare_table(image: Image.Image) -> Image.Image:
    """Deskew using long horizontal rules, suppress the grid and enlarge small print."""
    gray = ImageOps.exif_transpose(image).convert("L")
    gray.thumbnail((1800, 2200))
    preview = gray.crop((0, gray.height // 2, gray.width, gray.height))
    preview.thumbnail((720, 520))
    dark = preview.point(lambda v: 1 if v < 170 else 0)

    def alignment(tenths):
        pixels = np.asarray(dark.rotate(tenths / 10))
        lines = pixels.mean(axis=1)
        return float((lines**4).sum())

    angle = max(range(-40, 41), key=alignment)
    if alignment(angle) > 0.05:
        gray = gray.rotate(angle / 10, Image.Resampling.BICUBIC, fillcolor=255)
    pixels = np.array(gray)
    mask = pixels < 180
    for table, ink in ((pixels, mask), (pixels.T, mask.T)):
        rules = np.flatnonzero(ink.mean(axis=1) > 0.36)
        for i in rules:
            table[max(i - 1, 0) : i + 2, :] = 255
    cleaned = Image.fromarray(pixels)
    scale = min(4, 2000 / cleaned.width, 2800 / cleaned.height)
    large = cleaned.resize(
        (round(cleaned.width * scale), round(cleaned.height * scale)),
        Image.Resampling.LANCZOS,
    )
    return large.filter(ImageFilter.UnsharpMask(radius=2, percent=130, threshold=6))


def prepare_footer(image):
    """Isolate closely spaced ruled rows, retaining the original left-to-right order."""
    gray = ImageOps.exif_transpose(image).convert("L")
    gray = gray.crop(
        (0, max(0, gray.height - gray.width // 2), gray.width, gray.height)
    )
    # A tightly cropped receipt needs the same padding for rotation as a full page.
    if gray.height < gray.width // 2:
        gray = ImageOps.expand(
            gray, border=(0, gray.width // 2 - gray.height, 0, 0), fill=255
        )
    gray.thumbnail((1400, 700))
    w, h = gray.size
    if w < 200 or h < 65:
        return None
    # A long rule crosses many columns. Estimate the tilt from the strongest projections.
    small = gray.copy()
    small.thumbnail((800, 400))
    dark = small.point(lambda v: 1 if v < 175 else 0)

    def strength(angle):
        return (np.asarray(dark.rotate(angle / 10)).mean(axis=1) ** 4).sum()

    angle = max(range(-40, 41), key=strength)
    scale = min(5, 3000 / w)
    W, H = round(w * scale), round(h * scale)
    slope = np.tan(np.deg2rad(angle / 10))
    straight = gray.transform(
        (W, H),
        Image.Transform.AFFINE,
        (1 / scale, 0, 0, slope / scale, 1 / scale, -slope * w / 2),
        resample=Image.Resampling.BICUBIC,
        fillcolor=255,
    )
    pixels = np.array(straight)
    dark = pixels < 178
    rules = np.flatnonzero(dark.mean(axis=1) > 0.41)
    bands = [
        b
        for b in np.split(rules, np.flatnonzero(np.diff(rules) > scale * 2) + 1)
        if len(b)
    ]
    if len(bands) < 4:
        return None
    rows = []
    for top, bottom in pairwise(bands):
        start, end = top[-1] + 2, bottom[0] - 1
        if not W * 0.009 < end - start < W * 0.09:
            continue
        row = pixels[start:end].copy()
        # Only erase strokes that run through the row. Tall digits can otherwise
        # be mistaken for dividers, especially close to the right-hand rule.
        vertical = (
            (row[5:8] < 170).all(axis=0)
            & (row[-7:-4] < 170).all(axis=0)
            & ((row < 178).mean(axis=0) > 0.97)
        )
        borders = np.convolve(vertical.astype(int), np.ones(7), mode="same") > 0
        row[:, borders] = 255
        row[:4] = 255
        row[-4:] = 255
        rows.append(np.where(row < 145, 0, 255).astype(np.uint8))
    if not rows:
        return None
    blank = np.full((round(scale * 8), W), 255, dtype=np.uint8)
    output = np.concatenate(
        [blank] + [part for row in rows[-12:] for part in (row, blank)]
    )
    return Image.fromarray(output)


ROW = re.compile(
    r"^(?P<label>(?:grand |bill |receipt[s]? )?total|outstanding (?:amount|balance)|balance due)\b[\s|:=]*(?P<amount>.*)$",
    re.IGNORECASE,
)
RECEIPT = re.compile(
    r"\breceipts?\s*(?:no\.?|number|#|amount|details)\b|\breceived (?:cheque|cash|payment)\b",
    re.IGNORECASE,
)
OTHER_CURRENCY = re.compile(r"\b(?:USD|GBP|EUR|AUD|CAD|AED|SGD)\b|[$€£]", re.IGNORECASE)


def summary_rows(text, *, scan=False):
    """Require the section boundary. Never choose totals by size or infer missing digits."""
    lines = [s.strip(" \t|") for s in text.splitlines() if s.strip(" \t|")]
    rows = {}
    in_receipts = False
    for i, line in enumerate(lines):
        if RECEIPT.search(line):
            in_receipts = True
        match = ROW.fullmatch(line)
        if not match:
            continue
        label = match["label"].lower()
        value = match["amount"]
        quote = line
        if label == "total" and re.match(
            r"(?:service|professional|hospital) ", value, re.IGNORECASE
        ):
            continue
        if not value and i + 1 < len(lines):
            value = lines[i + 1]
            quote += "\n" + value
        if label.startswith(("outstanding", "balance")):
            key = "outstanding"
        elif label.startswith("receipt") or in_receipts:
            key = "receipts"
        else:
            key = "net"
        if key in rows:
            return {}
        # Keep the quote intact. Only multiple complete groups disambiguate
        # thousands separators from a decimal point. Never repair a digit.
        if scan and re.fullmatch(r"\d{1,3}(?:\.\d{3}){2,3}", value):
            value = value.replace(".", ",")
        try:
            rows[key] = (parse_inr(value), quote)
        except ValueError:
            return {}
    if list(rows) != ["net", "receipts", "outstanding"]:
        return {}
    return rows


def summary_evidence(record):
    if len(record.pages) != 1:
        return {}, [], []
    text = record.pages[0]
    method = "OCR" if "Page 1: OCR" in record.trace else "PDF text"
    rows = summary_rows(text, scan=method == "OCR")
    if not rows:
        return {}, [], []
    figures = {k: v for k, (v, _) in rows.items()}
    sources = [
        {
            "field": k,
            "quote": quote,
            "document": record.document,
            "page": 1,
            "method": method,
        }
        for k, (_, quote) in rows.items()
    ]
    issues = []
    if OTHER_CURRENCY.search(text):
        issues.append("Check the currency. The summary check supports INR only.")
    return figures, sources, issues
