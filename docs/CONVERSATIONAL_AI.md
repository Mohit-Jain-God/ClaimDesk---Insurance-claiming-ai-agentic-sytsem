# Bounded conversation

Initial requests use the Stage 3 graph. Literal member IDs, schedule references, supported treatment mentions and unambiguous bill amounts can fill absent fields in a single-member request. Structured fields and extracted evidence still pass the critic. Ask a focused question or correct fields when facts are incomplete. General educational definitions have no patient ledger.

Local follow-ups use deterministic intent and context rules in conversation.py with the existing graph tool registry. A named patient, selected member, previous focused turn or single ledger resolves references. Ambiguity returns a question. Household totals are separate from member responses. Saved calculations, charges and deductible balances come from validated data. A selected edition runs the scoped clauses tool. Retrieved text remains untrusted. No charged inference is needed for any of these paths.

Scenarios start from the original bill and plans. They accept one patient's gross bill, percentage increase, remaining cover or deductible, sublimit, coinsurance or primary-only assumption. Removing secondary cover uses a zero available limit on the secondary plan. Neither plan's role is changed. The host runs estimate and reconcile. Original outputs are unavailable until restoration. A correction is a new verified revision, separate from a scenario.

## Optional Gemini

The existing server-side adapter checks configuration and consent, validates JSON schemas, restricts policy function calls to one name, and enforces deadlines and bounded retries. Initial planning uses the seven role prompts. Follow-ups use prompts/follow-up.md with the question, has_result and hypothetical flags. The model returns one focus enum. It cannot submit, set values, choose a tool, write a ledger or authorize a document. Explicit UI input drives changes. The existing separate vision preview can transmit a synthetic attachment only on request. Traces can include model, latency, tokens and retries. A failed live operation surfaces an error or hold.

The local router supports common English phrasing and selected Hindi/Marathi financial explanations. It is not a general dialogue model. Chat is request/response without token streaming. Leaving a page cancels polling and ignores late responses. It cannot reverse a request already accepted by a provider. Stage 4 live execution is unmeasured. The earlier Stage 2 smoke tests cover different contracts.
