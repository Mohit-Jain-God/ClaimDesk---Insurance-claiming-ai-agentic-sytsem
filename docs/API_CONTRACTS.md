# Local API

`POST /api/analyze` accepts multipart form data, or URL-encoded fields for manual entry. Use Content-Length. The React client uses multipart for both paths.

| Field | Contract |
| --- | --- |
| question | Required nonblank text, up to 500 characters after trimming |
| documents | Optional repeated file part, up to 3 files, 5 MiB each and 6 total pages. PDF, JPEG or PNG with matching media type. Single-frame images up to 12 MP |
| eligible, primary, secondary | Optional INR strings, supplied only for amounts absent from the documents. At most two decimal places. Zero is valid |

The parser recognizes lines such as `Eligible amount: INR 1500.75`, `Primary paid: 500` and `Secondary normal: 600`. The amounts can be split across pages and files for one bill. A repeated field, even if equal, needs review. Each page must yield evidence. Each amount must be below ten billion rupees.

A 200 response contains a ledger in integer paise with eligible_paise, primary_paid_paise, secondary_normal_paise, secondary_paid_paise and patient_paise. balance_paise is the amount outstanding immediately after the primary payment. The response also includes mode (local), focus (patient, primary, secondary, split or unsupported) and evidence. Each evidence item contains field, paise, line, method and one-based document and page, with null locations for manual entry.

For malformed forms the server returns 400, for request/file size or count violations 413 or parser-level 400, and for invalid amounts, missing values, contradictions or unreadable evidence 422. The detail message tells the user what to correct. These responses omit the ledger. Correct the input and resubmit the whole form. There is no persisted job or automatic retry.
