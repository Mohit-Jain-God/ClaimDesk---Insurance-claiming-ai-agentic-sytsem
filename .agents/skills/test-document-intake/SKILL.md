---
name: test-document-intake
description: Exercise synthetic statement intake after parser, upload, OCR or evidence changes in ClaimDesk.
---

1. Read docs/API_CONTRACTS.md and run `python -m pytest -q tests/test_api.py` with English Tesseract. Distinguish actual OCR from the timeout double.
2. Use a newly generated labelled PDF, image and image-only PDF. Change one amount and rename each. Verify source page, method, exact paise and that a filename change alone has no effect.
3. Mix a good page with an unreadable page, repeat a field, try malformed money, send an instruction in free text and omit one amount. Failures must leave the ledger absent. Only missing amounts should be supplied manually. Report any OCR disagreements with the synthetic originals.

For Stage 2 run tests/test_intake.py, tests/test_layouts.py and tests/test_coding.py. Check a stacked label, a sideways scan, a mismatched currency, a duplicate invoice and a left/right mismatch. Trace each retained fact to the document and page. Report exact normalized amounts separately from OCR text quality and coding suggestions.

## Reliability check

Run tests/measure_documents.py and tests/measure_reliability.py. Compare photo totals with originals including decimal points. Confirm a unique corrected amount keeps the original line and page. Try a conflicting pair and check that edits cannot bypass the hold.
