# Development backlog

## Repository presentation

- [x] Refresh the README, six-scenario walkthrough, screenshots and download links for ClaimDesk-AI.
- [x] Check the synthetic recording and generated PDF and WAV before publication.

## Product reliability · December 2026

Implemented shared INR parsing and reported claim state, OCR corrections, evidence checks, hospital and reimbursement help, settlement reconciliation, conditional order comparisons and six editable scenarios. Added the 250-case evaluation and retained the independent regression file unchanged. [Progress and decisions](PRODUCT_RELIABILITY_PROGRESS.md) · [Measured outcomes](FINAL_EVALUATION.md) · [Handoff and open limits](FINAL_HANDOFF.md)

## Repository walkthrough

- Added an illustrated employee and officer handoff, three reproducible questions and cost examples, the seven-role run and local setup to the [README](../README.md). Kept earlier demo artefacts in the [archive](ARCHIVED_DEMO.md).

## Desktop experience

- Completed the home, policy question, treatment and workplace sign-in pass. The [start guide](../START-HERE.md) covers the two entry points. The next useful feedback is whether a first-time user can find a relevant policy page and tell a private check from a request for officer review without coaching.

## Policy library

- Resolve each Gemini quote to its source on the server. Multiple reimbursement items can use one source. Keep the current local result available on a provider failure.

- Added question-focused local guidance, source links, actionable next checks and an opt-in Gemini explanation with quote verification. Live provider validation remains separate from local tests.

## Group workspace

- Simplified reviews for every supported care path. Officers see the first unresolved check and one reply editor. Employees can refresh the result to see that request’s reply. See [the two-role walkthrough](GROUP_INSURANCE.md#investigate-an-open-review).
- Revised the employee form, result, settlement explanation and officer replies around the existing cashless, reimbursement and outpatient paths. See [workflow evidence and limits](GROUP_INSURANCE.md#what-happens-outside-claimdesk).
- Implemented private employee guidance and officer routing from the same policy investigation. Next data priority is structured, company-scoped schedules and endorsements followed by authorized network, eligibility, utilization and approval records. Public policy PDFs cannot establish those facts.
- Fixed early termination for unnamed conditions. Separate expense, claims contact and document guidance can now accompany an unresolved coverage question. Verify route-specific document tables and the signed schedule manually.
- Added officer investigations with local policy search, cross-page evidence, question-based follow-up, missing evidence checks and editable drafts. A reviewer must post each response.
- Implemented the [three-role workflow](GROUP_INSURANCE.md) including persistent company schedules, expiring invitations, employee and dependent enrollment, CSV preview and scoped reviewer replies.
- Keep production work separate. Remaining limitations include secure account recovery, contract renewal and endorsements, live eligibility and benefit utilization, and organizational data retention controls. No insurer integration is implied.

## Discharge review

- Completed a local check of the supplied receipt and totals rows. Added row isolation, strict handling of repeated OCR grouping separators and a single recovery form for scans with no usable amounts. Saved fixtures remain fictional. Continue validating new layouts separately from the regression suite.

- Added single-page charge and receipt summary recognition, local image cleanup, scan preview and an independent three-amount check. More complex multi-page receipt allocations still need review.

- Completed local bill and receipt reconciliation, pasted message follow-up, cautious decision routing and procedure-specific joint replacement retrieval. Coverage details are expandable. See the [quick start](../START-HERE.md).
- Next, validate the [interview and comparison plan](PATIENT_AND_BUYER_ASSESSMENT.md#pilot-worksheet) with volunteers. No real records or names are needed. Track unclear wording, unsupported layouts, refunds, repeated deposits and staff correction time separately. Multi-payment allocation and insurer account verification remain outside this demo.

- Completed the seven-role guided graph, progressive status display, selectable findings and opt-in home example. The local coding step only checks printed codes. Personal eligibility still requires insurer confirmation.

## Patient tasks

- Added a task chooser, product ID matching, optional benefit prefill, bill checks and local decision review with an editable draft. Personal insurer access remains unconnected.
- Validate usability with first-time participants before assigning a usability score. Confirm sandbox participation terms with NHA before any integration.

## Guided coverage

- Completed the desktop plan selector, single-expense document check, policy citations, separate mock coverage checks, coordinated costs, draft requests and offline audio. See [Start here](../START-HERE.md).
- Personal coverage still depends on confirmation from the insurer. No patient-specific membership, live balances, plan rules or submission service is connected.

## Records and live processing

- The [records launcher, provider controls and statement checks](RECORDS.md) passed desktop and mobile Chrome tests.
- Index versioned public wording with source checks. Three editions installed. Two differently named Prudential PDFs with a shared UIN remain excluded.
- Direct account integration is unavailable without an insurer API contract and authorized credentials. Git and Docker remain on hold.

## Household review follow-up

| Priority | Work | State |
| --- | --- | --- |
| P0 | Match multiple patients, enforce clinical holds and check treatment-specific bills | Complete |
| P0 | Verify scoped draft PDFs, reimbursement gates and independent ledger reconciliation | Complete |
| P1 | Show review-only PT references and run the [three-record demo](HOUSEHOLD_DEMO.md) through real uploads | Complete |
| Deferred | Git and Docker | On hold at user request |

## Original milestone backlog

| ID | Priority | Deliverable | Depends on | Acceptance | Status |
| --- | --- | --- | --- | --- | --- |
| F01 | P0 | Standalone paise calculation | assessment.md | All fixture rows, invalid inputs, one-paise and reconciliation checks pass | Done |
| F02 | P0 | Customer entry and results | F01 | Explicit submission, sources, questions, visible failures, start over and two viewport checks | Done |
| F03 | P0 | Local synthetic document intake | F01 | Native and scanned PDFs, images, manual clarification, duplicate and conflict handling | Done for labelled statements |
| F04 | P0 | Reproducible local foundation | F02, F03 | Pinned packages, documented run, offline tests, project rules and reusable checks | Done |
| P01 | P1 | Two versioned mock plans and membership API | F01 | Explicit synthetic terms, payer ordering and independent benefit calculations verified by hand. API failure holds the estimate | Next |
| P02 | P1 | Broader invoice extraction and review | F03 | Unfamiliar totals, discounts, noisy scans and contradictory identities have evidence and review routes | Planned |
| P03 | P1 | Conditional LangGraph workflow and retrieval | P01, P02 | Product and version filtered evidence, seven bounded roles, connected prompts, replayable trace and clarification. Test invalid model responses offline | Planned |
| P04 | P2 | Validated outputs | P03 | Applicable draft PDFs, interactive Sankey and playable audio agree with the ledger | Planned |
| P05 | P2 | Reproducible demo and CI | P04 | Fresh checkout, success and recovery, optional live evaluation clearly identified | Planned |

## Stage 2 checklist

| ID | Priority | Work and acceptance | Depends on | State |
| --- | --- | --- | --- | --- |
| M1 | P0 | Reproduce Phase 1 tests and inspect branch | Phase 1 | Verified |
| M2 | P0 | Consent-gated provider transport, timeout and retries | M1 | Contract tested |
| M3 | P0 | Task prompts and validated output schemas | M2 | Contract tested |
| M4 | P0 | Multi-intent, mentions and Indian money normalization | M3 | Local suite passed |
| M5 | P0 | Multimodal preview and bounded OCR recovery | M4 | Local suite passed |
| M6 | P1 | Documented medical evidence, conflicts and licensed-reference hook | M5 | Synthetic reference tested |
| M7 | P0 | Content-addressed edition and original PDF storage | M6 | Verified on synthetic PDFs |
| M8 | P0 | Real persistent clause embeddings | M7 | Local MiniLM verified |
| M9 | P0 | Hybrid search and verifiable citations | M8 | Synthetic evaluation passed |
| M10 | P0 | Customer workspace and recoverable failures | M9 | Desktop/mobile journeys passed |
| M11 | P0 | Automated evaluation and regression | M10 | 144 Python tests and 10 Chrome journeys passed |
| M12 | P0 | Reproduction instructions and audit | M11 | Local verification and handoff recorded |
| S2-V | P1 | Authorized Gemini intent, PDF and citation checks | M2, M7 | Three live checks and a distinct end-to-end API request passed |
| S2-P | P1 | Resolve prospectus product identifiers and independently review labels | M7, M11 | Pending issuer clarification and independent review |
| S3 M1–6 | P0 | Typed planner, tools, graph, checkpoints | S2 | Local and mocked verification passed |
| S3 M7–10 | P0 | Fictional providers and campus calculations | M1 | Tested with independent reference |
| S3 M11–14 | P0 | Critic, correction, timeline and case UI | M6, M10 | Holds and resume verified |
| S3 M15–16 | P0 | Regression, measurement and handoff | M14 | See STAGE_3_HANDOFF.md |
| Product rules | P1 | Verified schedule and permitted priority choices | S2-P | Blocked on reviewed product terms |
| S4 M1–5 | P0 | Audit, shell, home, responsive upload and samples | S3 | Local profile verified. Original reference schedules missing |
| S4 M6–8 | P0 | Persistent assistant, clarification, timeline | S3 | Local and invalid-response paths tested |
| S4 M9–13 | P0 | Dashboard, flow, scenarios, sources and history | S4 M6 | Original and hypothetical release paths separated |
| S4 M14–16 | P0 | PDFs, speech, accessibility and responsive layouts | S4 M9 | Local generation and Chrome playback tested |
| S4 M17–18 | P0 | Regression and handoff | S4 M16 | See STAGE_4_HANDOFF.md |
| S4 live | P1 | Six synthetic live checks including follow-up | Explicit usage authorization | Unmeasured |

## Stage 5

| Milestone | Priority | Work | Evidence and disposition |
|---|---|---|---|
| M1–3 | P0 | Preserve work, audit release and money | Snapshot and regression suite, seven hand examples and 1,200 generated combinations verified |
| M4–6 | P1 | Extraction, search and graph evaluation | [Reproducible local results](STAGE_5_EVALUATION.md) |
| M7–10 | P0 | Model boundaries, security, isolation and performance | [Read-only demo controls](SECURITY_REVIEW.md) and offline tests passed. Live evaluation requires separate authorization |
| M11–13 | P1 | Browser, PDFs, voice, fresh install | [Windows Chrome evidence](BROWSER_TESTING.md) and separate clean installation passed |
| M14–15 | P1 before hosting | Container and CI | Files and syntax checked. Execute Docker smoke and hosted workflow before deployment |
| M16–20 | P1 | README, assets, interview, rubric and final regression | [Final handoff](STAGE_5_HANDOFF.md) |
| Future | P2 | Independent labels, harder layouts, native speech review | Pending reviewers. No verified insurer integration |
