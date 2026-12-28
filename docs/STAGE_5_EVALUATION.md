# Stage 5 verification record

26 December 2026 · Windows · Python 3.12.2 · Node 22.19.0 · npm 10.9.3 · installed Google Chrome. All inputs are synthetic. The checks exercise local implementations. Two fictional insurers supply deterministic schedules. No provider request was sent.

## Reproduce

After [setup](../README.md), run from the repository root. Each measurement module runs explicitly so the ordinary regression suite stays separate. Keep outputs with timing details in ignored local-output. Test directories are disposable. Labels live only under tests.

```powershell
python -m pytest -q --hypothesis-show-statistics
python -m pytest -qs tests/measure_agents.py tests/measure_stage3.py tests/measure_retrieval.py tests/measure_documents.py
python -m pytest -q tests/test_coordination.py tests/test_orchestration.py tests/test_case_guards.py
ruff check claimdesk samples tests
python -m pip check
npm --prefix frontend run build
npm --prefix frontend test
```

The last command needs the built workspace on loopback port 8000. See [browser setup](BROWSER_TESTING.md). The regression suite went from 249 to 268 passing tests. The four explicit measurement modules passed separately in 30.79 s. Do not add measured scenarios, Hypothesis examples or browser projects to the unit-test count.

## Financial verification

[Campus-v1 M1, T1, B1 and B2](INSURANCE_API.md) are invented terms. The [assessment](assessment.md) supplies the lesser-of rule. No real plan has been adjudicated. The eligible base subtracts exclusions, non-payable costs and adjustments from gross. Each policy gets that same base. Apply remaining deductible, copay, basis-point coinsurance rounded half up, then OOP relief and hard limits. Pay the employee plan first. The dependent plan pays the smaller of its standalone benefit and the unpaid eligible amount. Patient liability adds exclusions and non-payable costs. Advances change settlement only.

| INR | Priya, Cedar first | Priya, Harbour second | Aarav, Harbour first | Aarav, Cedar second |
|---|---:|---:|---:|---:|
| Eligible |30,000|30,000|450,000|450,000|
| Deductible less prior use |5,000 − 1,000|10,000 − 1,000|10,000 − 1,000|5,000 − 1,000|
| Copay |1,000|500|500|1,000|
| Coinsurance base |25,000|20,500|440,500|445,000|
| Coinsurance |2,500|4,100|88,100|44,500|
| Share before OOP relief |7,500|13,600|97,600|49,500|
| OOP relief |0|0|0|500|
| Before limits |22,500|16,400|352,400|401,000|
| Remaining cover |280,000|380,000|380,000|280,000|
| Treatment limit |18,000|18,000|400,000|300,000|
| Standalone |18,000|16,400|352,400|280,000|
| Payment |18,000|12,000|352,400|97,600|

Both residuals are zero. Priya and Aarav together owe INR 0 on 480,000 under these assumptions. The earlier INR 34,000 implies 446,000 paid. The three reachable commits and assessment provide no previous schedules or patient-level split that explains it. This is an unresolved reference mismatch. The difference cannot be attributed to a particular rounding rule, priority or deductible without the original schedule and ledger. No term was changed to fit either answer.

A counterexample to applying the second deductible to the residue uses 10,000 paise eligible, a primary sublimit of 6,000 and a secondary deductible of 5,000. Secondary standalone is 5,000 and payment is 4,000. Applying 5,000 to only the residue would incorrectly leave 4,000 with the patient. For a large nonzero patient share see the [sample ledger](assets/outputs/ledger.json).

The test-only [property suite](../tests/test_properties.py) ran 1,200 valid generated combinations, zero invalid draws and zero failures. It checks bounds, utilization, reversed inputs, remaining deductible, advance independence, exact gross reconciliation and the independent Decimal verifier. Seven separately hand-calculated cases include zero, a half-paise tie, 10¹³ paise, exhausted cover, consumed and partial deductibles, small sublimits and OOP relief. Graph tests add household independence, repeated invoices, conflicting roles, missing schedules, exclusion, expiry, ledger corruption and unavailable insurers. A second implementation of the same assumptions cannot validate the assumptions themselves.

## Documents

[Generator and expected facts](../tests/measure_documents.py) use fixed records, random filenames, variable field order, delimiters, split labels, six two-page records, different currency formats and processed JPEGs. The last eight records were reserved for reporting. Exact means equal labelled value or exact integer paise. An itemized document passes when all labels, counts, unit prices and line totals match. Dashes denote inapplicable fields.

| Type | Class and name, each | Number and date, each | Amount | Items | Mean ms |
|---|---:|---:|---:|---:|---:|
| Hospital invoice |12/12|12/12|11/11|—|490.2|
| Physiotherapy |4/4|4/4|3/3|—|296.5|
| Itemized |4/4|4/4|4/4|4/4|343.3|
| Surgery estimate |4/4|—|4/4|—|403.5|
| MRI |2/2|—|—|—|485.1|
| Diagnostic |3/3|—|—|—|189.8|
| Membership card |3/3|—|—|—|844.9|
| All |32/32|20/20|22/22|4/4|441.5|
| Reserved subset |8/8|5/5|6/6|1/1|651.4|

| Input | Class and name, each | Number and date, each | Amount | Mean ms |
|---|---:|---:|---:|---:|
| Text PDF |10/10|5/5|5/5|2.5|
| Multipage text PDF |6/6|5/5|5/5|3.5|
| JPEG scan |4/4|2/2|3/3|939.7|
| Sideways |3/3|2/2|2/2|1187.0|
| Faded |3/3|2/2|2/2|904.3|
| Blurred |2/2|2/2|2/2|605.8|
| Tilted, tinted JPEG |4/4|2/2|3/3|709.6|

Tesseract read 16 images with 12/12 applicable amounts. Two omitted totals stayed missing, two blank image controls yielded no usable facts, and three paired checks detected duplicate invoice, differing identity and conflicting laterality. These controls are separate from the 32 records. Missing means no invented bill in resolve. Graph tests check that a required missing bill causes a hold.

The fixture templates share familiar labels and clean fonts. Tilt is simulated, real photographs, handwriting, arbitrary tables and population accuracy remain unmeasured. A separate unfamiliar tax invoice initially failed classification and extraction. Added explicit labels for invoice number, date and total payable. A balance or advance alongside total payable now needs confirmation. No tuning against the eight reserved rows. Vision transport tests use mocks, with zero live vision samples.

## Retrieval and grounding

[Retrieval harness](../tests/measure_retrieval.py) uses 15 existing and 15 additional clause judgments plus six unsupported prompts. Labels were checked against the numbered synthetic wording during engineering review. Independent human annotation and inter-rater agreement remain unavailable. This small edition has 15 clauses on four pages.

The system chunks actual PDF text, stores 384-dimensional MiniLM vectors as SQLite blobs and computes exact dot products in the selected edition. The index is a linear scan. BM25-style scores and semantic ranks are fused with reciprocal rank weights. Lexical overlap and a semantic threshold gate evidence. Source digest, model, edition and original page, label and quote are checked. The test reopens the original PDF separately. It checks duplicate ingestion, an unknown edition, different insurer and a conflicting replacement waiting period. The test suite also changes a stored page and checks that invalid evidence is omitted.

| Measure | Result |
|---|---:|
| Recall at 3, one target per supported question |30/30|
| Precision among returned passages, at most three each |30/41|
| MRR on supported questions |1.000|
| Matching original page, label, edition and quotation |41/41|
| Unsupported or wrong lead extract among answers |0/30|
| Appropriate abstention |6/6|
| Mean search time across 36 prompts |9.40 ms|

Eleven secondary results were outside the single relevant label. A valid citation can be irrelevant. Optional coverage still needs the schedule. This evaluates extractive retrieval only. No generative faithfulness score is available. The local 79-page prospectus was rechecked against [the recorded digest](INTELLIGENCE.md). Page one contains two different product identifiers. No public edition was indexed or redistributed.

## Graph and provider boundaries

[Scenario manifest](../tests/measure_agents.py) runs Store.execute and the compiled graph. Expected completed, clarification, document and review states were assigned before execution. The 31 runs include resume and replacement as distinct revisions. Call counts use started events for that revision, including bounded retries. Follow-ups and cancellation have separate assertions outside the timed starts.

| Measure | Result |
|---|---:|
| Expected terminal state or deliberate pause |31/31|
| Expected intent present and exact tool multiset, each |31/31|
| Unexpected calls relative to declared multisets |0/166|
| Successful recoveries after replacement, restart or transient bad ledger |3/3|
| False releases on expected holds |0/22|
| Incorrect holds on expected successes |0/9|
| Expected clarification field and nonempty reason |11/11|
| Mean starts and duration |5.35 tools, 204.0 ms|

The checklist tests include an invoice, blank PDF, two members, failed schedules, exhausted limits, invalid planner, unavailable provider, clinical deferral, duplicate invoice and rejected ledgers. Two follow-ups, a 20% hypothetical, reloaded state, a separate case, cancellation and a reopened store have direct assertions. Browser tests perform a process restart. Correct field selection is a proxy for clarification quality. The call reference permits bounded retries and the implemented coding step. It does not prove the smallest possible plan. The older ten-run suite independently passed its assertions including three financial splits and five payer orders. The two suites overlap.

No Gemini charges, tokens or latency were measured. External calls were disabled or replaced with explicit failures. Model cost cannot be extrapolated. Live supervisor planning, follow-up topic selection, intent extraction, vision proposals and evidence selection are opt-in. After explicit spending authorization and local configuration only, run `python -m tests.live_gemini --authorize-live-synthetic intent vision select_policy_evidence plan follow_up`. The check uses synthetic cases, zero retries, one request per distinct task and stops on provider failure. See [provider setup](INTELLIGENCE.md). These checks cannot submit a claim.

## Performance notes

Observations on one Windows workstation with concurrent test activity. No service-level target or significance claim. The baseline index used a cold embedding call of 2.66 s and 30 repeated embeddings averaged 9.08 ms. Creating an edition in an isolated process took 1.95 s including loading the model. Indexing after model initialization took 126 ms. A repeated identical search over 30 calls fell from 15.322 ms to 3.070 ms using a 32-entry vector cache keyed by edition, model and exact question digest. Every hit still reads and verifies the source. A dated invoice that previously looked up both plans twice now waits for missing service details, reducing four reads to two. No ledger or live completion cache was added.

The ten-run baseline averaged 255.4 ms versus 166.3 ms on rerun. The larger graph evaluation varied from 204 to 1,050 ms under load. The read-only server took 10.57 s from process launch to first health response during parallel tests. The fixed household took 700 ms on first request and 4.32 ms on reuse. The workspace process peaked at about 299 MiB working set in the observed run, excluding child processes and browser. Production JS was 299.66 kB, 94.22 kB gzip, CSS 19.26 kB, 5.71 kB gzip. Baseline JS was 297.99 kB, 93.73 kB gzip. Rotated OCR is the slowest measured input path. Its retry recovers evidence and remains enabled.
