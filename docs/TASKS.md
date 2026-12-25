# Development backlog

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
