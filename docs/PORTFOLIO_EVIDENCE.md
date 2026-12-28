# Portfolio evidence

ClaimDesk is an independently developed educational prototype. Every patient, plan and payout used for the demonstration is fictional. No business outcome, claim approval, employer relationship or production adoption was measured.

| Claim | Reproducible evidence |
|---|---|
| Seven logical roles in one process | [Graph](../claimdesk/workflow.py), [role boundaries](AGENT_ARCHITECTURE.md), [case store](../claimdesk/cases.py). FastAPI serves React, LangGraph checkpoints use SQLite. |
| Multimodal intake | [Document pipeline](../claimdesk/intake.py) accepts PDF, PNG and JPEG. The measured set includes hospital, physiotherapy and itemized bills, surgical estimates, MRI and diagnostic reports and membership cards. Labels also exist for policy, settlement, discharge and prescription records outside that set. |
| Financial confidence | [Properties](../tests/test_properties.py), [reference verifier](../claimdesk/benefits.py) and [household arithmetic](STAGE_5_EVALUATION.md). Seven hand examples and 1,200 generated combinations. |
| Recovery | Missing schedule, corrected document pair and transient bad ledger succeeded 3/3. Persistent failure withheld release. [Browser recording](assets/offline-walkthrough.webm) shows actual offline correction and download. |
| Evaluation | 268 Python tests and 28 Chrome tests passed in each Windows environment. Two duplicate mobile runs skipped. [Measurement report](STAGE_5_EVALUATION.md) separates the additional graph, document and wording checks. |
| Performance | 204 ms mean per measured graph revision in the final combined run. Repeated identical retrieval went from 15.322 to 3.070 ms locally. Load affected timings. This is a workstation comparison. |
| Deliverables | [Dashboard](assets/financial-dashboard.png), [Sankey](assets/sankey-breakdown.png), [drafts, ledger and audio](assets/outputs). Voice playback tested in English, Hindi and Marathi. |
| Boundaries | No live Gemini quality score, real insurance API, verified product, public deployment or multi-user authentication. No independent clinical annotation. |

## Four resume bullets

- Built a seven-role LangGraph and FastAPI workflow for simulated insurance coordination, matching expected routes in 31 synthetic scenarios and withholding output in all 22 expected holds.
- Implemented PDF and Tesseract intake with page evidence, extracting all 22 labelled totals exactly across a 32-document synthetic benchmark.
- Combined MiniLM vectors and lexical retrieval over versioned policy PDFs, finding 30 of 30 target clauses in the top three and verifying 41 citations against original pages.
- Developed an integer-paise benefits engine with independent Decimal reconciliation and tested 1,200 generated contracts, seven hand-calculated examples and a React dashboard with downloadable drafts.
