# Reliability evaluation

Run from the repository root in the Python 3.12 environment after installing English Tesseract, local embeddings and the pinned public policies. No real patient records, insurer API or live Gemini calls were used.

~~~powershell
python -m pytest -q
python -m pytest -q tests/test_claimdesk_review.py
python -m pytest -qs tests/measure_documents.py tests/measure_reliability.py
Get-ChildItem tests/measure_*.py | ForEach-Object { python -m pytest -qs $_.FullName }
ruff check claimdesk samples tests
npm --prefix frontend run build
~~~

The first suite discovers test files. Measurement scripts are separate. The last measurement loop includes the two preceding scripts. Use the [records browser commands](../README.md#verify-the-examples) and the [separate legacy setup](BROWSER_TESTING.md) for browser coverage.

## Frozen local benchmark

[Scenarios](../tests/fixtures/reliability.txt) and [runner](../tests/measure_reliability.py) define 250 synthetic inputs. Each category assigns every fifth example to the 50-case holdout. The remaining 200 cases are development examples. This is an internal regression split. Some examples share templates, labels and amounts. It is neither a blind trial nor a population sample. Application code does not read the expectations. Individual checks and elapsed times are written to local-output/reliability-results.json. Pytest success enforces the critical holds and execution checks. The table also reports misses outside those gates.

| Measurement | Development | Holdout | Combined |
|---|---:|---:|---:|
| Complete INR value in paise | 32/32 | 8/8 | 40/40 |
| Amount role | 32/32 | 8/8 | 40/40 |
| Journey classification | 32/32 | 8/8 | 40/40 |
| Cashless status | 32/32 | 8/8 | 40/40 |
| Incorrect initial or final approval | 0/32 | 0/8 | 0/40 |
| All required pages per question in first five | 39/40 | 10/10 | 49/50 |
| Page Recall@5 | 41/42 | 11/11 | 52/53 (98.1%) |
| Exact quote, page and edition | 73/73 | 15/15 | 88/88 |
| Multiple services identified | 16/16 | 3/4 | 19/20 |
| Financial release blocked when required | 32/32 | 8/8 | 40/40 |
| Unsupported explanations rejected | 16/16 | 4/4 | 20/20 |
| Scan type and exact amount, each | 24/24 | 6/6 | 30/30 |
| Primary payment and order, each | 16/16 | 4/4 | 20/20 |
| Liability and balance/refund, each | 8/8 | 2/2 | 10/10 |

Two cases missed checks. Development policy-8 asked whether room rent was included. Page 10 was absent from the first five. Holdout multiple-20 used “chemotherapy with radiation”. The recognizer did not enumerate both services. It still withheld the estimate. No labelled answer, split or threshold was relaxed. The state sample meets the 95% target for the checked journey and cashless labels. General free-form intent accuracy on an independently labelled population remains unknown.

The last local run took a mean of 561 ms per development case (p95 2,295 ms) and 395 ms per holdout case (p95 1,899 ms). Cases mix very cheap parsing and expensive OCR. Startup and browser rendering are excluded. These timings are unsuitable for predicting production throughput.

## What changed after the first measurement

The first run read exactly 16/30 amounts. Stacked lines and tilted paper were recurring issues. Linking a label over one blank line and straightening a visible paper edge improved the same cases to 30/30. An older photo then exposed a changed final digit. Removing the surrounding dark border restored 22/22 exact totals and 32/32 document classifications in the separate document evaluation. The new 30 scan cases use the same printed amount across 15 label patterns and two layouts. These results do not validate arbitrary hospital scans.

The six existing evaluation scripts passed. The graph exercise matched 31/31 outcomes, routes and tool sets, with 0/22 false releases, 0/9 incorrect holds and 3/3 successful recoveries. The smaller local agent exercise matched 10/10 intent labels with zero provider calls. The historical synthetic retrieval set found 30/30 top-three targets with 30/41 relevant results and 41/41 exact citations. See [public policy evaluation](POLICY_RETRIEVAL_EVALUATION.md) for the separate group-policy test.

## Independent regression and outputs

The original independent Python file matched its Downloads copy byte for byte. Initially 13 independent checks failed in a run with 340 passes. All 19 independent cases subsequently passed. The checks cover INR scaling, multiple services, request routing, policy evidence and misleading explanations.

Chrome generated a draft PDF and downloaded and played an English WAV of approximately 37.9 seconds. Playback time advanced. The PDF was rendered and visually inspected. No clinical-language or speech-intelligibility study was conducted. The local generated files stay outside version control. [Current screenshots and short recording](../README.md#try-a-hospital-problem-in-under-a-minute) use fictional inputs.

## Acceptance checks on Windows

- The full Python run passed 375 tests. A subsequent targeted run of the reliability, independent and coordination files passed 75 tests including the newly added written-order comparison. These counts overlap. Ruff passed. The TypeScript and Vite production build passed. The independent file was left unchanged.
- The final records build passed 14/14 desktop journeys in one run, including both conditional payer orders and stale-result clearing. The original 13 checks also passed across earlier runs. The first pass exposed an incorrect rejection heading and an OCR timeout. The next pass showed a connection refused before server startup. Those cases passed after the fix, a longer wait and a ready server respectively.
- The separate officer flow passed on a fresh, disposable database. It created an administrator, HR and an employee, checked that HR could not see private review details, verified the reply and checked employee statement figures. Earlier runs timed out waiting for HR activation and the last statement. The passing run took 26.1 seconds.
- The archived case workspace passed 30 tests on its initial desktop and mobile run. Its two failures, audio playback and scan clarification, both passed on isolated reruns. The 30 skipped entries were suite routing and platform exclusions, including records-only and group-only files. They are excluded from the 32 passing journeys. For the slow scan and group reruns a temporary Playwright configuration set the expectation timeout to 25 seconds. Checked amounts and assertions stayed unchanged.
- The graph evaluation matched 11/11 clarification checks. The 0/9 incorrect holds metric is a proxy for unnecessary blocking. We did not separately measure whether every suggested question was necessary. The public benchmark found at least one labelled page for 49/50 questions. This measures page relevance. It does not establish completeness. The 20/20 contradiction checks used constructed unsafe proposals. No live-model faithfulness rate, human relevance score or deployment benchmark is available.
- The restricted launcher was checked separately on loopback. Home and the fixed demonstration returned HTTP 200. Policy listing returned 403. The authenticated records session route and writable settlement endpoint were unavailable with 404.
- The new mobile navigation collapses behind Menu. The old test waited for a hidden link. The revised journey opens the menu, checks its expanded navigation and preserves all amount, edit, evidence and width assertions. It passed on the 390 × 844 Chrome mobile project. The separate width sweep covers 360, 390, 768, 1366 and 1920 px. These checks do not require a physical phone.

To reproduce the slower-device allowance, copy the following configuration to local-output/wait-for-device.config.ts and add **--config=../local-output/wait-for-device.config.ts** after the npm test argument separator. Use the records and archived launchers independently.

~~~ts
import config from '../frontend/playwright.config'
export default { ...config, testDir: '../frontend/tests', expect: { timeout: 25000 } }
~~~
