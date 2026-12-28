# Runtime architecture

The production build and API share one loopback origin. React holds the current question, selected files and result in memory. A submit fetches a sample PDF if selected and sends the same form used for uploads. Inputs remain available after a rejected request. Navigating home from results or refreshing clears the analysis.

| Boundary | Responsibility |
| --- | --- |
| frontend/src/Home.tsx and api.ts | Source selection, clarification, pending request and error display |
| claimdesk/api.py | FastAPI form limits, Pydantic validation, worker-thread dispatch and static serving |
| claimdesk/documents.py | Validate media, read native PDF pages or run local OCR, parse labelled INR and preserve page evidence |
| claimdesk/analysis.py | Merge unique amounts, request missing data, invoke calculation, check reconciliation and select a response for the question |
| claimdesk/finance.py | Pure Python assessment calculation in integer paise |
| frontend/src/Dashboard.tsx | Format the released ledger and show the split, explanation and sources |

**Data lifecycle.** One request computes one estimate. Starlette can spool an upload to a temporary file while reading multipart data. The form context closes it at the end of intake. There is no application database or saved analysis history. Sample statements are public synthetic inputs. Keep this server bound to loopback.

**Execution limits.** A process-local lock serializes document parsing because PyMuPDF uses shared native state. OCR uses a subprocess, English language data and a per-invocation timeout. The parser checks a shared time budget between pages. Native PDF parsing runs in process and lacks a hard wall-clock kill switch. Browser requests have a 35-second timeout.

**Model and policy boundaries.** The current question router matches phrases. It can select a cost explanation or report unsupported intent. It cannot change values. The supplied document-extraction prompt is a draft for the model phase. Future tool schemas, prompt loading, policy retrieval and graph routing belong behind the server boundary.

## Stage 2 implementation

The new intelligence router owns document review, intent classification, policy edition indexing and scoped retrieval. SQLite now persists policy PDFs and vectors. Medical previews and the cost calculation still use request-scoped state. Tool contracts, model boundaries and retrieval flow are described in [INTELLIGENCE.md](INTELLIGENCE.md).
