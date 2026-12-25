---
name: ai-evaluation
description: Measure ClaimDesk provider, intent, extraction and retrieval regressions on synthetic cases.
---

Use docs/TEST_PLAN.md and the Stage 2 handoff. Freeze expected answers under tests/ before changes. Run local OCR and embeddings independently of transport mocks. Compare exact paise, patient conflicts, abstention, citation page/text and latency. Include the denominator, execution mode, failures and untested distributions. Deliver reproducible commands and sample counts. Never use mock token usage to report live model accuracy.
