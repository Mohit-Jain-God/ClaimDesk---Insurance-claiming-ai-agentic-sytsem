# Verification

Run the commands in README.md from the project root. Use synthetic material only.

| Area | Executable coverage | Expected observation |
| --- | --- | --- |
| Financial domain | tests/test_finance.py | All six supplied examples, integer validation and exhaustive small balances reconcile |
| Boundary and intake | tests/test_api.py | Real text extraction and OCR for JPEG, PNG and a scanned PDF. Changed amounts, multiple pages/files, manual clarification, unreadable scans, malformed money, duplicates and conflicts |
| Question handling | tests/test_api.py | Unsupported coverage questions, patient and payer questions preserve the ledger |
| OCR failure | tests/test_api.py | A simulated subprocess timeout returns an error and withholds the ledger |
| Customer journey | frontend/tests/journey.spec.ts | Chrome at 1440×960 and 390×844. Explicit sample submission, pending state, upload failure and recovery, one paise, generated scan, correction and return home |

The pending-state browser test holds a request in the test harness, observes the disabled button and forwards the original request to the running server. Other journeys use the normal request path. Inspect the screenshots alongside the assertions. Check a changed bill independently from the supplied examples.

Future policy tests require independent examples of order, sublimits, exhaustion and provider timeout. Before introducing a model, test schema errors, unsafe document instructions, missing citations and bounded retries. Before releasing generated outputs, compare all amounts to the ledger and open or play each artifact.

Run the intent, intake, coding, layout, registry, provider, policy and Stage 2 recovery suites through the normal pytest command. The new browser journey reads a document, submits a multi-intent question, retrieves an edition-scoped answer and follows the PDF source. The reproducible retrieval measurement is separate from the default suite.
