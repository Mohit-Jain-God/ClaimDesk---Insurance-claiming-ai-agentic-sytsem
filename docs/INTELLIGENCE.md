# Stage 2 local workspace

See [the records workspace](RECORDS.md) for current Gemini configuration, the policy explanation workflow and the three public policy editions. The instructions below describe the historical teaching workspace and its separate index. The shared policy-answer endpoint now uses the structured `explain_policy` prompt. The earlier `select_policy_evidence` tool is retained for the standalone harness.

Open **Open document & policy workspace** from the ClaimDesk home page. Documents displays extracted fields, record types, validation issues, source pages and OCR attempts. Question shows intent, literal mentions and missing inputs. Policies searches one indexed edition and links to the stored PDF at the cited page. Indexing retains the selected policy locally. Medical document previews are request-scoped.

## Install and run

Use the Phase 1 environment and install the updated requirements. The explicit model setup step downloads public MiniLM weights. The inference path then uses the local cache. No patient record or policy is sent during setup.

```powershell
. .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m samples.setup_embeddings
python -m samples.policy_demo
npm --prefix frontend ci
npm --prefix frontend run build
python -m uvicorn claimdesk.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

Use the repo root as the working directory. Serve on loopback. The ignored local-output directory holds model files, test screenshots and the SQLite index including the original policy PDFs. Frontend assets are bundled locally. The added runtime packages support local ONNX embeddings, tokenization, model download and NumPy vector operations.

## Processing and permissions

### Optional live Gemini setup

Use the root `.env` only on the server. Start with the placeholders in `.env.example` if you are setting up a new checkout. Set `GEMINI_API_KEY`, `GEMINI_MODEL=gemini-3.1-flash-lite` and `CLAIMDESK_LIVE=1`. Keep default installations local with `CLAIMDESK_LIVE=0`. The pinned python-dotenv package supports Uvicorn's explicit file option. Normal startup leaves the file unread.

```powershell
python -m uvicorn claimdesk.api:app --host 127.0.0.1 --port 8000 --no-access-log --env-file .env
```

Check `GET /api/intelligence/status` for `live_configured`. This reports configuration only. Select the consent checkbox after providing the synthetic inputs in the document and policy workspace. Results show the processing mode. The estimator runs deterministic Python locally. OCR subprocesses receive an environment with the Gemini and Google API key variables removed.

When authorized to send synthetic inputs and incur usage, the optional command below sends up to three explicit requests without retries. It reads only the root configuration, constructs a synthetic PDF and indexes a fictional policy in a temporary database. It never selects a customer's policy. Ordinary pytest runs exclude this script.

```powershell
python -m tests.live_gemini --authorize-live-synthetic intent vision select_policy_evidence
```

The live harness checks relationships and amounts against the exact question, PDF fields against local page evidence, and the model's function argument against a retrieved clause. The application enforces the vision output limit of 100 fields in Pydantic. Only the server assigns the extraction method and normalizes money. The live model must support text and PDF inputs, structured responses and function calls. See [Gemini 3.1 Flash-Lite capabilities](https://ai.google.dev/gemini-api/docs/models/gemini-3.1-flash-lite).

**Local intake.** Native PDF reading and local OCR share the Phase 1 file safeguards. The preview recognizes labelled fields, aligned columns, stacked labels and pipe-delimited line items. Tesseract reads images and image-only PDF pages. An image with no recognized fields gets a bounded thresholding retry, with a clockwise rotation on tall images. ISO dates and integer-paise totals are checked. An explicit unsupported currency prevents normalization. Identity, laterality, invoice duplicates and repeated page text can trigger review. Unknown terms, OCR errors and unmatched layouts require inspection. Totals in preview never write to the assessment ledger.

**Coding.** Quoted codes remain documented facts. An operator may configure CLAIMDESK_CODE_REFERENCE with a permitted local JSON array containing term, code, system, source and version for each entry. An exact procedure match produces a review-only suggestion with its source page. When no operator file is configured, two narrow [physiotherapy reference patterns](HOUSEHOLD_DEMO.md#review-only-code-references) are available. No licensed coding database ships with the project.

**Live requests.** Default operation requires no key. Set CLAIMDESK_LIVE=1, GEMINI_API_KEY and GEMINI_MODEL in the server environment only when external processing is authorized. Choose an available model with structured output, vision and function calling for the intended task. The example environment file lists optional temperature, token, timeout and retry settings. The UI requests consent for each transmission. Avoid exposing the loopback service through proxies. The adapter uses HTTPX against the Gemini generateContent endpoint. Pydantic checks model outputs, a deadline covers retries and backoff, and permanent errors surface immediately. The client can cancel an awaiting coroutine. Reaching the browser timeout does not guarantee cancellation or reversal of provider billing. Structured results are shown at completion. Raw model payloads and secrets are excluded from traces. See [Gemini generation](https://ai.google.dev/api/generate-content), [structured output](https://ai.google.dev/gemini-api/docs/structured-output) and [model selection](https://ai.google.dev/gemini-api/docs/models).

**Prompts and tools.** provider.py binds five task names to version-controlled instructions. Intent returns literal mentions and objectives. Vision proposals must match an observed page and value before appearing as suggestions. Vision-only facts that OCR cannot corroborate require review. Policy function calling accepts only indices into the retrieved set. A model cannot specify a new URL, execute a command, authorize a claim or set arithmetic. The case supervisor also supports a constrained plan and a follow-up topic classifier. With separate spending authorization, append `plan follow_up` to the command above for up to two additional synthetic requests. See [Stage 5 verification](STAGE_5_EVALUATION.md). The typed graph tool registry lives in capabilities.py.

**Retrieval.** Each SQLite edition ID incorporates the source digest, metadata and embedding model name. Reindexing identical bytes and metadata is idempotent. Updates create independently selectable editions. SQLite stores exact page excerpts, numbered clause labels, original PDF bytes and 384-dimensional MiniLM vectors. Queries filter by edition before computing cosine similarity and BM25 scores and applying reciprocal rank fusion. Evidence admission also checks lexical overlap and a minimum vector score. Quotes come directly from stored passages. Local answers are extractive. Optional Gemini function calling selects relevant evidence, with bounds checks before any citation can be displayed. Page-spanning exceptions, dense tables and individual schedule interpretation require human review.

## Policy provenance

The sample builder is the source of the fictional Learning Plan wording. Each uploaded edition receives the uploaded profile. For an operator-verified public edition, check issuer identity, publication/version, exact product identifier, permission to process and SHA-256 before indexing. Use `python -m samples.index_public --help` for the local file and metadata arguments. All original PDF bytes stay in the ignored index.

The issuer downloads page linked the supplied PRUHealth prospectus. The inspected PDF had 79 pages, title PRUHealth_Prospectus_02-12-26 and SHA-256 6dfaf33db8a4f2d752af6e57da769fe2b91ee973d4a7e5064b02f4a3cfae049a. Its first-page extracted text includes both PRUHLIP27035V012627 and PRUHLIP27036V012627. Product/version reconciliation is open. The verified-public index contains no Prudential edition. The claims process page is contextual material only. [Issuer downloads](https://prudentialhealth.in/downloads) · [Claims process](https://prudentialhealth.in/how-to-claim)

## Evaluate

Run the regular backend and browser suites from README.md. Use `python -m pytest -qs tests/measure_stage2.py` to measure top-three clause retrieval, exact source-page matches and warm search latency. Tests use hand-specified expected values under tests/. The corpus uses generated synthetic records and degrades rendered images for OCR tests. Results measure these fixtures only. Independent external annotation, clinical validation and live provider evaluation remain outstanding.
