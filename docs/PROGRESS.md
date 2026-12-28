# Phase 1 handoff

## Implemented

The starter contained engineering guidance, one extraction prompt draft, one review skill and six financial examples. Baseline pytest found zero runnable tests. Inspection found no application, Sen household dataset, Git metadata, agent graph, PDF output generator or audio renderer.

Phase 1A and 1B deliver an offline customer entry workflow. The user chooses a synthetic document, one of three sample PDFs, or manual entry. The backend reads the evidence, requests missing amounts and calculates the assessment split. Results show the source, question, chart, calculation and page evidence. Starting again clears the analysis. All six original financial examples remain in their original fixture.

## Verification record

| Check | Observed result |
| --- | --- |
| Python 3.12.2 environment, Node 22.19.0, npm 10.9.3, English Tesseract | Local service ran with no model setup |
| `python -m pytest -q` | 53 passed. Includes real native-PDF extraction and actual Tesseract calls for PNG, JPEG and scanned PDF |
| `ruff check claimdesk samples tests`, `python -m pip check` | Passed |
| `npm --prefix frontend run build` | TypeScript and Vite production build passed |
| `npm --prefix frontend test` | Eight Chrome journeys passed across desktop 1440×960 and mobile 390×844. Screenshots inspected under local-output |
| Python isolated standard-library run | Bill 10,734 paise, primary 7,500 and secondary normal 2,001 returned patient 1,233. At secondary normal 3,234 it returned zero |
| New browser-generated scan | OCR read ₹5,382. Adding ₹3,859 and ₹1,100 after clarification produced ₹423. The UI showed the OCR source and both manual sources |
| Runtime review | No test-fixture references in application code. Source scan found no matches for the checked common credential patterns. Six project skills passed front-matter validation |

Initial red tests reproduced missing modules. The first OCR scan fixture exceeded the size limit and was compressed. The production build revealed a font import mismatch. Browser assertions were narrowed to the bill heading and the upload warning was moved into the mobile viewport. Three regression cases led to fixes for unsupported coverage questions and patient-share routing.

## Boundaries and outstanding work

This phase accepts English labelled inputs for one bill. An OCR digit error can still reconcile. Page evidence and the scan warning let the user check the original. A hybrid PDF page with native text and a scanned region can require manual review. The text router supports common cost questions. Persisted analyses, insurer eligibility, deductibles, policy citations, seven graph roles, model-assisted intake, generated letters, Sankey and audio are future milestones. Live model, insurer and external submission tests were outside this phase.

The local setup reused the provided Python environment. A fresh Git checkout and CI were not tested. Starlette's TestClient emits an HTTPX deprecation warning. Vite reports ignored Lucide client directives. These checks completed successfully.

## Files

- Application and build configuration in claimdesk/, requirements.txt, .env.example, frontend/src/, frontend/index.html, frontend/tsconfig.json, frontend/vite.config.ts and frontend/package*.json.
- Brand artwork and three synthetic input PDFs in frontend/public/. Reproducible sample builder in samples/build.py.
- Backend tests in tests/test_finance.py and tests/test_api.py. Browser tests in frontend/tests/journey.spec.ts and frontend/playwright.config.ts.
- Updated .gitignore, AGENTS.md, START-HERE.md and review-claim-change. Added the five other requested project skills under .agents/skills/.
- README.md and docs/PRD.md, architecture.md, API_CONTRACTS.md, DECISIONS.md, TEST_PLAN.md, TASKS.md and PROGRESS.md. The existing assessment.md remains the business rule specification. Data lifecycle and the decision against persistence are recorded in architecture.md.

Next implement P01 in [the backlog](TASKS.md). Establish two versioned synthetic policy profiles, test their normal benefits independently, verify payer order and hold the estimate on provider timeouts before integrating the results with this ledger.

## Stage 2 on feature/ai-intelligence

Phase 1 is now committed in the local repository. Stage 2 began from a clean tree at 45f7280. The baseline reproduced 53 Python tests and eight Chrome journeys. The provider and prompt contracts, local intent and INR normalization, multimodal preview, review-only coding and policy retrieval have been implemented and exercised. The local application includes a document and policy workspace. The financial assessment remains a separate deterministic workflow.

The initial Stage 2 backend run passed 144 tests. The synthetic retrieval evaluation found the expected clause in the top three for 15/15 questions. All 19 returned quotes matched the cited pages. After adding runtime source-page verification, a warm run averaged 64.2 ms per query. Independent ground-truth review is pending. The inspected PRUHealth prospectus requires product identifier reconciliation before indexing.

Detailed commands, milestone state, limitations and suggested Git boundaries are in [STAGE_2_HANDOFF.md](STAGE_2_HANDOFF.md).

The production build passed. Chrome passed 10/10 journeys across desktop and mobile, including all eight original journeys. Ruff, pip dependency checks, eight skill checks and Git whitespace checks passed. The Stage 2 work remains uncommitted on feature/ai-intelligence.

### Live Gemini verification

Authorized synthetic tests passed for Gemini 3.1 Flash-Lite intent classification, PDF evidence extraction and native policy function selection. A second two-person question passed through the running FastAPI endpoint. The server reports live configuration available and local mode by default. Consent is required for each external request. The revised backend suite passed 146 tests. See the handoff for initial failures, fixes, token counts and scope.

## Stage 3 · 25 December 2026

Working locally on feature/agentic-orchestration with the uncommitted Stage 2 files preserved. The compiled seven-role graph supports conditional routing, separate mock insurers, independent campus reconciliation and durable interruptions. Recovery and evidence checks include a real PDF and PNG duplicate and a server-store restart. The Python suite passed 237 tests. The local ten-case evaluation matched every expected route, tool set and outcome. See [results](EVALUATION.md) and the [handoff](STAGE_3_HANDOFF.md). No Stage 3 live model calls or Git publication.

Chrome passed 12 journeys across desktop and mobile, including all ten earlier journeys. A separate HTTP case resumed after restarting Uvicorn, reconciled exactly and rejected a replay. The production build, Ruff, dependency checks and Git whitespace checks passed.
