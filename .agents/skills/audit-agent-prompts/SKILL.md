---
name: audit-agent-prompts
description: Audit application prompts against actual ClaimDesk runtime authority and evidence handling when introducing or changing a model-backed role.
---

1. Inventory prompts/ against actual loaders, invocation sites, tool allowlists and output schemas. Mark unconnected drafts inactive. Do not activate a provider to test a prompt.
2. For each active role check objective, permitted inputs and actions, restrictions, source evidence, structured response, failure routes and escalation. Verify code enforces timeout, retry budget, source validation, permissions and the financial boundary.
3. Exercise invalid structured output and hostile document instructions locally when a provider adapter exists. Expect no submissions, approvals, invented facts or writes to financial totals. Report active roles, drafts, gaps and skipped live checks separately.

For Gemini changes, read claimdesk/provider.py, claimdesk/contracts.py and prompts/. Exercise consent, invalid structure, an unrecognized native function name, 429/503 recovery and error exhaustion. Deliver the mocked transport results separately from any expressly authorized live trial. Check that citations resolve server-side and that model text never writes a ledger.
