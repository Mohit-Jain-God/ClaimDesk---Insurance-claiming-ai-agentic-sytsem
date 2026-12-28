# Historical educational demo

The following sections describe the separate fictional fixture suite and historical verification. The standard launcher exposes a separate guided sample. The archived case workspace and saved cases require the [isolated setup](BROWSER_TESTING.md). See [records verification](RECORDS.md#verify) for the current user workflow.

A local health insurance coordination assistant for fictional records. Upload a bill, ask what two plans could pay and inspect the evidence behind each rupee. A conflict stops the estimate until the user supplies a correction. The same validated ledger drives the dashboard, letters and spoken summary.

[Three-minute demo](DEMO_SCRIPT.md) · [Recorded offline walkthrough](assets/offline-walkthrough.webm) · [Sample report](assets/outputs/ClaimDesk-report.pdf) · [Engineering evidence](STAGE_5_EVALUATION.md)

![ClaimDesk showing a synthetic hip replacement estimate and both payments](assets/financial-dashboard.png)

## Try it in a minute

1. After [isolated setup](BROWSER_TESTING.md), open [the local workspace](http://127.0.0.1:8000/). Choose **Sen household** and select **Start new analysis**. See the [three source files, per-member drafts and payment breakdown](HOUSEHOLD_DEMO.md).
2. For a new case, upload [this invoice](../samples/interview/invoice.pdf) and ask “How much will I pay after both plans?” Open **Financial breakdown** to follow the money.
3. Use **Edit details** to submit the invoice and [conflicting report](../samples/interview/conflict.pdf). Replace the pair with the same invoice and [corrected report](../samples/interview/corrected.pdf). Resume and open **Generated outputs**.

| Expense | Employee plan | Dependent plan | Estimated patient share |
|---:|---:|---:|---:|
| ₹7,82,345.67 | ₹2,80,000 | ₹3,80,000 | ₹1,22,345.67 |

Both limits bind in this example. Each plan calculates its standalone benefit on the original eligible amount. The second payment is capped by the remaining eligible balance. In the household example, ₹30,000 of physiotherapy yields ₹18,000 from the first plan. The second plan's standalone ₹16,400 becomes ₹12,000 because that is all that remains. See the [financial audit](STAGE_5_EVALUATION.md#financial-verification) and [fictional schedules](INSURANCE_API.md).

[Document evidence](assets/document-intelligence.png) · [Activity trace](assets/agent-workflow.png) · [Flow diagram](assets/sankey-breakdown.png) · [Mobile layout](assets/mobile-dashboard.png) · [Recovery](assets/clarification-recovery.png) · [Spoken summary](assets/outputs/summary.wav)

## How it works

```mermaid
flowchart TD
    UI[React and TypeScript] --> API[FastAPI]
    API --> S[Supervisor]
    S --> D[Document extraction]
    S --> I[Insurance and policy evidence]
    D --> C[Medical code review]
    D --> I
    C --> V[Critic]
    I --> V
    V -->|Missing or conflicting| H[Human clarification]
    H -->|Resume SQLite checkpoint| S
    V -->|Cost request| B[COB calculator]
    B --> R[Independent reconciliation]
    R -->|Bounded repair| B
    R -->|Validated| O[Communication]
    V -->|Verified nonfinancial result| O
    O --> UI
```

Seven logical roles share a LangGraph workflow. The supervisor selects actions. Document intake preserves page evidence. Coding separates documented codes from review suggestions. Insurance retrieves scoped wording or simulated benefits. COB computes in integer paise. The critic checks evidence and independently verifies the ledger. Communication explains the result and prepares drafts.

A policy question can skip calculation. A dated invoice can supply missing membership details before the benefit calls. A follow-up can reuse an existing ledger. A what-if comparison runs its own calculation and can be discarded. Local routing is deterministic. Optional Gemini proposals require explicit configuration and consent. They cannot set financial totals or approve claims.

- **Documents** use PyMuPDF, Pillow and local Tesseract OCR. The workspace accepts labelled PDF, JPEG and PNG documents, up to three files, 5 MiB each and six pages combined.
- **Policy evidence** uses FastEmbed MiniLM, lexical scoring, exact vector search and reciprocal rank fusion within one versioned SQLite edition. A result links to its original PDF page. Individual entitlement still requires a schedule.
- **Outputs** include ReportLab PDFs, an interactive Sankey with an accessible table and offline English, Hindi and Marathi WAV summaries.

## Verification

In another terminal activate the same environment. Keep the current build running for browser tests.

```sh
python -m pytest -q
ruff check claimdesk samples tests
python -m pip check
python -m pytest -qs tests/measure_agents.py tests/measure_stage3.py tests/measure_retrieval.py tests/measure_documents.py
npm --prefix frontend test
```

| Local check | Observed result |
|---|---|
| Python and Chrome | 268 Python tests passed, 28 browser tests passed, two duplicate runs skipped |
| Generated contracts | 1,200 valid combinations, no invariant failures |
| Labelled records | 32/32 classified, 22/22 applicable exact totals, 16 images read by Tesseract |
| Synthetic wording | 30/30 targets in top three, 41/41 citations matched, 6/6 unsupported queries abstained |
| Graph | 31/31 expected outcomes and tool multisets, zero false releases in 22 hold scenarios |

These are small synthetic checks. Independent annotation, real-world accuracy and live Gemini quality remain unmeasured. See [methods, denominators and latency](STAGE_5_EVALUATION.md) and [browser verification](BROWSER_TESTING.md).

## Repository map

| Path | Purpose |
|---|---|
| [claimdesk](../claimdesk) | Python API, intake, workflow, verification, persistence and outputs |
| [frontend](../frontend) | React workspace and Chrome journeys |
| [prompts](../prompts) | Optional model instructions |
| [samples](../samples) | Synthetic inputs and index setup |
| [tests](../tests) | Independent expectations, fault injection and evaluation |
| [docs](../docs) | [API](API_CONTRACTS.md), [architecture](AGENT_ARCHITECTURE.md), [output details](OUTPUT_GENERATION.md) and [handoff](STAGE_5_HANDOFF.md) |

## Scope and privacy

Independent educational project. Use fictional data only. All insurers, benefit terms and estimates are simulated. No endorsement, approval, external submission or medical advice is implied. Full mode stores files, conversations and case history under local-output on a trusted single-user device. Anyone with access to that server can read history. Keep it on loopback.

For a fixed read-only example run `.\scripts\start.ps1 -Demo` or `CLAIMDESK_DEMO=1 sh scripts/start.sh`. The container defaults to this limited view. Review [security](SECURITY_REVIEW.md) and [deployment constraints](DEPLOYMENT.md) before any hosting decision. Docker and hosted CI have not been run here. Next priorities include independently reviewed, more varied documents, stronger relevance filtering and authentication before any shared writable use.
