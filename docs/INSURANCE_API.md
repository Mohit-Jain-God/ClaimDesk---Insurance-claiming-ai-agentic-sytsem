# Fictional insurance API · campus-v1

All terms here are invented for this demonstration. They have no legal or insurer-specific authority. docs/assessment.md supplies only the lesser-of calculation. The Stage 3 campus assignment supplies employee priority. No verified real-product schedule is bundled.

Under /mock/cedar or /mock/harbour use GET /members/{id}, /members/{id}/claims, /policies/{provider}-{id}, the same policy path followed by /benefits or /balances, and POST /coverage/verify. For example, send {"member_id":"M103","treatment":"MRI","service_date":"2026-06-01"}. All monetary fields use integer paise. The graph and routes share the same deterministic provider service, avoiding HTTP loopback during coordination. These are immutable synthetic seeds. Estimates never mutate a balance.

```mermaid
flowchart LR
  M[Member and treatment] --> C[Cedar]
  M --> H[Harbour]
  C --> V[Check both schedules and identities]
  H --> V
  V -->|valid campus roles| P[Employee first]
  V -->|incomplete or inconsistent| R[Hold]
  P --> S[Dependent second]
```

## Synthetic clauses

The records workspace uses a separate, explicit **Try sample plans** switch. The simulated enrolment covers one fictional person under one selected relationship or an M1 pair. A single selection uses B1 and B2 once with no secondary payment. Both paths use T1 and require a supplied or documented date. Both assume active enrolment for the sample year and the standard initial balances. The graph and `POST /api/records/simulation/coverage` share the same adapter. No member history is consulted or changed. See `tests/test_guided.py`.

- M1 requires one employee and one dependent relationship for the same member with distinct issuers. Each member is a separate benefit unit. One bill per member in each estimate. No family pool.
- T1 uses a 2026 plan year with a 30-day initial wait through January 30. The demo service date defaults to June 1. A supplied procedure date, admission or invoice date can establish the date in the absence of a user entry. Cosmetic services are excluded. Supported treatments are MRI, ACL reconstruction, physiotherapy, knee surgery, hip replacement and cataract surgery. Other terms require review. For draft preparation supply evidence of the patient, treatment and clinical findings or diagnosis.
- B1 defines independent annual and visit terms in INR. Cedar has 300,000 cover, 5,000 deductible, 1,000 copay, 10% coinsurance and 50,000 out-of-pocket cap with 1,000 already consumed. Harbour has 400,000 cover, 10,000 deductible, 500 copay, 20% coinsurance and no such cap. Each starts with 20,000 paid and 1,000 deductible consumed, except exhausted benefits.
- B2 caps physiotherapy at 18,000 per plan for the demo visit. Other listed treatments use plan limits. See [calculation sequence](COB_CALCULATIONS.md).

M101 and M102 form the household. M103 and M104 have opposite employee roles. M105 is inactive, M106 expired, M107 exhausted on the primary, M108 requires Cedar schedule S108 and M109 has contradictory roles. M110 times out, M111 is unavailable and M112 supplies malformed data. An unknown ID is a lookup failure. A missing schedule returns HTTP 409. Failures do not mean zero coverage.

Verification lives in tests/test_orchestration.py, tests/test_case_guards.py and tests/test_coordination.py.
