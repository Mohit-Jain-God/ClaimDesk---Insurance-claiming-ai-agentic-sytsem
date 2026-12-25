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
