---
name: verify-claim-setup
description: Check a ClaimDesk local setup or fresh checkout for offline readiness, missing prerequisites and accidental provider dependencies.
---

1. From the root follow README.md in the intended environment. Record Python, Node, npm and Tesseract versions. Check the English language pack. Use `python -m pip check`. Never print environment values or keys.
2. Build with `npm --prefix frontend run build` before starting Uvicorn. Confirm the root returns the home screen with no POST. Check a sample through the UI with no model configuration.
3. Expect a reconciled estimate from the local endpoint. Report missing native executables separately from Python import failures. Distinguish a reused environment from a fresh install.
