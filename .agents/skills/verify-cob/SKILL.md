---
name: verify-cob
description: Verify ClaimDesk assessment calculations, units and boundary behavior when changing the financial engine or mapping its results.
---

1. Read docs/assessment.md. Establish units and which terms have already been applied upstream. Keep insurer-specific assumptions separate.
2. Run `python -m pytest -q tests/test_finance.py` and the API tests. Independently choose a different bill in paise. Check secondary normal one paise below, equal to and above the remaining balance.
3. Expect exact conservation, zero or positive patient share, secondary capped at both bounds and no reapplication of plan terms. Reject invalid types and out-of-range amounts. Compare the displayed INR with the response. Report the smallest failing input and preserve the supplied fixture.

4. For Stage 3 read docs/COB_CALCULATIONS.md and docs/INSURANCE_API.md. Run python -m pytest -q tests/test_coordination.py tests/test_orchestration.py. Recalculate a fresh bill independently. Reverse the employee relationship, exhaust a plan and corrupt a candidate. Record gross, both normal benefits, applied shares, adjustments, patient liability and whether invalid output was withheld.

## Reliability check

Check scale, role and complete literal span before applying any INR amount. Reconcile a deposit and a separately posted insurer credit with finance.reconcile_statement. Verify an authorization is never subtracted as a credit. Run tests/test_reliability.py and tests/test_coordination.py.
