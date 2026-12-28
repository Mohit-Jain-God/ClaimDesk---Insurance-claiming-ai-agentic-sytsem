---
name: agent-orchestration
description: Implement or review ClaimDesk supervisor decisions, capability boundaries and conditional LangGraph transitions.
---

Read docs/AGENT_ARCHITECTURE.md, WORKFLOW_STATE.md and TOOL_REGISTRY.md under docs. Compare the request with planning.py and the graph before changing an edge. Preserve independent writes in parallel branches. Keep money and release decisions deterministic. Limit model actions to validated capabilities.

Run python -m pytest -q tests/test_orchestration.py tests/test_case_guards.py and python -m pytest -q -s tests/measure_stage3.py. Exercise a new member, a document-only request and a denied action. Report actual task sets, failure categories, retry counts, mode and whether any invalid result escaped. Never include credentials or source records.
