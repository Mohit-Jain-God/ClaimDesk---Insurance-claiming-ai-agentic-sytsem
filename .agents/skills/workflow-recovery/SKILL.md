---
name: workflow-recovery
description: Verify ClaimDesk checkpoint persistence, clarification controls and recovery from interrupted cases.
---

Read docs/HUMAN_IN_THE_LOOP.md and docs/VALIDATION_RULES.md with cases.py and workflow.py. Use temporary SQLite storage for tests. Preserve the original evidence and invalidate candidates before resuming a correction. Never replay an external model call to recover a crashed job.

Run python -m pytest -q tests/test_case_guards.py tests/test_orchestration.py. With the local app serving the frontend build run npm --prefix frontend test -- coordination.spec.ts. Exercise stale revisions, a missing schedule across restart, a dropped conflicting report and an exhausted retry budget. Report both statuses, revision, operation counts and evidence of withheld outputs. Include viewport and execution mode.
