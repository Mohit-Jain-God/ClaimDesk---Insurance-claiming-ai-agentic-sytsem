---
name: ai-evaluation
description: Measure ClaimDesk provider, intent, extraction and retrieval regressions on synthetic cases.
---

Use docs/TEST_PLAN.md and the Stage 2 handoff. Freeze expected answers under tests/ before changes. Run local OCR and embeddings independently of transport mocks. Compare exact paise, patient conflicts, abstention, citation page/text and latency. Include the denominator, execution mode, failures and untested distributions. Deliver reproducible commands and sample counts. Never use mock token usage to report live model accuracy.

For supervisor or coverage changes read docs/EVALUATION.md. Run python -m pytest -q -s tests/measure_stage3.py and compare each required tool set and final status. Report false releases and unnecessary holds separately. Check weak retrieval, timeout and correction cases with tests/test_case_guards.py. Treat a missing sample or unavailable model as unmeasured.

For conversations run tests/test_workspace.py. Follow a household clarification with an implicit patient reference. Compare event counts before and after ledger reuse. Attempt a stale turn, restart, switch members and restore a scenario. Check for accidental disclosure after corrections. Never enable external inference for the ordinary suite.

## Reliability check

Run python -m pytest -qs tests/measure_reliability.py after indexing the pinned public editions. Check local-output/reliability-results.json for every failed metric even when pytest succeeds. Report the development and holdout sets separately. A correct hold and complete extraction are different scores.
