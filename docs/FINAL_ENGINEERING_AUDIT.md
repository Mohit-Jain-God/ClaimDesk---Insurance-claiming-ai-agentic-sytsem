# Final engineering audit

**Verdict · READY_FOR_LOCAL_DEMO**

**Internal engineering estimate · 72–82 out of 100.** This is an engineering judgment using the four categories supplied in the Stage 5 brief. It is neither an official Prudential score nor a claim of production suitability. The referenced docs/rubric-review.md was absent. No missing scoring details were inferred.

## Feature inventory

Status describes the strongest evidence available for each feature. LOCAL_ONLY means intentionally restricted to a trusted local operator. A passing test verifies the listed scope only.

| Capability | Status | Direct evidence or boundary |
|---|---|---|
| Idle home, samples, new analysis | IMPLEMENTED_AND_VERIFIED | Chrome journey and workspace specs |
| Upload, removal, replacement | IMPLEMENTED_AND_VERIFIED | Real PDF and image submission, replacement and revision checks |
| Multiple pages | IMPLEMENTED_AND_VERIFIED | Six two-page cases and page budgets |
| OCR and fallback | IMPLEMENTED_AND_VERIFIED | Tesseract on 16 JPEGs, rotated retry and blank controls |
| Gemini vision extraction | IMPLEMENTED_BUT_UNVERIFIED | intelligence_api documents route, mocked transport only |
| Local intent classification | IMPLEMENTED_AND_VERIFIED | Intent checks across 31 graph revisions |
| Medical information | PARTIALLY_IMPLEMENTED | Labelled findings, procedure, site and identity checks. No broad clinical understanding |
| Procedure code suggestions | PARTIALLY_IMPLEMENTED | Separate documented fields and optional reference matcher. No licensed clinical corpus supplied |
| Insurer services | MOCKED_EXTERNAL_BOUNDARY | Two actual local services and API routes with synthetic schedules and failures |
| Policy ingestion and retrieval | IMPLEMENTED_AND_VERIFIED | Synthetic PDF ingestion, deduplication and conflicting editions |
| Embeddings | IMPLEMENTED_AND_VERIFIED | Clean model download, 384 dimensions, real local inference |
| Vector index | IMPLEMENTED_AND_VERIFIED | SQLite float32 blobs and exact scoped scan |
| Hybrid search | IMPLEMENTED_AND_VERIFIED | Lexical scores, semantic scores and rank fusion |
| Page citations | IMPLEMENTED_AND_VERIFIED | 41 returned quotations matched original clauses and pages |
| Real product reconciliation | BLOCKED | Two product IDs and absent verified schedules |
| Local supervisor planning | IMPLEMENTED_AND_VERIFIED | planning.decide and compiled conditional StateGraph |
| Live planning, intent, topic and selection | IMPLEMENTED_BUT_UNVERIFIED | Provider code and rejection tests. No paid calls authorized |
| Tool dispatch and permissions | IMPLEMENTED_AND_VERIFIED | Typed registry and denied capabilities |
| Conditional routing | IMPLEMENTED_AND_VERIFIED | Branches differ for claims, checklists and wording |
| Reflection | PARTIALLY_IMPLEMENTED | Coded critique, evidence checks and bounded repair. No open-ended model deliberation |
| Financial verification | IMPLEMENTED_AND_VERIFIED | Independent Decimal path and deliberate ledger corruption |
| Clarification, replacement and resume | IMPLEMENTED_AND_VERIFIED | Missing schedule and matched clinical corrections |
| Checkpoint restart | IMPLEMENTED_AND_VERIFIED | Store reopen and separate process restart in Chrome |
| Conversation memory | LOCAL_ONLY | Stored per case and revision, tested across refresh and switch |
| What-if and restore | IMPLEMENTED_AND_VERIFIED | Original ledger unchanged, secondary removal and limit edits |
| Dashboard and proportional flows | IMPLEMENTED_AND_VERIFIED | Six widths against paise, filter, grouping, touch and keyboard |
| Draft documents | IMPLEMENTED_AND_VERIFIED | Six types exercised, three representative files rendered |
| Audio | IMPLEMENTED_AND_VERIFIED | Three local voices, WAV bytes, browser playback and downloads |
| History | LOCAL_ONLY | Reopen, rename and search. Same operator can see all cases |
| Responsive interface | IMPLEMENTED_AND_VERIFIED | Chrome desktop and mobile emulation, seven widths |
| Restricted demonstration | IMPLEMENTED_AND_VERIFIED | Browser smoke and server allowlist, no public deployment |
| Authenticated multi-user access | MISSING | Full mode must remain private |
| Container and hosted CI | IMPLEMENTED_BUT_UNVERIFIED | Static checks only. No Docker executable or remote run |

## Findings, corrections and open boundaries

Priority reflects impact before correction. Expected behavior and the corrective action are recorded together. Regression evidence is in [final guards](../tests/test_final_guards.py), [browser checks](../frontend/tests/final.spec.ts) and [evaluation](STAGE_5_EVALUATION.md).

| Priority and location | Observed impact | Required behavior, change and evidence |
|---|---|---|
| P0 · Home.tsx submit | Editing gross silently zeroed four existing bill components, changing patient liability. | Retain adjustment, exclusion, non-payable expense and advance on the same member. Block incompatible changes. Chrome reproduced four zeros, then verified the revised ledger on desktop and mobile. |
| P0 · review.assess | A conflicting bare total or a negative currency amount could coexist with a released bill. | Hold on contradictions. Added amount and sign checks, then fixed a test showing a valid compound lakh amount was truncated. Both invalid cases now pause and the valid control completes. |
| P0 · cases.submit | An unexpected file field allowed an estimate that ignored the attachment. | Reject unexpected fields and repeated scalars before launching work. Unexpected file regression now returns 422. |
| P0 for public use · workspace.history and api middleware | Shared history and source routes allow access across visitors. | Keep full mode on loopback. The separate synthetic mode denies private paths and mutations at the server. Two loopback checks confirmed HTTP 403. Public writable mode remains prohibited by design. |
| P1 · api.bound_intelligence_requests | The quick calculator missed the origin check. Default validation echoed input bodies. | Apply the boundary to application mutations and redact schema errors. Foreign origin and marker-string regressions pass. |
| P1 · intake.inspect_documents | A tax invoice with alternate labels was classified unknown. | Added explicit tax invoice, number, date and payable aliases. A payable amount with an advance or outstanding balance requires confirmation. Both controls passed. |
| P2 · Workflow.route and join | Dated bills could perform four lookups for two policies. | Wait when service date is missing. The regression counts two reads and the stale-date guard still passes. |
| P2 · policy.search | The same exact query repeatedly ran the encoder. | Reuse bounded, edition-scoped vectors only. Verify every source each time. Repeated search dropped from 15.322 to 3.070 ms in the measured runs. |
| P2 · workspace.css metrics | The desktop large-amount grid stranded one of four cards on its own row. | Use balanced wide columns with a mobile stack. Rebuilt, recaptured and reran the viewport checks. |
| P2 · policy.search relevance | Eleven additional results were outside the single target label. | Present source text with review status. Collect independent, multi-label relevance judgments before changing thresholds. |

No unresolved P0 or P1 failure was observed within the supported local synthetic path. The public full workspace would still be a P0 privacy risk. Live-provider quality, real product terms, Linux runtime and a remote delivery pipeline are unverified or blocked. No approved schedule supports the historical INR 34,000 patient-share claim. See [the worked arithmetic](STAGE_5_EVALUATION.md#financial-verification).

## Rubric estimate

| Category | Internal range | Basis and tests | Weakness and next improvement |
|---|---:|---|---|
| Agentic autonomy and control flow | 27–31 / 40 | workflow.py, planning.py, capabilities.py and cases.py execute conditional tools, durable interrupts and independent repair. measure_agents.py matched 31/31 outcomes and 166 calls with three recoveries. | The local supervisor is rule-driven, planning action order has limited influence on graph topology and live proposals lack execution evidence. Compare authorized live and local routes on adversarial paraphrases. |
| Multimodal integration | 12–15 / 20 | documents.py, intake.py, coding.py and intelligence_api.py preserve PDF and OCR evidence. measure_documents.py found 22/22 applicable totals. | Labels and generated templates constrain results. No live vision, independent clinical review or unrestricted code set. Evaluate real-layout synthetic forms and ambiguous tables. |
| Mathematics and compliance | 17–18 / 20 | finance.py, benefits.py and review.py. Hand calculations, generated properties, tampered ledgers, expiry, exclusions and role tests. | One teaching profile, no verified product compliance, no family pool or longitudinal adjudication. Obtain versioned terms and independent case ledgers before expanding. |
| Output aesthetics and usability | 16–18 / 20 | Financial.tsx, Outputs.tsx, outputs.py and speech.py. Desktop and mobile Chrome, real SVG widths, PDFs and audio. | Other browsers, accessibility technology and native-speaker review remain open. Test keyboard-only recovery and speech comprehension with independent reviewers. |

The ranges add to 72–82. No comparison with other submissions or claim about ranking is justified.

## Process review

Three reachable commits, an existing feature branch and a substantial uncommitted Stage 4 working set were present. Local history alone cannot establish PR review, remote checks, direct commits or prior assessment submission history. No process deduction was numerically assumed. Missing review history and the absent rubric file are evidence gaps. The credential scan found no matching values in current sources or reachable history. See [security scope](SECURITY_REVIEW.md). No commit, push, remote workflow, provider spend or deployment was performed.

Preserve the baseline and split review into the Stage 4 workspace, correctness and isolation fixes, reproducible evaluations, then delivery and portfolio assets. Review actual diffs and CI results at each step. Do not rewrite existing history or fabricate retrospective approvals.
