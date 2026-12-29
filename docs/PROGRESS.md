# ClaimDesk progress

## GitHub presentation · 29 December 2026

The repository is now [ClaimDesk-AI](https://github.com/Mohit-Jain-God/ClaimDesk-AI). The [feature tour](DEMO_SCRIPT.md) includes six synthetic exercises, updated employee and officer screenshots, a captioned browser recording, an example draft and spoken output. The [evaluation](FINAL_EVALUATION.md) distinguishes local checks from unverified integrations.

## Product reliability · December 2026

Implemented shared INR parsing and reported claim state, OCR corrections, evidence checks, hospital and reimbursement help, settlement reconciliation, conditional order comparisons and six editable scenarios. Added the 250-case evaluation and retained the independent regression file unchanged. [Progress and decisions](PRODUCT_RELIABILITY_PROGRESS.md) · [Measured outcomes](FINAL_EVALUATION.md) · [Handoff and open limits](FINAL_HANDOFF.md)

## GitHub walkthrough · 28 December 2026

The [README](../README.md) follows an employee question through officer review and shows separate reimbursement, settlement and two-plan examples. Six desktop captures in `docs/assets/walkthrough/` use the local app with synthetic inputs. The historical case demo moved to [its own guide](ARCHIVED_DEMO.md). The [discharge invoice](../samples/interview/discharge.pdf) is included so the start guide works on a fresh clone. Added binary file attributes to preserve PDFs and media.

Checked the local reimbursement query and the seven-role sample in Chrome, reviewed the screenshot contents and ran `ruff check claimdesk samples tests`. The workplace screenshots come from the isolated desktop journey recorded below. No new dependencies or API changes. Full test suites, mobile, live provider calls, Docker and deployment were outside this documentation pass.

## Desktop usability · 28 December 2026

Updated `frontend/src/Support.tsx`, `Records.tsx`, `Guided.tsx`, `Group.tsx` and their matching stylesheets. Home separates a public policy question from workplace sign-in. The library shows the answer, next step and source pages together. Editing restores the original question, while a new question starts blank. Changes clear prior results and Gemini permission. The treatment form points to missing input before starting an investigation. Workplace access explains each role and employees can start with an editable question while keeping review optional. Updated `START-HERE.md` and `docs/TASKS.md`. No dependency, API, financial rule or launch changes.

Extended the guided, records and group Playwright tests. Ran `npm --prefix frontend run build` and targeted `npm --prefix frontend test -- --project=desktop` checks for guided, records, support and group. All four passed. The group test timed out during invitation activation alongside other tests and passed alone on a fresh offline workspace at port 18147. Reran records after separating edit and new questions. Inspected Chrome at 1366 × 768 and 1440 × 960. A local PRUHealth Group search for “Which papers should I keep after paying for a hospital stay?” returned reimbursement guidance. Verified permission reset, edit focus and password clearing when switching to invitation mode. Used synthetic inputs only. Skipped broader suites, mobile, Git and Docker per the requested scope. No live Gemini request, insurer transaction or deployment.

## Reimbursement citation recovery · 27 December 2026

Reproduced a rejected response when a checklist had multiple quotes from the same passage, and a 503 that hid the local checklist. Updated `claimdesk/contracts.py`, `policy_qa.py`, `intelligence_api.py`, `prompts/explain-policy.md` and `frontend/src/Records.tsx`. The model supplies quotes and explanations. The server assigns sources by unique normalized quotation. Repeated sources are allowed. A failed review returns only the current local result and a notice. Updated `tests/test_policy_library.py`, API contracts, records guide and tasks. No new dependencies or launch changes.

Passed 26 checks via `python -m pytest -q tests/test_policy_library.py tests/test_provider.py tests/test_stage2_recovery.py tests/test_intelligence_api.py --tb=short`, plus `ruff check claimdesk samples tests` and `npm --prefix frontend run build`. A desktop Chrome check on port 8001 retrieved the PRUHealth Group reimbursement checklist on page 43 locally. Intercepted the external review action to simulate a 503 and two points on one page. Verified fallback, citations and clearing on edit. No live Gemini trial. Broader suites, mobile, Git and Docker stayed on hold.

## Policy library explanations · 27 December 2026

Reproduced two issues in the old library. The conclusion repeated the first raw passage and a direct hospital payment question returned a food charge. The old optional Gemini tool selected indices. The UI displayed the passages without a plain-language answer.

- Updated `claimdesk/policy.py`, `policy_qa.py`, `intelligence_api.py`, `contracts.py`, `provider.py` and `prompts/explain-policy.md`. The library searches one verified edition, checks topic anchors and nearby headings, and separates local guidance from optional model explanations. Each model point must cite a distinct normalized substring of a returned passage. This verifies text and location. It cannot validate the full meaning. No new financial rules, ledger writes, dependencies or setup commands.
- Updated `frontend/src/Records.tsx`, `records.css`, the group-independent records guide, API contracts and tasks. The revised question panel shows the conclusion, practical checks, page links and processing mode. No bill or code is required. Existing plan, follow-up, intent and vision tasks are unchanged. The earlier index selector is retained for the standalone harness. The document-extraction prompt remains an inactive draft.
- `tests/test_policy_library.py` exercises new synthetic editions, isolation, paraphrases, same-numbered clauses, split procedure lists, missing evidence, consent and rejected model output. Ran `python -m pytest -qs tests/test_policy_library.py tests/test_policy.py tests/measure_stage2.py tests/test_stage2_recovery.py tests/test_intelligence_api.py tests/test_provider.py --tb=short` with 44 passes. The existing synthetic retrieval benchmark scored Recall@3 15/15 and exact page matches 19/19. These figures measure base retrieval only. No edition leakage was observed. Gemini responses and provider transport failures were simulated. No live requests or insurer decisions.
- Passed `ruff check claimdesk samples tests`, `npm --prefix frontend run build` and `npm --prefix frontend test -- --project=desktop records.spec.ts` with the records launcher. Checked the three indexed public editions locally. Skipped broad suites, mobile, Git and Docker per request.

## Employee and officer reviews · 27 December 2026

Updated `claimdesk/investigation.py` to put the relevant unresolved check first and draft a short reply with intact page references. A request already pending at discharge prioritizes the final bill. Conflicting waiting periods stay unresolved and the highlighted finding avoids quoting one duration. This uses the existing care routes and assigned PDF. There are no new policy rules, models, financial calculations, dependencies or startup commands.

In `frontend/src/Group.tsx` and `frontend/src/group.css`, employees see a leading finding, expandable policy evidence and a reply on the same result after **Refresh**. Sharing resets after each successful check. Officers work from open requests, review one suggested reply and confirm before posting. Closing the dialog preserves manual edits in memory for that request until the queue unmounts. A refresh of the browser discards unsent drafts. Updated `docs/GROUP_INSURANCE.md`, `docs/API_CONTRACTS.md` and `docs/TASKS.md`.

Targeted verification uses `tests/test_investigation.py`, `tests/test_group.py` and `frontend/tests/group.spec.ts`. Synthetic cases cover unnamed illnesses, clinic visits, conflicting clauses, payment status and an employee’s request about a hip replacement. The desktop flow checks privacy, edit and resume, confirmation, posting, and reading the reply without leaving the result.

- Passed `python -m pytest -q tests/test_investigation.py tests/test_group.py --tb=short` (5 tests), `ruff check claimdesk samples tests`, `npm --prefix frontend run build` and `npm --prefix frontend test -- --project=desktop group.spec.ts` (one walkthrough on isolated loopback port 18147). The initial desktop assertion matched text inside the closed dialog too. Scoped the assertion to the visible question and reran. Inspected the employee and officer captures. Full suites, mobile tests, Git and Docker were held per request. No live insurer or provider calls.

## Group workflow and language review · 27 December 2026

Compared the existing employee screens against [hospital, insurer and patient handoffs](GROUP_INSURANCE.md#what-happens-outside-claimdesk). Public insurer and administrator guides informed the process descriptions. Reddit accounts exposed questions about unexplained balances and final approval. No forum posts were indexed or used as insurance rules. This was a desk review with a synthetic desktop walkthrough. It did not measure patient outcomes.

Updated `frontend/src/Group.tsx`, `ClaimSteps.tsx`, `Guided.tsx` and `group.css`. The employee enters the question first and expands optional paperwork when needed. The existing result now illustrates the handoffs for the suggested route and separates a reported cost, plan limit and unknown personal share. For entered settlement figures the payment chart comes first and explains why the share can differ from the outstanding hospital balance. Changed guidance and reviewer wording in `claimdesk/care_route.py`, `review_guidance.py` and `investigation.py`. An existing cashless request needs follow-up on the final bill. A non-network hospital alone does not prove a refusal. No new insurer rules, financial changes, API fields, dependencies or startup requirements.

- Reproduced the repeat approval instruction before the fix in `tests/test_investigation.py`. `python -m pytest -q tests/test_investigation.py tests/test_group.py --tb=short` passed 5 tests. `ruff check claimdesk samples tests` and `npm --prefix frontend run build` passed.
- Updated `frontend/tests/group.spec.ts`. The isolated loopback desktop run of `npm --prefix frontend test -- --project=desktop group.spec.ts` passed after the server was ready. Inspected the 1440 × 960 employee form, cashless, reimbursement, discharge and settlement captures plus the reviewer dialog. Confirmed ₹2,00,000 gross, ₹1,69,999.99 insurer payment and ₹30,000.01 personal share. Last copy polish clarified deposits and removed the multi-plan note from group statements. Mobile, full suites, Git and Docker were skipped per request. No live insurance calls.

## Employee next steps · 27 December 2026

Reproduced a general question returning 422 without a named treatment and an investigation missing payment context. Added `claimdesk/care_route.py` and updated `group.py`, `review_guidance.py` and `investigation.py`. Employees get the policy investigation privately by default with a next step, original page evidence and a question to copy. Explicit context routes admitted, paid, outpatient and declined cashless cases. For ambiguous paraphrases, local MiniLM can suggest a topic with a minimum similarity of 0.68 and a lead of 0.12 over the next topic. These are routing heuristics. Eligibility and payment decisions never use those scores. No new dependencies, commands or schema changes.

Updated `frontend/src/Group.tsx`, `Guided.tsx`, `group.css`, group guide, API contracts and tasks. Kept the confirmed settlement path separate. Group guidance suppresses unrelated pre-authorisation drafts for reimbursement, alternative and outpatient routes. The local PRUHealth Group example uses the cashless definition and claims process on pages 2 and 43. Further data needs are listed in the group guide.

- Extended `tests/test_investigation.py`, `tests/test_group.py` and `frontend/tests/group.spec.ts`. Reproduced the model missing a paraphrase before adding topic ranking. Verified admission with a deposit, outpatient care, non-admission, ambiguous language, cashless refusal and payment, plus a different employee question with no disease name. The isolated desktop test changed an unpaid admission to a paid bill and checked privacy. It passed before the final semantic fallback and topic ordering changes. No user reviews changed.
- `python -m pytest -q -s tests/test_group.py tests/test_investigation.py tests/test_policy.py tests/measure_stage2.py tests/test_orchestration.py tests/test_case_guards.py tests/measure_stage3.py --tb=short` passed 83 checks. Retrieval fixture scored 15/15 Recall@3 and 19/19 exact citations. Local orchestration fixtures scored 10/10 task sets and outcomes, 1/1 recovery, zero false releases. No observed cross-edition leak. The guidance workflow makes no remote calls or retries.
- `ruff check claimdesk samples tests`, `npm --prefix frontend run build` and the isolated `npm --prefix frontend test -- --project=desktop group.spec.ts` passed. Full suites, mobile, Git and Docker were skipped as requested. No live insurer queries or new disease corpus.

## Multi-part questions about illness · 27 December 2026

Reproduced an investigation ending before checking expenses, documents or contacts when no procedure matched. Updated `claimdesk/investigation.py` and added `claimdesk/review_guidance.py`. The read-only graph now routes multiple questions using local embeddings and explicit wording. It checks the assigned original PDF for relevant sections and flags missing guidance. It never copies phone numbers from retrieved text into the draft. `frontend/src/Group.tsx` and `group.css` distinguish general guidance from a direct match. Updated the group guide, task list and API contract. Setup and dependencies are unchanged.

The desktop walkthrough in `frontend/tests/group.spec.ts` used an isolated group workspace and a synthetic malaria question after a hip replacement review. The PRUHealth Group edition PRUHLGP27037V012627 returned inpatient and outpatient sections (10, 25), initial waiting-period context (33), a reimbursement checklist (43–44) and notification and assistance wording (42, 43, 45). These references do not establish a benefit or payable amount. The draft was closed without posting. `tests/test_investigation.py` also exercises a different illness, repeat indexing and a changed edition missing the requested checklist and contact. No cross-edition leak observed.

- `python -m pytest -q -s tests/test_investigation.py tests/test_group.py tests/test_policy.py tests/measure_stage2.py tests/test_orchestration.py tests/test_case_guards.py tests/measure_stage3.py --tb=short` passed 82 checks. The separate retrieval fixture returned Recall@3 of 15/15 and 19/19 exact citations. The local orchestration fixture scored 10/10 on toolsets and outcomes, 1/1 recovery, zero false releases and zero incorrect holds. The officer graph does not retry or use a hosted model.
- `ruff check claimdesk samples tests`, `npm --prefix frontend run build` and `npm --prefix frontend test -- --project=desktop group.spec.ts` passed. The desktop run used port 18147. Skipped the full suites, mobile, Git and Docker as requested. No insurer contact or live eligibility lookup.

## Officer investigation · 27 December 2026

Added a read-only officer action for existing open group reviews in `claimdesk/group.py`. The new graph in `claimdesk/investigation.py` uses local MiniLM and the existing hybrid policy search. It can inspect preceding headings in the PDF order exposed by `claimdesk/policy.py`, select one related search and return an evidence checklist and a rule-based reply draft. It holds uncertain or conflicting periods for review. It has no approval, external communication or payment tool. No database changes, new dependencies or new start commands.

Updated `frontend/src/Group.tsx`, `frontend/src/group.css`, the group guide, API contracts and backlog. The operator must explicitly use a draft and confirm it after editing. The manual path remains available. See [the walkthrough](GROUP_INSURANCE.md#investigate-an-open-review).

First reproduced the missing route, conflicting duration in a synthetic policy and repeated sublimit findings in the desktop walkthrough. Added checks in `tests/test_group.py`, `tests/test_investigation.py` and `frontend/tests/group.spec.ts`. The unfamiliar hip replacement request found both a general and a specific entry under one heading. Both excerpts now share a finding. A separate knee replacement query against local public edition PRUHLGP27037V012627 returned context on pages 32, 33 and 58. No individual eligibility was established.

- `python -m pytest -q tests/test_investigation.py tests/test_group.py tests/test_policy.py tests/test_orchestration.py tests/test_case_guards.py tests/measure_stage3.py --tb=short` passed 80 checks. Ruff formatting and `ruff check claimdesk samples tests` passed after lint fixes.
- `npm --prefix frontend run build` and the isolated `npm --prefix frontend test -- --project=desktop group.spec.ts` on port 18147 passed. The final CSS build improved the dialog close icon contrast and disclosure spacing.
- Kept verification focused as requested. Skipped mobile, broad regression and benchmark runs, Git and Docker. No external model or insurer calls. The walkthrough used disposable accounts and an invented invoice.

## Group insurance portal · 27 December 2026

Implemented the [local group workflow](GROUP_INSURANCE.md) in `claimdesk/group.py`, `group_store.py` and `api.py` using the existing SQLite, policy and guided workflow stack. Added `frontend/src/Group.tsx` and `group.css`. Connected the portal in `Records.tsx` and `Support.tsx`, and reused the existing report in `Guided.tsx`. Documented in README, START-HERE, GROUP_INSURANCE, API_CONTRACTS and TASKS. No new dependencies, migration command or changes to the payment rules.

The first user creates the only local insurer administrator. HR can enroll a company roster and dependents. An employee’s identity, company and enrolled member determine the edition and schedule dates on the server. Group checks use personal mode, local policy search, and confirmed single-plan statements for estimates. Review sharing is optional. No automated approval, external submission, live utilization lookup or email delivery.

Focused checks

- `python -m pytest -q tests/test_group.py --tb=short` passed two workflow tests. Reproduced an old-tab identity mismatch first, then added the account consistency guard. Covered duplicate batch rollback, company isolation, single-use activation, session revocation, date and document mismatch, private checks, exact settlement arithmetic, reviewer access and replies.
- Ruff format and check on the new Python files, plus Ruff check on `claimdesk/api.py`, passed. `npm --prefix frontend run build` passed.
- `npm --prefix frontend test -- --project=desktop group.spec.ts` passed in Chrome using three independent profiles and a fresh, isolated records directory under local-output, port 18147, offline mode and `CLAIMDESK_GROUP_TEST=isolated`. Used synthetic account and invoice inputs and the installed public PRUHealth Group wording. Confirmed the local review handoff and HR exclusion. The isolated server was stopped. The standard server at port 8000 returned 200 and an uninitialized operator account with no seeded organization or members.
- Full suites and mobile were skipped in line with the requested light verification. Git and Docker remain on hold. No deployment, insurer or Gemini calls.

## Dense receipt rows · 27 December 2026

The earlier fictional scan missed a real failure. This follow-up used only the user-authorized lower totals and receipt region in memory, with the rest of the page excluded. No crop, identifying record or real expected amounts were added to the project. Local OCR initially failed to read the table. After the change both a tight region and a page-sized input with the rest blanked reconciled. The latter also returned a matched result from the rebuilt loopback API using OCR for all three fields. The unredacted page was not processed. No external model or insurer requests were made.

- Updated `claimdesk/bill_summary.py` and `claimdesk/intake.py` to isolate ruled rows and handle unambiguous repeated thousands separators on scans. Conflicting readings still require review. See [API limits](API_CONTRACTS.md).
- Updated `frontend/src/Support.tsx` and `support.css` to place a manual check beside the scan when no figures could be read. The uploaded file is still available when switching back.
- Added fictional regressions in `tests/test_bill_summary.py` and `frontend/tests/support.spec.ts`. Ran Ruff on the changed Python files, `python -m pytest -q tests/test_bill_summary.py` (7 passed), `npm --prefix frontend run build` and two targeted Chrome desktop tests for scanned summary review and unreadable scan recovery (2 passed). No dependency or launch changes. Full suites, mobile, Git and Docker were left out per the user's scope.

## Scanned bill summaries · 27 December 2026

Reproduced missed totals on a fictional two-table invoice and a tilted JPEG before the change. Updated `claimdesk/bill_summary.py`, `intake.py`, `document_review.py` and `finance.py` to separate charge totals, receipt totals and outstanding amounts. An overlapping deposit, conflicting reading or unreconciled scanned balance stops release. `frontend/src/Support.tsx` and `support.css` add a zoomable local image preview and a separate manual calculation. See the [usage guide](../START-HERE.md), [API contract](API_CONTRACTS.md) and backlog. Uses existing Pillow, NumPy and Tesseract. No setup changes.

- `python -m pytest -q tests/test_bill_summary.py tests/test_document_review.py tests/test_layouts.py tests/test_api.py --tb=short` passed 42 checks. The tilted image used actual local OCR. OCR disagreement tests use controlled reader output. Ruff passed on the five changed Python files.
- `npm --prefix frontend run build` passed. `npm --prefix frontend test -- --project=desktop support.spec.ts -g "Scanned summary"` with the records flag passed in Chrome at 1440 × 960. The screenshot (local only, `summary-check.png`) preceded a small reduction in preview zoom to show more of the row labels. The rebuilt loopback site responded 200 and checked a renamed synthetic image at ₹60,400.00.
- Only the visible layout of the supplied image informed the fixtures. No patient record was submitted to the application or an external service. Automatic extraction of that particular photo is unverified. Full suites and mobile were skipped for the requested light desktop pass. Git and Docker remain on hold.

## Discharge review · 27 December 2026

Implemented the first recommendations in the [patient and buyer assessment](PATIENT_AND_BUYER_ASSESSMENT.md). The new [walkthrough](../START-HERE.md) uses a fictional invoice and a pasted request. The screen compares a requested amount with recorded payments, identifies missing evidence, quotes the source files and lets the user edit a question and print the report. A letter can also be reviewed alone. A held bill suppresses the draft. The seven-role graph is unchanged and its findings can be expanded in coverage results. No new dependencies, insurer connections or launch steps.

Changed `claimdesk/{document_review,finance,intake,policy}.py`, `frontend/src/{Support,Guided,Records,PolicyQuote}.tsx`, `frontend/src/support.css`, `tests/{test_document_review,test_policy}.py`, `frontend/tests/support.spec.ts`, the quick start, backlog, assessment, API contract and this log.

Focused verification from the repository root used these commands.

- `python -m pytest -q tests/test_document_review.py tests/test_policy.py::test_procedure_vs_equipment --tb=short` reproduced the original failures, then passed all five checks. Ruff format and check passed for the six changed Python files.
- `npm --prefix frontend run build` succeeded. With the records launcher on port 8000 and `CLAIMDESK_RECORDS_TEST=1`, `npm --prefix frontend test -- --project=desktop support.spec.ts` passed both checks, including replacement of a receipt by an approval. Desktop result (local only, `reconciled.png`).
- `python -X utf8 local-output/patient_walkthrough.py` used synthetic cases and locally indexed policy documents. See the post-change log (local only, `patient_after.log`). Checked the guide invoice on loopback with the requested amount blank and ₹40,000. The recorded balance was ₹37,400 in both runs and the second flagged ₹2,600.
- No live model calls, external submissions or participant interviews. Full suites and mobile were skipped for the requested light desktop pass. Git status and Docker remain on hold.

## Seven-role coverage workflow · 27 December 2026

Changed `claimdesk/guided.py`, `Guided.tsx`, `Support.tsx`, `AgentTrail.tsx` and `agentTrail.css`. The coverage page streams real graph events and allows inspection of completed, skipped or blocked work. Home runs a fictional two-plan example only on request. See [architecture](AGENT_ARCHITECTURE.md), [contract](API_CONTRACTS.md) and [walkthrough](../START-HERE.md). No new dependencies or setup commands.

Focused verification used Ruff, three cases in `tests/test_guided.py`, `npm --prefix frontend run build` and `npm --prefix frontend test -- --project=desktop support.spec.ts` with the records test flag. Chrome at 1440 × 960 showed all seven roles and two draft links. The no-file, no-cost case skipped document reading, coding and calculation. A one-paisa mismatch stopped at the critic with no released result. All runs were local with zero retries and no model calls. Full suites, mobile and the archived case evaluation were skipped to keep verification light. Git and Docker remain on hold.

## Patient tasks · 27 December 2026

Home now offers treatment planning, bill review and rejection review. The new `Support.tsx` and `support.css` work with navigation in `Records.tsx`. `Guided.tsx` supports exact product ID matching and a review of labelled statement amounts. The local `document_review.py` router in `api.py` checks arithmetic and repeated rows or quotes decision reasons. Its review letter uses fixed questions and remains editable. No new packages, account access or setup steps. See [Start here](../START-HERE.md) and [API contracts](API_CONTRACTS.md).

Verification was deliberately limited to the frontend build, targeted Ruff checks, `tests/test_document_review.py` and desktop `support.spec.ts`. No mobile or full regression suite, live model calls, Git operations or Docker.

## Guided coverage · 26 December 2026

The records launcher starts with one or two empty plan choices. The guided graph checks one treatment against each selected edition and keeps personal coverage under review. Confirmed statement amounts can support an estimate. The separate, opt-in simulation uses campus-v1 terms, a supplied relationship and a treatment date. It accepts typed details or scanned records. Two optional practice PDFs go through the regular intake path. The app checks the ledger before displaying the chart and producing local speech. Complete supporting evidence enables draft requests. Existing case history stays isolated.

No dependencies or setup commands changed. Start with `./scripts/start.ps1` and visit [Check coverage](http://127.0.0.1:8000/#check). For the installed policy library, set `$env:CLAIMDESK_RECORDS_TEST='1'` and run `npm --prefix frontend test -- --project=desktop guided.spec.ts records.spec.ts`. Desktop checks covered the library, single and dual simulations, draft download, audio playback, exclusions and stale-result removal. No mobile tests or external calls were used for this change.

Implementation and verification

- `frontend/src/Guided.tsx`, `guided.css`, `Records.tsx`, `Home.tsx` and `workspace.css` implement the steps, the policy upload link and the route from the practice screen. `frontend/tests/guided.spec.ts` and `records.spec.ts` exercise these paths.
- `claimdesk/guided.py`, `api.py`, `review.py`, `insurers.py`, `benefits.py` and `outputs.py` connect local intake, coverage, coordination, verification and drafts. `tests/test_guided.py` includes a new fictional scanned estimate and questions mixing a policy limit and a bill.
- `python -m pytest -q` passed 313 tests. `python -m pytest -qs tests/measure_stage3.py` passed with ten correct local outcomes and zero model calls. `ruff check claimdesk samples tests` and `npm --prefix frontend run build` passed.
- Updated [Start here](../START-HERE.md), [README](../README.md), [records](RECORDS.md), [mock terms](INSURANCE_API.md), [API](API_CONTRACTS.md) and [tasks](TASKS.md). Git operations and Docker remain on hold.

## Records and public wording · 26 December 2026

The launchers now start a separate [records workspace](RECORDS.md) on loopback. The normal app cannot access the educational cases, sample documents, mock member API or synthetic benefit schedules. Old fixtures and history are preserved separately. Users can review documents, confirm the three INR amounts for each expense, print estimates and inspect original policy pages. No new packages were required. The existing python-dotenv dependency reads only the provider settings. External processing requires per-action consent.

The installed public catalog contains three pinned editions and 167 pages. Checked the ICICI Lombard wording hosted by IDFC FIRST Bank, the Prudential Health India group terms and HDFC ERGO wording. The importer verifies the publisher URL selection, PDF signature, digest, product and UIN. Repeated installation used the same editions. Six queries returned 18 page-exact citations with zero observed cross-edition results. Three unrelated queries returned no evidence. These checks do not establish personal benefits or current product applicability.

Provider verification used general questions only. The first live follow-up misclassified payer priority. The revised prompt passed the repeat. The running app returned a validated Gemini intent covering both costs and coordination. No user records, clinical uploads or policy passages were sent to Gemini for these checks. Live vision and policy selection were not tested. No insurer account, protected record, approval or settlement service was accessed.

Python 3.12 passed 294 tests. Ruff, TypeScript and the production build passed. Real-mode Chrome tests passed on desktop and mobile with generated statements. The isolated fixture suite passed 31 tests on the first run. The server-restart scenario exceeded a five-second assertion while still processing and passed on an unchanged standalone rerun. Four skips covered the two records-mode tests run separately and two desktop-only checks. The local retrieval checks found the expected clause in the top three for 15 of 15 and 30 of 30 in the two question sets. The citation checks matched 19 of 19 and 41 of 41. All ten local Stage 3 routes and outcomes matched. See [the verification commands](RECORDS.md#verify).

Changed the server launchers, application router, new records and public policy modules, intelligence routes and contracts, intake labels and policy chunking, Gemini prompts and frontend entry point. The original React workspace is isolated in Legacy.tsx. Added Records.tsx, records.css, tests/test_records.py, tests/measure_records.py and frontend/tests/records.spec.ts. Updated the getting-started, setup, API, intelligence, backlog and progress documentation. Git and Docker stayed on hold.

## Household follow-up · 26 December 2026

The [household walkthrough](HOUSEHOLD_DEMO.md) covers mixed-format intake, two independent ledgers and four member-specific letters. The household example submits the original documents through the same route as uploads. Clarification can bind two expenses by treatment and member ID or resume with the files. The reviewer checks amounts against the corresponding treatment, keeps global duplicate checks and scopes clinical evidence to each member. Generated letters cite the member’s own findings. Two review-only service patterns run offline. No new runtime dependencies, financial rules or setup steps.

The current Python 3.12 environment passed 290 tests including 22 household checks. An unfamiliar member with a fractional-rupee bill verified explicit ordering and a nonzero patient balance. Ruff and the production frontend build passed. Chrome passed 32 desktop and mobile checks on 127.0.0.2 port 8000. The viewport sweep and isolated restart ran on desktop only, accounting for two mobile skips. Four additional evaluations passed, including 31 workflow outcomes, 32 labelled document classifications and 41 verified citations across 36 retrieval prompts. Git and Docker remain on hold at the user’s request. The model provider was not contacted. No claims were submitted.

### Files and checks

- Python modules under claimdesk changed in capabilities, cases, coding, conversation, intake, intent, outputs, planning, review, workflow and workspace. Assessment arithmetic and insurer fixtures are unchanged.
- Frontend changes cover Home.tsx, Evidence.tsx, Outputs.tsx, caseApi.ts and the three household files in frontend/public/samples/household. The generator is samples/household.py. Regression cases live in tests/test_household.py and frontend/tests/household.spec.ts.
- README.md and START-HERE.md link to the new guide and docs/assets/household. The API, architecture, intelligence, output and product guides describe the scope. TASKS.md records status.
- Verification used `python -m pytest -q`, `ruff check claimdesk samples tests`, `npm --prefix frontend run build`, `npm --prefix frontend test` and `python -m pytest -qs tests/measure_stage3.py tests/measure_agents.py tests/measure_documents.py tests/measure_retrieval.py`.

## Stage 5 · 26 December 2026

The final local engineering review preserved the 42-file Stage 4 working set. Fixed inconsistent bill validation, unexpected multipart evidence, edit-time financial data loss, validation error disclosure and repeated benefit lookups. Added bounded vector reuse and a separate read-only synthetic audience mode.

Windows Python 3.12.2 and a fresh temporary installation each passed 268 tests. The production frontend built in both. Chrome passed 28 tests with two redundant mobile runs skipped. The independent financial checks exercised 1,200 generated contracts. The additional evaluation used 32 labelled documents, 36 retrieval prompts and 31 workflow scenarios. See [methods](STAGE_5_EVALUATION.md), [audit](FINAL_ENGINEERING_AUDIT.md), [demo materials](DEMO_SCRIPT.md) and [handoff](STAGE_5_HANDOFF.md).

The project is ready for a private local demonstration. Docker and hosted CI execution, authorized live model measurements, verified external schedules and independent annotation remain outside the verified scope. No public deployment or Git publication occurred.

## Phase 1 handoff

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

## Stage 4 · 26 December 2026

The local workspace now integrates the graph, versioned corrections, case conversations and history, policy references, an interactive financial flow and hypothetical comparisons. Output routes render six English PDF types and offline English, Hindi and Marathi WAV files. The original assessment and edition preview remain accessible. The earlier 34,000 INR household share lacks supporting schedules. Only the current campus-v1 simulation was reproducible.

Python 3.12 passed 249 tests. The local Stage 3 evaluation again matched ten routes and the retrieval measurement verified 19 quotes. Chrome passed 24 tests including a real server restart and a deliberately invalid planner response. Two redundant runs were skipped. The production build passed. No live provider evaluation, submission, publication or commit. See [Stage 4 handoff](STAGE_4_HANDOFF.md) for the distinction between live and local checks, the [browser guide](BROWSER_TESTING.md) for the isolated setup and [product guide](PRODUCT_EXPERIENCE.md) for the walkthrough.
