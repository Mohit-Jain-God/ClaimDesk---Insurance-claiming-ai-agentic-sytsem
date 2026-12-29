# How an amount reaches the screen

1. **Input**. [INR normalization](../claimdesk/money.py) validates grouping, scales, precision and descending components. A labelled bill amount must agree with the typed cost and document. One treatment cannot justify a mixed expense. Source excerpts survive corrections. Unknown, negative, contradictory or misaligned amounts need clarification.
2. **Calculation**. The [campus schedule](INSURANCE_API.md) is a synthetic employee-first profile. Standalone benefits apply remaining deductible, fixed copay, coinsurance, out-of-pocket relief and limits. The second payment cannot exceed either its normal benefit or the eligible remainder. The [independent verifier](../claimdesk/benefits.py) checks the ledger separately.
3. **Presentation**. The guided response supplies the verified split, speech text and draft amounts. The browser formats paise. The standalone settlement check has its own verified-input result and produces no approval, benefit estimate or letter.

## Profiles and limits

| Inputs | Supported behavior |
|---|---|
| Campus simulation | Apply the documented synthetic order and balances. Display a simulated result. |
| Verified contract | A public clause can identify a possible choice of insurer. The repository has no authenticated, member-specific contract allowing an automatic order comparison. Confirm the order separately. |
| Personal statement | Use a confirmed primary payment and a standalone secondary benefit for an estimate, or use the sum of actual posted payments for a reconciled hospital balance. Never combine the two paths. |
| Incomplete or contradictory | Withhold affected figures. A schedule, initial approval or aggregate receipt is insufficient to infer an insurer payment. |

For a net bill of ₹2,00,000 and eligible amount of ₹1,95,000, ₹5,000 falls outside eligibility. If insurers paid ₹1,70,000, ₹25,000 of eligible expenses remains unexplained. The patient share is ₹30,000. After ₹20,000 paid by the patient, ₹10,000 remains. A ₹15,000 request differs by ₹5,000. Overpayment is a possible refund to verify. No deductible can be inferred from this difference.

[Regression cases](../tests/test_reliability.py) · [Reference cases](../tests/test_coordination.py) · [Original assessment](assessment.md)

## When both orders are allowed

Under Statement calculator, open the payer-order comparison only with two written estimates for the same expense and confirmation that both orders are permitted. Record each reference and each quoted payment after coordination. The server compares the two remaining amounts without reapplying a benefit formula. For example, on ₹1,00,000 a pair of ₹60,000 and ₹25,000.25 leaves ₹14,999.75. A different written pair of ₹51,000 and ₹37,000 leaves ₹12,000. The second quote leaves less under those inputs. Ties are explicit. This comparison cannot decide contract applicability or verify the quoted terms. Never use it to override the campus order, predict an unknown secondary payment or promise a minimum.
