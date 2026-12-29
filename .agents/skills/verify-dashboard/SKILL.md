---
name: verify-dashboard
description: Verify customer entry and financial results on desktop and mobile after ClaimDesk UI or API changes.
---

1. Build the frontend and serve the current version as documented in README.md. Run `npm --prefix frontend test`. Open the images under local-output/. Inspect layout, wrapping, readable labels and keyboard focus.
2. Verify no analysis occurs on entry or sample selection. Check submit, in-flight controls, sample source, uploaded source, error recovery, OCR warning, missing data and start over.
3. Compare the three displayed shares and source amounts against the server ledger including one paise. Expect no stale results or sample substitution, no horizontal overflow and no provider traffic. Report actual browser, viewport sizes and any skipped interactions.

4. Run workspace.spec.ts against an isolated loopback store. Inspect all seven width captures, test the large amount with a DOM Range for split digits and check both issuer and priority legends. Exercise navigation back into the same conversation. Verify reduced motion and keyboard activation.

## Reliability check

Run reliability.spec.ts on a disposable records launcher with CLAIMDESK_RECORDS_TEST=1. Check the first action with keyboard navigation, pending versus declined wording, stale results after editing and mobile overflow. Download the PDF and advance audio playback. Repeat the group exchange on a separate disposable workspace.
