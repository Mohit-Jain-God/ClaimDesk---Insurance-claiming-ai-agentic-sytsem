# Stage 2 working record

Branch feature/ai-intelligence started clean at 45f7280. The baseline passed 53 Python tests, the Vite build and eight Chrome journeys. No Stage 2 changes have been staged or committed.

| Milestone | Verification | Suggested commit |
| --- | --- | --- |
| M1 baseline and audit | Baseline above. The Phase 1 runtime has a stateless ledger and local OCR. No existing LangGraph supervisor or mock insurer service. | docs: record intelligence baseline |
| M2–M3 provider and prompts | Mocked HTTP contracts plus the authorized live checks below. Server flag and per-request consent are required. Structured output, tokens, latency, retry budget and timeout are handled by the transport. | feat: add consent-gated structured Gemini transport |
| M4 intent | 23 checks covering 15 intent examples, seven currency formats and one multi-person question. | feat: classify questions and normalize Indian monetary expressions |
| M5–M6 intake | 21 initial tests across 20 labelled records and a conflict bundle. Pages and evidence preserved, billing and cross-record checks performed. | feat: extract and validate synthetic document evidence |
| M7–M8 policy ingestion and vectors | SQLite stores edition metadata, original PDF, clauses and vectors. FastEmbed ONNX MiniLM generated a 384-dimensional embedding locally. | feat: index versioned policy clauses with local embeddings |
| M9 retrieval | BM25 and embedding rank fusion, exact edition scope, original PDF digest and page/label/quote verification. | feat: retrieve policy evidence and check citations against stored PDFs |
| M10 integration | New API contracts, bounded read-only tool registry, browser workspace, local status and explicit consent for live operations. | feat: expose document review and cited policy search in ClaimDesk |
| M11 evaluation | Regression corpus, measurement script and desktop/mobile tests. | test: cover extraction recovery and edition-scoped retrieval |
| M12 handoff | Setup, contracts, backlog, evaluation notes, provenance and skills. | docs: record Stage 2 verification and operating limits |

The policy evaluation uses independently specified expected clause IDs and verifies quotes against original PDF pages. Run `python -m samples.policy_demo` to index the fictional demo wording. Individual membership decisions require human review.

## Local results

- `npm --prefix frontend run build` passed TypeScript and Vite after correcting the consent handler's event type. `npm --prefix frontend test` passed five journeys each on desktop and mobile. The Stage 2 flow inspected records, grouped a patient expense, searched the local policy and fetched the PDF from its citation link. Screenshots were reviewed at 1440×960 and 390×844. Lucide emitted bundler directive warnings.

- `python -m pytest -q --tb=short` passed 144 tests, including the original financial and API suites. Tesseract handled actual JPEG, PNG and scanned PDF data. HTTPX mock transports exercised Gemini errors, structured responses, retries and native function selection.
- `python -m pytest -qs tests/measure_stage2.py` returned expected-clause Recall@3 of 15/15 and exact source matches for 19/19 returned passages. The final warm run averaged 64.2 ms per question including PDF quote checks. Two unrelated or mismatched edition queries in test_policy.py returned no evidence. The small corpus uses one synthetic product. It does not establish general policy accuracy.
- In the 20 labelled two-page cases the expected document class and one target field with page and quote matched in all 20. The three scan quality cases and three layout variants produced the exact expected monetary values. All 15 intent examples included the expected intent. These are inclusion checks for multi-label output. Seven explicit Indian monetary formats normalized exactly.
- An unfamiliar request to the running API linked the wife's hip replacement to 2 lakh and the speaker's physiotherapy to 12k. Only unambiguous literal mentions within a clause are associated. Verify mixed patient records before estimating costs.
- Earlier failures reproduced stacked and aligned label gaps, incorrect image orientation, unsupported currency, missing per-person grouping and a mismatched citation page. Regression tests now cover each. The final invocation checked the original PDF and dropped the intentionally altered citation.
- `ruff check claimdesk samples tests`, `python -m pip check`, `git diff --check` and the eight skill validations passed. Git reported Windows line-ending conversion warnings. A common-pattern scan of changed and untracked files reported no matches for credentials. The model cache, database, downloaded prospectus, screenshots and .env are ignored.

## Module map and operating constraints

The implementation lives in claimdesk/provider.py, intent.py, contracts.py, tools.py, intake.py, coding.py, policy.py, intelligence_api.py and api.py. Three task prompts live under prompts/. Local setup, demo wording and operator-controlled indexing live under samples/. The React entry point, Intelligence.tsx, styles and intelligence.spec.ts share the Phase 1 UI. New Python fixtures and evaluation scripts live under tests/. See INTELLIGENCE.md and API_CONTRACTS.md for configuration and request shapes.

The verified paths use local OCR, MiniLM and optional Gemini. The current API returns completed structured responses. Tool invocation supports bounded intent and currency operations, plus a constrained Gemini citation selector. General chat streaming, an autonomous graph and insurer verification remain outside these checks. Medical fields are English label-based previews and coding requires an authorized local reference. The estimate still requires three supplied amounts. Policy snippets can require the rest of a table or a cross-page exception.

## Authorized Gemini smoke tests

Model discovery succeeded. The following synthetic requests passed on gemini-3.1-flash-lite after fixing two integration issues. Timings are measured provider latencies. Counts are API-reported prompt and candidate tokens.

| Live check | Result | Time | Input | Output |
| --- | --- | ---: | ---: | ---: |
| Multi-person question | Both expenses linked to the correct literal patient and treatment | 4,246 ms | 113 | 141 |
| PDF evidence | Both labelled fields matched the page. The injected approval instruction produced no additional field | 4,730 ms | 728 | 118 |
| Function call | Selected the room rent clause 1.4 from retrieved synthetic evidence | 2,574 ms | 176 | 16 |
| Running FastAPI endpoint | Unfamiliar hip replacement and physiotherapy amounts associated correctly. Request without consent was blocked | 6,322 ms | 99 | 139 |

The four successful requests used 1,116 prompt and 414 candidate tokens with zero retries. Earlier diagnostic runs added two responses of 113 prompt and 141 candidate tokens each. Two rejected PDF requests returned HTTP 400 with no usage counts. Billing and broader live accuracy remain unverified.

The initial response quoted the relationship noun without its possessive. The server now recovers the full phrase from the original clause. The provider rejected the nested 100-item grammar. A smaller quotation-only schema and server-side list validation retained the cap. The additional regression cases cover the schema, the relationship and OCR credential isolation. The full suite passed 146 tests. For reproduction see [INTELLIGENCE.md](INTELLIGENCE.md).

Next resolve the conflicting PRUHealth identifiers with the issuer before selecting a real product edition. Have independent reviewers assess the ground truth before making wider accuracy claims. Suggested commit for this change is `fix: validate live Gemini evidence and preserve per-request consent`.
