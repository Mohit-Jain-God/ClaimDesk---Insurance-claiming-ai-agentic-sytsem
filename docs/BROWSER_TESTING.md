# Chrome verification

Stage 5 ran the complete production bundle on 127.0.0.2 port 8000 and repeated the journeys from a separate Windows installation. Each run passed 28 tests. The mobile project skips the redundant custom width sweep and isolated server restart. Widths covered were 375, 390, 768, 1024, 1366, 1440 and 1920. The new [failure and ledger tests](../frontend/tests/final.spec.ts) check an empty PDF, removal, unsupported advice request, interrupted startup, invalid correction, preservation of deductions and advance, and six exact SVG ribbon heights including a single paise. Keyboard focus identifies the payer and the percentage control retains the tiny flow. Expected transport failures are deliberate. No unexpected console or page errors were observed in the instrumented financial journey, recording or read-only smoke test.

For an isolated capture, use a fresh workspace with **only** the Learning Plan indexed, no previous cases and no live configuration. Serve its build at 127.0.0.1 port 18151. From the project root run `python -m samples.interview`, then `node frontend/scripts/capture.mjs`. For the silent recording install the optional Playwright FFmpeg component with `node frontend/node_modules/playwright/cli.js install ffmpeg` and add `--record` to the capture command. This regenerates files under docs/assets. The script refuses a nonempty case list. The [demo script](DEMO_SCRIPT.md) follows these interactions. The read-only subset was separately checked at 1280 and 375 pixels, including idle state, a real estimate, visible flow and unavailable case routes. No Safari, Firefox, native phone or assistive technology evaluation was performed.

Use the README Python 3.12 environment, installed Chrome, Node, npm ci, English Tesseract, local embeddings and the indexed Learning Plan. Rebuild with npm --prefix frontend run build and serve one worker before npm --prefix frontend test. The tests write fictional cases and screenshots under local-output. The standard URL is http://127.0.0.1:8000. When another server owns that address, set up the following isolated alternative in PowerShell.

```powershell
. .\.venv\Scripts\Activate.ps1
$env:CLAIMDESK_ISOLATED_DEMO='1'
python -m uvicorn claimdesk.api:app --host 127.0.0.2 --port 8000 --no-access-log
```

In another terminal use the following commands.

```powershell
$env:CLAIMDESK_URL='http://127.0.0.2:8000'
npm --prefix frontend test
```

The restart journey also needs free loopback port 18131. It launches a test-only process, sends synthetic local questions, closes and restarts the process on the same SQLite path and reopens the conversation. Its Gemini adapter deliberately rejects an invalid plan. There is no outbound model transport. The production application does not import this fixture.

## Journey coverage

The 25 requested outcomes share setup and assertions in these end-to-end tests. Counts refer to test executions, not the number of outcomes.

| Requested journeys | Evidence |
| --- | --- |
| 1, 2, 7, 18 | journey.spec.ts and coordination.spec.ts verify idle home, sample selection, zero-liability household and schedule correction after reload |
| 3, 6, 8, 9, 12, 13, 16, 25 | workspace.spec.ts generates a new invoice, runs a 20% comparison, asks about secondary, restores, previews and relabels evidence, parses three PDF downloads and plays three WAVs. A conflicting revision blocks the previous PDF and a corrected pair resumes |
| 4, 5, 10, 14, 15, 17, 19 | A question begins a case, a literal ID and treatment resolve missing inputs, a wording question cites clause 1.4, history supports search/rename/reopen, a new exhausted-primary member tests a large fractional value. The legacy manual test and details-only case verify one paise. intelligence.spec.ts also fetches the original policy PDF |
| 11, 23 | Dedicated restart process and injected invalid structured output |
| 20, 21, 22, 24 | Mobile repeats intake and output paths. Unsupported text files, malformed PDFs and exhausted provider retries show errors without payment cards |
| Additional | Company and priority totals, patient filter, percentage display, primary-only reset, conflict and single-policy samples, sidebar return, OCR recovery, seven-width sweep |

The full-page overflow check covers home and financial views at 375, 390, 768, 1024, 1366, 1440 and 1920 pixels wide. Desktop and mobile projects additionally exercise interaction at 1440×960 and 390×844. The width sweep and restart are each intentionally run once. Chrome single-line DOM range checks guard long fractional amounts. Screenshots include home-1440.png, financial-768.png, chat-mobile.png, large-mobile.png, outputs-mobile.png, conflict-desktop.png and ClaimDesk-primary.pdf.png. These are local artifacts. This exercise does not certify WCAG conformance or test other browsers.

See [the handoff](STAGE_4_HANDOFF.md) for actual results and limits.
