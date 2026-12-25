# MVP milestones

1. **Financial function.** Implement the single step in docs/assessment.md. Use every example in tests/fixtures/secondary.json. Add invalid-input tests and a one-paise boundary. Verify the module runs independently of network, AI, database and test files.
2. **Interactive estimate.** Expose the calculation via a validated FastAPI endpoint. Add a minimal React form for the three values and display the split in INR. Check malformed requests and one end-to-end example. Label the result as a simulated estimate.
3. **Mock policies.** Add two fictional policies, member roles and balances. Test payer order, coverage and both plans' independent benefits against separately hand-calculated cases. Keep unknown details visible. A timeout must never become a zero benefit.
4. **Document intake.** Parse a synthetic PDF and a photographed invoice. Preserve page evidence and uncertainty. Change an amount, rename the file, and try an unreadable scan. The app should detect the change or request review.
5. **Agent workflow.** Add policy retrieval with citations and implement the seven logical roles incrementally. Trace tools, outcomes and retry counts. Test a conflicting report, a malicious instruction inside an invoice and API failure. A review hold blocks release.
6. **Outputs.** Produce two applicable draft letters, a Sankey and a playable audio file using the same validated ledger. Check all totals, open the PDF files, play the audio and verify the displayed status.
7. **Demo.** Test a fresh checkout. Document setup and limitations. Include synthetic sample inputs and outputs, a successful run, a failed run and a recovery example. Distinguish offline tests from live model evaluations.
