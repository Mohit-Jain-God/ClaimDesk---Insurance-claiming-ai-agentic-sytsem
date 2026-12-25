# Reproducible cost estimates

Use [campus-v1](INSURANCE_API.md) M1, T1, B1 and B2 only for this simulation. The verified and unknown profiles hold because the repository has no reviewed product-specific priority and cost-sharing contract. Indexed PDF wording can be retrieved and cited separately. It does not grant individual coverage or a choice of payer order. A real product permitting a choice would need its own verified rule, version, clause, tests and scenario comparison before use.

```mermaid
flowchart TD
  B[Gross less adjustments and noncovered amounts] --> E[Eligible]
  E --> P[Primary standalone]
  E --> S[Secondary standalone]
  P --> R[Eligible less primary]
  R --> L[Smaller of remaining and secondary normal]
  S --> L
  L --> V[Add uncovered patient items and reconcile independently]
```

Each plan starts with the full eligible expense. Subtract the remaining deductible, then fixed copay, each capped at the current expense. Apply basis-point coinsurance to the rest. Round once to nearest paise with halves rounded up. Relieve cost sharing above any remaining OOP allowance, then cap benefits by remaining cover and treatment sublimit. These hard limits can leave additional liability. Do not count a hospital advance as a benefit.

Primary pays its normal benefit. The [assessment rule](assessment.md) caps secondary payment by both its independent normal benefit and the unpaid eligible balance. Patient share includes eligible residue, exclusions and non-payable charges. Check gross equals both payments plus patient share plus adjustments. The verifier independently derives each intermediate value with Decimal and checks both roles, source terms and the equation.

## Worked examples in INR

Priya has a 30,000 physiotherapy bill. Cedar leaves 25,000 after a 4,000 deductible and 1,000 copay. After 2,500 coinsurance its 22,500 benefit is capped at 18,000. Harbour independently starts at 30,000 and deducts 9,000 and 500, then applies 20% to 20,500. Its normal 16,400 is limited to the outstanding 12,000. Patient share is zero.

Aarav has a 450,000 ACL reconstruction estimate. Harbour has the employee relationship. Its base is 440,500 after 9,000 and 500. Coinsurance is 88,100, leaving 352,400. Cedar's standalone is capped by 280,000 remaining cover. Cedar pays only 97,600. The two bills together reconcile to 480,000. No code branches on these names or this total.

For a 900,000 eligible MRI estimate with Cedar first, the remaining limits bind at 280,000 and 380,000. Patient share is 240,000. This case exercises a secondary normal benefit below the remaining 620,000.
