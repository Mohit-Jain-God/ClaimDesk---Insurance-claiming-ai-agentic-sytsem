# Stage 3 evaluation

Run from the repository root in the activated Python environment. Use the Stage 2 local embedding cache for retrieval. All fixtures are synthetic.

```powershell
python -m pytest -q
python -m pytest -q -s tests/measure_stage3.py
ruff check claimdesk samples tests
python -m pip check
npm --prefix frontend run build
npm --prefix frontend test
```

Start a single local Uvicorn process on port 8000 before browser testing. See [setup](../README.md). The browser suite uses installed Chrome at desktop and mobile sizes. The tests exercise the actual server, a real OCR path, the saved household result, a missing schedule, reload, correction and resumption. Audio playback depends on installed local voices and was not evaluated.

## Deterministic local sample

The integration run on 25 December 2026 used ten requests in tests/measure_stage3.py. It measured wall time from case reservation through reading the snapshot. Setup and initial indexing, plus one separate recovery request, are excluded from the ten timings. Runtime varies with disk and concurrent tests.

| Measure | Observed |
| --- | --- |
| Required intent present | 10/10 |
| Expected terminal or waiting status | 10/10 |
| Exact set of executed operation names | 10/10 |
| Successful missing-schedule correction | 1/1 |
| Output released when a hold was expected | 0/4 |
| Output withheld when completion was expected | 0/6 |
| Exact primary, secondary and patient amounts | 3/3 |
| Employee payer first | 5/5 |
| Returned quote present on original page | 1/1 |
| Mean wall time in the integration run and final rerun | 197.1 ms and 398.6 ms |
| Mean operations started, including retries | 5.1 |
| Mean Gemini calls | 0 |

Expected outputs live in tests only. The sample covers household and single-member costs, payer priority, a waiting period, a missing-document checklist, provider timeout, inactive membership, required upload, missing benefit schedule and an edition-scoped question. Outcomes count a correct hold as success. Financial and payer denominators count people, not cases. Citation verification checks the exact string on the PDF page. This small authored sample does not measure population accuracy.

## Additional evidence

The regression suite includes 300 seeded randomized calculations, boundary and invalid-value cases, independent Decimal recomputation, injected one-paise corruption, contradictory medical records, duplicate PDF and PNG invoice with real OCR, stale revisions, restarts, injection text and isolation. See tests/test_coordination.py, test_orchestration.py and test_case_guards.py.

The mocked Gemini planner test validates action routing with an injected response. It is excluded from local metrics. There was no live Stage 3 evaluation, so model accuracy, token consumption and production latency are unknown. Previous Stage 2 Gemini verification covers different prompts.
