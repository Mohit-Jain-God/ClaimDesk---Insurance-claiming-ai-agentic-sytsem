# Stage 5 handoff · 26 December 2026

**READY_FOR_LOCAL_DEMO.** M20 local checks completed. Full interactive verification used [127.0.0.2 port 8000](http://127.0.0.2:8000/) with a separate case store and live calls disabled. The standard new installation uses 127.0.0.1 port 8000. The restricted audience view is a separate opt-in mode. Full mode must stay private.

## Preserved baseline

Branch feature/agentic-orchestration at 90933fe had 42 modified or untracked Stage 4 paths. A source snapshot and status record are ignored under local-output/stage4-90933fe.zip and local-output/stage5-baseline.txt. The separate Windows source copy is identified by local-output/stage5-temp.txt. It was prepared from non-ignored tracked and untracked sources, then refreshed with changes. This tests the proposed working tree, since a clone of HEAD would omit Stages 4 and 5. No staging, commits, history changes, pushes or external deployments. The original loopback service was left alone. The referenced docs/rubric-review.md is absent.

## Milestone record

| Work | Verified result and location |
|---|---|
| M1–2 baseline and audit | Baseline 249 tests and 24 Chrome passes. [Feature inventory, defects, scope and internal estimate](FINAL_ENGINEERING_AUDIT.md). |
| M3 financial review | [Worked benefits](STAGE_5_EVALUATION.md#financial-verification), 1,200 generated and seven fixed examples. Original INR 34,000 remains untraceable. Current campus-v1 INR 0 reconciles. |
| M4–6 document, retrieval and graph | 32 synthetic documents, 16 real OCR images, 22/22 totals. 30/30 targets, six abstentions and 41 verified citations. Graph 31/31 routes and outcomes, 166 expected tool starts, 0/22 false releases and 3/3 recoveries. [Methods and denominators](STAGE_5_EVALUATION.md). |
| M7 live boundaries | Five opt-in task choices in tests/live_gemini.py. Help and mocked failure paths verified. No paid or live request. |
| M8–9 security and isolation | [Review](SECURITY_REVIEW.md). Read-only demo tested on 18152. Private routes 403. No credential signatures found in current source scan or three reachable revisions. |
| M10 performance | Repeated search 15.322 to 3.070 ms, dated invoice four benefit calls to two, mean final graph duration 204 ms. Timing varied with load. |
| M11–12 browser and outputs | [Chrome](BROWSER_TESTING.md) 28 passed, two redundant mobile skips. Seven viewport widths. Six PDF types tested, three rendered and inspected. Three WAV languages played. [Output evidence](OUTPUT_GENERATION.md). |
| M13 clean install | New Windows venv with Python 3.12.2, npm ci with Node 22.19, English Tesseract 5.4, new public MiniLM download and edition, SQLite creation, startup, build and tests without .env. 268 Python passes in 58.86 s, 28 Chrome passes and two project skips. Additional touch and one-paise secondary checks passed in the main tree. |
| M14–15 delivery | [Deployment runbook](DEPLOYMENT.md). Dockerfile parser accepted 20 instructions. Parsed workflow jobs, permissions and shell bodies. No Docker executable, Linux execution or remote workflow run. |
| M16–18 portfolio | [README](../README.md), [script](DEMO_SCRIPT.md), 12 genuine PNGs, 33.68 s silent recording verified in Chrome, five generated sample outputs, [50 interview questions](INTERVIEW_GUIDE.md) and [resume evidence](PORTFOLIO_EVIDENCE.md). |
| M19–20 assessment and regression | Internal estimate 72–82/100 before any process deductions. 268 Python passes, Ruff and pip check clean. Four evaluation modules passed. TypeScript and Vite production build passed. Final Chrome pass count 28, two intentional skips. |

## Main changes

- claimdesk/api.py and cases.py restrict the read-only mode, handle malformed multipart fields, redact schema errors and apply browser response protections. review.py checks conflicting amounts and Indian units. intake.py handles tax-invoice aliases and guards payable totals with advances.
- workflow.py defers lookup until required facts are available. policy.py reuses scoped query vectors with fresh source checks. No financial terms changed.
- frontend/src/Home.tsx preserves bill deductions on edits. Financial.tsx, main.tsx, workspace.css and vite.config.ts add the limited view and balance wide metrics. frontend/tests/final.spec.ts and frontend/scripts/capture.mjs exercise the app. samples/interview.py creates the demonstration records.
- tests/test_final_guards.py, test_properties.py, measure_documents.py, measure_retrieval.py, measure_agents.py and live_gemini.py provide new checks. requirements-dev.txt adds Hypothesis 6.179.0 and sortedcontainers 2.4.0 for tests. No new application package. The temporary parser and browser recording tools are local verification aids.
- .env.example, .gitignore, Dockerfile, .dockerignore, scripts/start.ps1, scripts/start.sh, .github/workflows/ci.yml, README, START-HERE and linked docs record configuration and evidence. Existing Stage 4 source changes remain mixed with this work.

## Reproduction and next action

Use the [setup commands](../README.md#run-locally). The separate copy used python -m venv .venv, pip install, npm ci, samples.setup_embeddings and samples.policy_demo. From the root with the environment active, run the following checks.

```powershell
git status --short --branch --untracked-files=all
python -m pytest -q
python -m pytest -q --hypothesis-show-statistics
python -m pytest -qs tests/measure_agents.py tests/measure_stage3.py tests/measure_retrieval.py tests/measure_documents.py
ruff check claimdesk samples tests
python -m pip check
npm --prefix frontend run build
$env:CLAIMDESK_URL='http://127.0.0.2:8000'
npm --prefix frontend test
git diff --check
```

Use [isolated startup](BROWSER_TESTING.md) in a separate terminal before the browser step. Local logs include pytestfinal5.log, evalfinal5.log, phase5-confirm.log, cleantestfinal5.log, cleanplay5.log and recordfinal5.log under local-output. Git on Windows can emit line-ending warnings. Generated data, the public prospectus and secrets must stay out of version control.

**Next local implementation action for the next readiness level** Run `docker build -t claimdesk:review .` on a Docker-equipped machine, then complete all positive and negative checks in [the deployment runbook](DEPLOYMENT.md). Verify the hosted workflow only after approval to publish the branch. External product reconciliation, independent labels, native-speaker review and separate live-call authorization remain outstanding. There is no unresolved release blocker for the limited private synthetic demo. Do not expose writable history.

**Recommended Git order** Review the preserved Stage 4 snapshot against HEAD and isolate that work first. Follow with separate commits for release and privacy corrections, evaluations and latency changes, then delivery files and portfolio evidence. For overlapping files stage reviewed hunks only. Open a review PR after authorization, require the hosted checks and inspect generated artifacts before merge. No history rewrite is needed.
