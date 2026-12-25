---
name: verify-dashboard
description: Verify customer entry and financial results on desktop and mobile after ClaimDesk UI or API changes.
---

1. Build the frontend and serve the current version as documented in README.md. Run `npm --prefix frontend test`. Open the images under local-output/. Inspect layout, wrapping, readable labels and keyboard focus.
2. Verify no analysis occurs on entry or sample selection. Check submit, in-flight controls, sample source, uploaded source, error recovery, OCR warning, missing data and start over.
3. Compare the three displayed shares and source amounts against the server ledger including one paise. Expect no stale results or sample substitution, no horizontal overflow and no provider traffic. Report actual browser, viewport sizes and any skipped interactions.
