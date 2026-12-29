---
name: review-claim-change
description: Review a claims MVP code change for financial errors, test leakage, unsupported evidence and workflow regressions. Use for review only.
---

Perform a read-only review of the requested change. Start with the relevant specification and project rules. Inspect staged, unstaged and new files. If a branch comparison is requested, use the stated base. Never discard edits.

If Git metadata is absent, report that limitation and inspect the requested files directly. Use docs/PROGRESS.md to identify implemented paths. For entry changes check the initial request log, transitions between samples and uploads, whether failed requests leave results visible, and whether starting over clears previous inputs.

1. Establish what changed and which claim paths are affected. Separate assignment rules from insurer-specific assumptions.
2. For money logic, calculate an independent example by hand. Try an exact boundary and a case where the secondary normal benefit is below the balance. Check amount units and reconciliation.
3. Check for reads of expected answers, matching on identities or filenames, silent API fallback, missing citation evidence, unbounded retries and output after an unresolved conflict. Apply only checks relevant to this milestone.
4. Run available local tests without updating snapshots or using live credentials. State which checks could not run. A passing test suite alone does not prove the result.
5. Lead with concrete findings in severity order. Include file and line, triggering input, observed or predicted result, expected result and a regression test. Distinguish observed failures from hypotheses. If none, say so and identify any untested behavior.

## Reliability check

Review a pending cashless case, a refusal and a hypothetical refusal separately. Check that requests for a reason do not create a second decision. Test a changed amount and a reversed document conflict. Inspect officer evidence before posting and distinguish in-app replies from authorizations.
