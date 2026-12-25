# Assessment mode — first calculation

This is a narrowly scoped exercise derived from the campus rubric's lesser-of method. Examples are invented. No product-specific policy parameters are assumed.

## Inputs and outputs

All inputs are nonnegative integer paise. Reject negative values, floats, strings, booleans and primary payments above the eligible bill. Zero is valid. The caller already determined the payer order and both plans' normal benefits. Excluded charges and write-offs are outside this exercise.

- eligible_paise is the amount being coordinated.
- primary_paid_paise is the amount paid by the primary plan.
- secondary_normal_paise is the secondary plan's independently calculated normal benefit on the eligible bill. Its plan terms were applied upstream. It cannot exceed the eligible bill in this exercise. Reject values above it.
- Return secondary_paid_paise and patient_paise.

Balance = eligible amount minus primary payment.
Secondary payment = smaller of secondary normal benefit and balance.
Patient share = balance minus secondary payment.

Never apply another deductible or percentage to the leftover amount. Verify nonnegative outputs and exact reconciliation. This example demonstrates one calculation step. It does not establish real insurance eligibility or savings.

## Worked example

The eligible amount is ₹1,00,000. The primary pays ₹70,000. The secondary normal benefit is ₹50,000. Only ₹30,000 remains, so the secondary pays ₹30,000 and the patient owes ₹0. If its normal benefit falls to ₹20,000 the patient owes ₹10,000.

## Later assumptions to resolve

Document payer priority, policy dates, relationship, exclusions, sublimits, deductible consumption, coinsurance rounding and out-of-pocket caps before coding each new rule. Keep insurer-specific examples separate. Treat the ₹4,80,000 assessment total as a reconciliation check only for that original case.
