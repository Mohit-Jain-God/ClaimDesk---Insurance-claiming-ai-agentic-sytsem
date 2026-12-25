# ClaimDesk

ClaimDesk estimates how two plans share one fictional medical bill. Start on the home page, choose a sample or upload a synthetic statement, ask about a contribution, and inspect the reconciled amounts and their source pages. Both benefits and payer order are supplied inputs in this phase. The application runs locally without model credentials.

## Run locally

Use Python 3.12, Node 22.12 or newer compatible with Vite 7, npm, and Tesseract with English language data for scans. From the project root in PowerShell run the following commands. Reuse the existing virtual environment if present.

```powershell
py -3.12 -m venv .venv
. .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
npm --prefix frontend ci
npm --prefix frontend run build
python -m uvicorn claimdesk.api:app --host 127.0.0.1 --port 8000 --no-access-log
```

Open [ClaimDesk on this device](http://127.0.0.1:8000/). Build before starting Uvicorn. For hot reload during UI development, run `npm --prefix frontend run dev` in a second terminal and use Vite's printed URL. It proxies API calls to port 8000.

Tesseract can be on PATH, in the standard Windows Program Files location, or specified with the environment variable `TESSERACT_CMD`. Set the variable in the server shell before launching. A missing OCR engine produces a visible error for scans. Text PDFs and manual entry work independently.

## Try the workflow

Choose **Day surgery** and select **Start new analysis**. Expand the calculation to see the secondary payment capped by the outstanding balance. Use **Back home** to clear the result. For an upload, open **File format** and download an example PDF. Enter a question such as “How much will I owe?” A sample selection alone does not run an analysis.

Supply each INR field once across all files and manual entries. Every submitted page must contain a recognized field. Ordinary hospital bills may omit eligibility and plan benefits. The app requests missing values and blocks conflicting, repeated or unreadable fields. Review scanned figures against the original.

## Verify

With the virtual environment active and the application running on port 8000, use a second terminal from the root.

```powershell
python -m pytest -q
ruff check claimdesk samples tests
python -m pip check
npm --prefix frontend test
```

Browser tests use installed Google Chrome and save synthetic screenshots under `local-output/`. Rebuild after frontend edits and restart Uvicorn after backend edits. To regenerate the input PDFs, run `python samples/build.py` before building.

See [the architecture](docs/architecture.md), [API contract](docs/API_CONTRACTS.md), [assessment rule](docs/assessment.md), [backlog](docs/TASKS.md) and [verification record](docs/PROGRESS.md).

## Stage 2 intelligence workspace

To make Gemini available, configure the ignored root `.env` as described in [the live setup guide](docs/INTELLIGENCE.md). Start the backend with `python -m uvicorn claimdesk.api:app --host 127.0.0.1 --port 8000 --no-access-log --env-file .env`. Select the authorization checkbox after entering the question or choosing the synthetic file. Each request defaults to local processing.

From the same Python environment, install the updated requirements, run `python -m samples.setup_embeddings` once to obtain the public model, then `python -m samples.policy_demo` to index the synthetic edition used in the browser tests. Build and serve the app as above. Choose **Open document & policy workspace** on the home page. See [intelligence setup, permissions and limitations](docs/INTELLIGENCE.md).

## Stage 3 coordination

Install the updated requirements and rebuild the frontend. Run one local Uvicorn worker. Open [Coordinate two plans](http://127.0.0.1:8000/#coordination) and try the household or missing-schedule example. All local campus calculations work without a Gemini key. Only fictional inputs are supported. See the [orchestration guide](docs/AGENT_ARCHITECTURE.md), [walkthrough](docs/HUMAN_IN_THE_LOOP.md) and [verification record](docs/STAGE_3_HANDOFF.md).
