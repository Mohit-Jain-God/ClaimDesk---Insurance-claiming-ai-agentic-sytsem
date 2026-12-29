# Where the intelligence runs

The React application calls FastAPI on loopback. Local Tesseract and PyMuPDF extract labelled evidence. SQLite stores the policy index separately from the workplace database. The records launcher does not open the archived case workspace. The group portal uses authenticated roles. Practice review reads a published edition and returns a draft without reading group records.

| Guided role | Input and tool | Output and stop condition |
|---|---|---|
| Supervisor | Question, selected plans, document presence and local planning rules | Required tasks. Stop on ambiguous amounts, mixed services or missing required fields. |
| Documents | Bounded local PDFs and images | Labelled fields with page, method and original text. Flag document conflicts. |
| Coding | Extracted fields | Documented codes with evidence. Never set coverage. |
| Insurance | Selected edition or synthetic schedule | Verified passages or simulated benefit terms. Unknown status prevents simulated payment. |
| Benefits | Validated expenses, plans or confirmed statements | Integer-paise ledger. Missing terms prevent unsupported estimates. |
| Independent check | Candidate and source inputs | Reconciled split or a hold. |
| Communication | Verified result and available clinical evidence | Explanation, conditional drafts and local speech. A voice failure leaves the transcript. |

[Detailed graph](AGENT_ARCHITECTURE.md) · [Tool permissions](TOOL_REGISTRY.md) · [Provider controls](INTELLIGENCE.md)

## Other paths

- Situation guidance extracts reported admission, payment and cashless events. Conflicts or hypothetical events can require clarification. Similarity can suggest a topic but cannot prove a payment.
- Retrieval combines lexical and local semantic rankings, checks the selected source and follows condition headings across adjacent pages. Officer investigation adds schedule questions and a draft. Only a human can post it.
- Optional Gemini policy explanations use a short list of verified excerpts. The server resolves the quote to a unique source, accepts only constrained restatements and falls back to the local answer when verification fails. This conservative filter can reject valid paraphrases. It is not a general semantic proof.
- Bill reconciliation, letter review and the fast hospital path avoid unnecessary graph steps. No new model or agent was introduced. Archived conversation and synthetic scheduling remain separate. Agent events describe operations and evidence, never private model reasoning.
