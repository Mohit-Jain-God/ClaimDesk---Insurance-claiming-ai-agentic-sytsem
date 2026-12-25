---
name: test-document-intake
description: Exercise synthetic statement intake after parser, upload, OCR or evidence changes in ClaimDesk.
---

1. Read docs/API_CONTRACTS.md and run `python -m pytest -q tests/test_api.py` with English Tesseract. Distinguish actual OCR from the timeout double.
2. Use a newly generated labelled PDF, image and image-only PDF. Change one amount and rename each. Verify source page, method, exact paise and that a filename change alone has no effect.
3. Mix a good page with an unreadable page, repeat a field, try malformed money, send an instruction in free text and omit one amount. Failures must leave the ledger absent. Only missing amounts should be supplied manually. Report any OCR disagreements with the synthetic originals.
