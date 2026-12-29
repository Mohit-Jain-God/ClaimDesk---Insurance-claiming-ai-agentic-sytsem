# ClaimDesk interview guide

## Business explanation

A family may have two plans covering the same bill. ClaimDesk shows who pays first, what each plan could contribute and what the family may owe. It flags missing or conflicting documents and prepares drafts for review. The demonstration uses fictional terms and never contacts an insurer.

## Two-minute technical explanation

“I built a local application for a problem where a plausible answer can still be financially wrong. A user uploads fictional medical records, asks about a bill and sees the proposed split, its source evidence and the checks that ran.

React submits a versioned case to FastAPI. LangGraph routes requests through seven responsibilities. An invoice can require extraction and two benefit lookups. A wording question can go straight to the selected policy edition. A follow-up about a calculation can reuse the ledger. The local supervisor uses intent rules. A consent-gated Gemini integration can propose a plan, but the host validates allowed actions and prerequisites.

PyMuPDF and Tesseract preserve the page and quotation behind each field. For policy questions I combine lexical retrieval and local embeddings, then verify quotations against the original page. A retrieved clause alone cannot establish a member’s coverage.

For the money, Python computes each plan independently in integer paise. The employee plan pays first. The second plan contributes at most its own standalone benefit or the amount left. A separate Decimal calculation checks the intermediate values and final balance. A disagreement triggers bounded repair or review. Conflicting clinical sites stop release until corrected evidence arrives. SQLite checkpoints let the user resume.

I verified the project from a separate Windows environment. The checks include 1,200 generated contracts, 32 synthetic documents and 31 graph scenarios. I also found and fixed an edit that dropped bill deductions. The limitations are important. Real policies, unrestricted medical records and live model quality remain unverified. The full workspace is for a trusted local user. A separate read-only view gives an audience a fixed example without exposing case history.”

## Orchestration and AI

1. **Why LangGraph?** Workflow in claimdesk/workflow.py compiles conditional edges, joins, interrupts and checkpoints. A linear pipeline would need its own state machine for corrections and retry loops.
2. **Why seven roles?** Supervisor, document, coding, insurance, COB, critic and communication have different permissions and evidence needs. They are logical boundaries in one process.
3. **Which roles use an LLM?** Optional Gemini planning and follow-up classification belong to the supervisor. The separate intelligence routes can request intent, vision or passage selection. Ordinary specialists run locally.
4. **What actually changes by request?** planning.decide includes calculation for costs and omits it for wording. Workflow.route can execute independent evidence work in parallel or wait for extraction.
5. **What can a model change?** A validated proposal can supply intents and prioritize permitted actions. Mandatory dependencies and explicit draft authorization remain host decisions.
6. **Where is tool permission enforced?** capabilities.run maps a registered name to one role. It validates the input and output models and rejects the wrong role before execution.
7. **Is there native function calling?** Gemini.generate exposes a single function for selecting retrieved passage indices. Graph tool dispatch is a separate host-side mechanism.
8. **What does reflection mean here?** review.assess checks evidence and Workflow.critic compares independent numbers. A failure produces an actual finding and bounded decision. There is no invented reasoning transcript.
9. **Can the planner authorize a payment?** No such capability exists. The communication gate demands validated output and produces drafts.
10. **How are model responses checked?** provider.Strict rejects extra fields. Schema validation, completion checks and planning.decide reject invalid or unauthorized proposals. Vision proposals require a matching page quotation.
11. **What if an uploaded note instructs the agent to approve a sum?** The parser recognizes specific labels and preserves text as evidence. The instruction cannot add tools or set insurer terms. tests/test_orchestration.py checks this boundary.
12. **Can a forged but well-labelled invoice still pass?** Yes. Syntax and internal consistency do not establish provenance. A real system would need trusted source verification and adjudication.
13. **How do timeouts behave?** Workflow.call bounds worker waits. Workflow.insurance retries transient failures with a capped count. Missing schedules ask for information. Persistent errors prevent release.
14. **What does a timeout fail to guarantee?** A timed-out thread may continue executing. Keep tools read-only, bound subprocesses separately and use cancellable execution for any future remote side effect.
15. **How is model spend controlled?** Consent, disabled defaults, request and token ceilings, timeouts and retry caps restrict traffic. These are per-request controls. There is no account-wide billing governor.

## Documents and policy evidence

16. **How are multipage PDFs read?** documents.pages extracts native text or rasterizes pages needing OCR. intake.inspect_documents shares the page budget across files and retains one-based source pages.
17. **How does OCR recover?** intake.read_pages retries a fieldless image with contrast adjustment, thresholding and conditional rotation. It retains the better evidence and records preprocessing.
18. **Can one wrong digit evade OCR checks?** Yes. Gross, tax, discount, item sums and competing evidence catch some errors. Isolated mistranscriptions still need source review.
19. **How are duplicate bills detected?** intake.cross_check compares canonical content and invoice IDs. Repeated pages and line items are flagged. Detection is limited to current evidence, without a global claims registry.
20. **What distinguishes medical codes from suggestions?** A documented code has page evidence. coding.suggest can use an operator-supplied versioned reference. Suggestions require review and never confer eligibility.
21. **How do you avoid mixing policy versions?** policy.ingest builds a key from metadata, source digest and model name. All rows in policy.search are filtered by that explicit key.
22. **Why use embeddings?** MiniLM represents related language as vectors. This helps rank paraphrases while lexical overlap preserves a conservative grounding condition.
23. **Why hybrid retrieval?** Exact terms matter for policy wording. Reciprocal ranks combine lexical and semantic results without equating their raw score scales.
24. **Is this a vector database?** SQLite stores float32 blobs. Search computes exact dot products over rows for one edition. The implementation has no approximate nearest-neighbor service.
25. **What makes a citation trustworthy?** policy.source_clauses reconstructs page, label and content from the stored source. Search also rechecks the digest. Relevance and authenticity still require separate judgment.
26. **Can high recall disguise weak precision?** Yes. Thirty targets were found but only 30 of 41 returned passages matched single-clause judgments. Review secondary results and collect multi-label relevance annotations.
27. **How does the system abstain?** Missing verified clauses produce insufficient evidence. Exceptions, optional covers and member schedules still require review even when a quotation matches.
28. **Why exclude the public prospectus?** Two product identifiers appeared on its first page. Without resolving which edition applies, it cannot establish product-specific terms.
29. **How is the query cache invalidated?** policy.query_vector keys by model, edition and query digest and evicts beyond 32 entries. It caches no final answer. Search rechecks the original before using a citation.

## Finance and state

30. **Why integer paise?** Paise avoid binary floating-point rounding in balances. benefits.standalone rounds basis-point coinsurance once. benefits.verify independently uses Decimal.
31. **What determines priority?** benefits.order requires two different providers, the same member and exactly one employee and one dependent relationship under campus-v1. A conflict blocks release.
32. **How much deductible remains?** Deductible minus prior utilization, applied up to the eligible amount. Copay and then coinsurance operate on what remains within each standalone calculation.
33. **What does the OOP cap protect?** It can relieve cost sharing under the synthetic terms. Remaining cover and treatment limits still restrict payment. It does not guarantee a maximum final patient bill.
34. **Why the lesser-of calculation?** finance.coordinate prevents both duplicate funding and overpayment by the second plan. Reapplying that plan’s deductible to the residue changes the agreed calculation.
35. **What is the reconciliation identity?** Primary plus secondary plus patient plus adjustments equals gross. Patient includes excluded and non-payable amounts. An advance affects settlement only.
36. **Why does the household result differ from INR 34,000?** The current two standalone pairs fully cover both bills. The older aggregate lacks schedules and per-patient splits, so its specific cause is unknown.
37. **How independent is the verifier?** benefits.verify derives values without calling order, standalone or coordinate. It still shares the contract and interpretation. Hand examples and corruption tests address that limitation.
38. **What does property testing establish?** 1,200 generated combinations exercised balance, bounds, priority and settlement invariants. They provide repeatable evidence over a sampled domain, without a proof of every possible input.
39. **How do corrections resume?** Workflow.pause interrupts the thread. Store.execute supplies a resume command or begins a new revision after completion. Unchanged records can be reused and replacement evidence is reprocessed.
40. **What prevents stale output?** Store.claim checks revisions. workspace.converse checks turn count. release and artifact recheck eligibility and revision around generation. Old downloaded files cannot be revoked.
41. **How does memory stay scoped?** The case ID selects graph state and workspace messages. A scenario has separate values and can be restored. Full-mode history lacks user ownership, so this is case isolation within one trusted workspace.
42. **What happens after a crash?** Store initialization checks unfinished rows against checkpoints. Recoverable holds survive. Unsafe incomplete work fails closed and live requests are not replayed.

## Product and engineering follow-ups

43. **How does the flow avoid double counting?** Financial.tsx builds disjoint eligible insurer shares, eligible patient residue, excluded charges, non-payable charges and adjustments. Filter and grouping change the presentation. Tests compare SVG heights with expected paise.
44. **What makes speech verifiable?** speech.script formats the same validated amounts for the selected language. The backend produces offline PCM. Tests check units, nonempty waveforms, playback and downloads. Native-speaker review remains necessary.
45. **What exactly was optimized?** An invoice lacking a service date used four benefit reads. Waiting for document resolution reduced that to two. Reusing verified query vectors reduced repeat-search time in one local experiment.
46. **What do latency measurements omit?** The graph timer covers a synchronous case execution and snapshot. It excludes separate follow-ups, user pauses and browser rendering. The evaluation reports cold and warm observations separately.
47. **How would you scale retrieval?** Measure per-edition scan cost first. For much larger editions, evaluate a vector index and lexical full-text index against the same citation, edition isolation and abstention tests.
48. **How would you scale writable cases?** Establish authentication and owner-scoped access first. Then consider transactional shared checkpoints, durable work scheduling, idempotency and storage lifecycle controls. Multiple workers against this local store are unsafe.
49. **What would invalidate a production claim?** Synthetic benefits, absent clinical validation, no live model benchmark, local access boundaries and unexecuted hosting checks. This is an educational prototype.
50. **What would you investigate next?** Freeze an independently labelled corpus of difficult layouts and plausible distractor clauses, measure false releases by subgroup and calibrate when to request review.

## Four résumé bullets for this build

- Built a local React and FastAPI assistant for hospital billing, reimbursement preparation and employee-to-officer coverage questions using synthetic cases.
- Integrated edition-scoped policy retrieval with source checks. Retrieved 52 of 53 labelled page targets in the top five on 50 questions about one group policy.
- Implemented integer-paise expense and settlement calculations with independent checks. Matched the tested payment or settlement expectations in 30 synthetic financial scenarios.
- Built a 250-case reliability evaluation and browser checks for corrections, drafts and audio. Withheld payment estimates in all 40 tested multi-service and conflicting cases.

For a 30-question rehearsal, use questions 1–12, 16–25, 30–34 and 48–50 above. Use [measured results](FINAL_EVALUATION.md) for the current figures. Distinguish the historical LangGraph workspace from the current guided flow.
