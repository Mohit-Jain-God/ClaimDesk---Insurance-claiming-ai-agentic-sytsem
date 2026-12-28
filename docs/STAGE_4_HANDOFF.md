# Stage 4 local handoff

## M1 · Baseline and financial audit

Clean feature/agentic-orchestration at 90933fe, including tracked Stage 2 and Stage 3. Git status included untracked files. Local FastAPI served Vite dist and /api/cases on port 8000. Baseline Python 3.12.2 in .venv passed 237 tests. No commits or publication.

All reachable Git history was checked for the earlier 446,000 / 34,000 reference. The initial assessment supplies only the lesser-of rule and a reconciliation target. Before Stage 3 there are no Cedar or Harbour schedules. Although 480,000 less 446,000 equals 34,000, the individual splits, prior policy parameters and any change in priority, exclusions or cost sharing cannot be identified from those totals. An original versioned schedule and patient ledgers are still needed. No terms changed to fit either result.

Independent recomputation in INR under synthetic campus-v1 M1/T1/B1/B2, active on 1 June 2026, no adjustments or exclusions. Each employee plan pays first. Deductible then copay precede coinsurance. OOP relief precedes hard limits.

| Patient / priority | Eligible | Deductible + copay | Coinsurance | Relief | Normal after limits | Applied |
|---|---:|---:|---:|---:|---:|---:|
| Priya / Cedar | 30000 | 4000 + 1000 | 2500 | 0 | 18000 visit cap | 18000 |
| Priya / Harbour | 30000 | 9000 + 500 | 4100 | 0 | 16400 | 12000 |
| Aarav / Harbour | 450000 | 9000 + 500 | 88100 | 0 | 352400 | 352400 |
| Aarav / Cedar | 450000 | 4000 + 1000 | 44500 | 500 | 280000 cover | 97600 |

Cedar has 49000 of OOP allowance. Its second standalone amount before the cover cap is 401000. Harbour has 380000 cover and no OOP cap. The independent secondary normals exceed each unpaid balance. Primary 370400 plus secondary 109600 accounts for all 480000. Cedar contributes 115600 across roles and Harbour 364400. Zero is conditional on this simulation. No real coverage decision follows.

## M2–M17 · Implementation record

Baseline build and 12 Chrome journeys passed. The UX audit found separate forms, a segmented bar and browser speech. The shell retains quick assessment and edition review and uses the case graph for new conversations. Backend changes span cases, planning, workflow, provider, review, api, conversation and workspace. The first run of tests/test_workspace.py had two verified policy passes and four expected failures for missing capabilities.

M14–15 added ReportLab and the offline eSpeak NG shared library in requirements.txt for outputs.py and speech.py. All six PDF kinds and three non-silent WAVs passed backend checks. The stored scenario follow-up revealed international grouping. Updated explanation rendering to Indian grouping. The English voice needed a phonetic correction for paise. Singular currency units and Marathi hundreds have regression tests.

M3–13 integrated through frontend/src/main.tsx, Home, Coordination, caseApi, Evidence, Financial, Outputs and workspace.css. Chrome played all three WAVs, saved both drafts and the report, corrected a laterality conflict and recovered a conversation after a server restart. First runs exposed the supplied-benefits handoff, repeated text selectors, long currency wrapping, blank-question handling and navigation inconsistencies. Regression tests now cover these. The initial clinical fixtures broke the quick calculator directory contract. Kept approved tests intact and separated the new PDFs under frontend/public/samples/clinical with their builder in samples/build.py.

M16–17 evidence is under local-output. Inspected the desktop home and ledger, mobile chat, large-value, audio and results screens, tablet flows and rendered primary, secondary and report pages. Checked horizontal overflow at seven widths. A separate 390px keyboard run saw a 3px focus ring, zero-duration reduced-motion transitions, drawer opening and Escape closing, a keyboard-accessible ribbon, twelve alternative table rows and zero overflow. No browser script error was observed in that check.

## M18 · Local verification and boundaries

The original server on 127.0.0.1:8000 had a Stage 3 backend. Automatic review blocked a command to restart it. It was left running. Stage 4 was served on [127.0.0.2:8000](http://127.0.0.2:8000/) using CLAIMDESK_ISOLATED_DEMO=1, a separate local case store and the optional --env-file .env server flag. Use the [browser guide](BROWSER_TESTING.md) for reproduction, including CLAIMDESK_URL. Use this second address while the older backend remains loaded. Setup reused the existing environment, local model cache and policy index.

| Check from the root | Observed result |
| --- | --- |
| python -m pytest -q | 249 passed |
| python -m pytest -q tests/test_workspace.py tests/test_coordination.py tests/test_orchestration.py tests/test_case_guards.py | 101 passed before additional speech and pagination tests, also included in full run |
| python -m pytest -qs tests/measure_stage3.py | 10/10 intents, tool sets and outcomes, 3/3 financial, 5/5 priority, 1/1 recovery, no false release in 4 holds or incorrect hold in 6 releases. Mean 272.5 ms, zero model calls |
| python -m pytest -qs tests/measure_stage2.py | Recall@3 15/15, verified quotes 19/19, mean 11.0 ms |
| ruff check claimdesk samples tests, ruff format --check claimdesk samples tests, python -m pip check | Passed, 48 Python files formatted |
| npm --prefix frontend run build | TypeScript and Vite passed. Existing Lucide client-directive warnings |
| npm --prefix frontend test | 24 passed. Two redundant mobile executions intentionally skipped for the width sweep and restart |
| git diff --check and skill metadata | Whitespace passed with line-ending warnings. Eleven project skill headers validated |

A six-member report initially left two member names on the preceding page. A failing page-level test reproduced this. Kept member blocks together, inspected all three new renders and reran the full Python suite plus both Chrome output journeys successfully. The resulting report is under local-output/six-member-report.pdf. WAV durations for the invoice sample were 36.34 seconds in English, 26.76 in Hindi and 27.78 in Marathi at 22050 Hz.

The browser tests use frontend/playwright.config.ts and frontend/tests/workspace.spec.ts with tests/browser_server.py for the isolated restart and rejected planner. Model calls in that test are injected failures. The optional Gemini focus schema and prompts/follow-up.md are wired, but the requested six live probes were not authorized for potential charges. There is no Stage 4 live model latency, usage or quality measurement. No personal records or policy material were sent externally.

The 67,123.45 INR fictional invoice produced 55,911.10 primary and 11,212.35 secondary. Inspected the rendered PDFs and listened to short excerpts of the three PCM WAVs. Native-speaker validation, formal accessibility review, non-Chrome browser checks and a fresh checkout were not performed. The local router has limited English patterns. Scanned text can be wrong. An assessment-only upload can be parsed again when the user switches to the stateless calculator. The store has no production access controls. This is suitable for a local walkthrough only.

Guides include PRODUCT_EXPERIENCE, DESIGN_SYSTEM, CONVERSATIONAL_AI, MEMORY_ARCHITECTURE, OUTPUT_GENERATION, BROWSER_TESTING, API_CONTRACTS, TASKS and PROGRESS plus README. Updated ai-evaluation and verify-dashboard. Added output-verification. No staging, commit, push or deployment.

Next action when authorized is a small synthetic Gemini evaluation covering intent, extraction, policy evidence, planning, contextual routing and malformed input. Capture model, duration and usage separately. Obtain the original schedules before attempting historical reconciliation. Review the speech library license, storage lifecycle and access controls before any distribution.

Suggested commit order after review

1. feat: persist case conversations and guard revisions
2. feat: add independently checked hypothetical comparisons
3. feat: generate gated draft PDFs and offline speech
4. feat: integrate the patient workspace and evidence dashboard
5. test: exercise responsive case recovery and output journeys
6. docs: record Stage 4 audit and local operation
