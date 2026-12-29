# Local API

## Group insurance

Records mode provides `/api/records/group` on loopback only. Requests require `X-ClaimDesk: group`. Signed-in browser mutations send the current user ID as `X-Group-Account` to detect stale tabs. Authorization comes from the server-side session and role. Passwords must have 12–128 characters. Accounts use one email each. A password uses a per-account salt and scrypt. Invite and session tokens have only their digests stored. The session cookie is HTTP-only, SameSite Strict, scoped to the group API and valid for eight hours. After eight failed attempts for an email in five minutes, further attempts in that window are throttled.

| Method and path | Input and permission | Result |
| --- | --- | --- |
| GET /session | Any | Setup state and current user. Operator sees library, companies and queue. HR sees company, roster and members. Employee sees company, own members and own reviews. |
| POST /setup, /login | JSON email and password | First operator only for setup. Both establish a local session. |
| POST /activate | JSON email, token and new password | Consumes a 48-hour invitation and establishes a session. |
| POST /logout | Empty JSON object | Ends the current session. |
| POST /companies | Operator. JSON name, hr email, edition ID, reference, start/end ISO dates, optional limit INR and terms up to 1,600 characters | One company and a pending HR invitation. No default schedule or limit. |
| POST /roster | HR. Multipart file with UTF-8 CSV up to 256 KiB, headers name, email and member | Validated preview only. Up to 100 rows. |
| POST /enroll | HR. JSON people list of 1–100 name, email and member rows | Atomic employee enrollment and invitations. Duplicate emails or member IDs within a company roll back the batch. |
| POST /dependents | HR. JSON employee account id, name, member and relation (Parent, Spouse, Child or Other) | Adds a member under that employee. |
| POST /invite, /disable | JSON account id | Replace a pending invitation within the inviter’s scope, or HR disables an employee in its own company and revokes sessions. |
| POST /check | Employee. Multipart request JSON with enrolled member row id, treatment, date, optional question, amount, single-plan statement, share boolean. Optional repeated files under the guided limits. | Personal guided result scoped to the server-assigned policy. Only an explicit share stores a minimal review and returns review_id. No file storage. |
| POST /investigate | Operator. JSON with only a positive review id | Read-only local investigation of one open request. Returns model, findings, tasks, trail and draft. Rechecks the session and open request before returning. A missing or answered review returns 409. Verification failure returns 422 and a timeout returns 504. |
| POST /reply | Operator. JSON review id and reply up to 1,200 characters | Answers one open request. A second response returns 409. |

For `/check`, the member and date are required. A question (up to 500 characters) without attachments or a statement can omit the treatment (up to 100 characters). A general inquiry does not invent a diagnosis. A non-settlement result includes `guidance` with `route`, `direct_match` and `findings`. No officer draft or internal tasks are sent. The check waits at most 110 seconds including intake and local research. A timeout returns 504. No employee record is shared without the share flag.

Both employee guidance and `/investigate` include `route` with kind (cashless, reimbursement, alternative, outpatient or clarify), setting (admitted, planned, daycare, outpatient or unknown), title, action and ask. These fields suggest how to seek assistance and do not confirm medical facts or change amounts.

Each finding includes kind, title, message and sources with page, optional clause and exact quote (up to 420 characters). The investigation takes the edition from the enrolled member's company. It searches up to three treatment hits and checks up to 16 preceding sections on the same or previous page. The boolean `direct_match` describes a verified textual match only. General findings can be present even when false. Each of six topics (expenses, cashless, documents, contact, exclusions and initial waiting period) can add one finding from the verified PDF. Missing requested guidance is flagged for manual confirmation. The first task is the priority check. Generated drafts fit 575 characters, keeping complete paragraphs and page references. Officers can edit replies up to 1,200 characters. The graph checks a 40-second deadline between steps and the officer request waits at most 45 seconds. No retries, hosted model calls, persisted drafts or automatic replies. The manual reply endpoint remains separate.

Private checks and review responses are distinct from insurer adjudication. See [group setup and data handling](GROUP_INSURANCE.md).

## Local bill and decision review

Records mode advertises `document_review` in health. `POST /api/records/review` uses multipart form data. Files must be PDF, PNG or JPEG up to 5 MiB each and six pages combined. Optional `text` accepts up to 12,000 characters. These paths run locally and store no case.

- `kind=bill` takes repeated `file` fields. Put one invoice first, followed by up to two payment or approval records. Set `same_episode=true` to attest to a common visit if the files lack matching identifiers. The UI requires this confirmation for every additional file. It cannot override conflicting identifiers. Optional `asked` takes an INR string up to 40 characters under the usual INR limits. Pasted `text` is an optional insurer message and cannot supply a credit.
- `figures` holds integer paise including any `asked`, `net`, `outstanding`, `advance`, `posted` and `authorized`. Only a labelled deposit and explicitly received insurer payment reduce the invoice. `balance.remaining` is integer paise or null. `balance.status` is `matched` or `difference` against the printed or requested amounts, `calculated` without a comparison target, `pending` for an approval without a posted payment, `incomplete` without a usable total or credit, or `held` for unreliable figures. Held results suppress figures and drafts. The existing checks, differences, duplicates and issues are returned alongside up to 100 sources with one-based document and page, quote, field and reading method when available. `notice_review` contains the message review or null.
- For a single-page INR summary the reader looks for a bill total, a receipt section with a second total and a printed outstanding amount. `figures.receipts` represents the whole receipt section in paise. It cannot be combined with deposits, other credits or approval amounts. This comparison says nothing about who paid. A scan whose printed balance fails the arithmetic check is held. The first bill image can receive up to two additional local OCR passes within the existing batch deadline. The reader straightens and enlarges the page, then isolates closely spaced ruled rows if the full-page reading is incomplete. In scanned summaries only, at least two groups of three digits separated by periods can represent thousands. Raw quotes remain available. Single ambiguous decimal separators and malformed groups are never repaired. No scan is persisted.
- `kind=summary` is a separate manual comparison. Supply `bill_total`, `receipt_total`, `balance_shown` and optional `asked` as INR strings up to 40 characters each. No files or letter text are accepted. Sources contain the field, entered value as quote and method `Manual`, with no document or page. The response uses the bill schema. This does not clear any hold on the uploaded document or verify a payment.
- `kind=rejection` accepts either one `file` or pasted `text`. Message review returns `notice` as `documents`, `cashless`, `denial` or `unclear`, up to six quoted reasons, up to five `deadlines` with date or window, quote and page, suggested questions and a fixed-template draft when appropriate. Unclear decisions have an empty draft. Dates are quoted without calculating a due date.
- The arithmetic and English phrase matches are local demonstration assumptions. No private insurer access, eligibility inference or submission occurs. Joint replacement queries search the selected edition for the specific procedure or wider joint category and retain the existing source verification.

## Guided coverage check

The final response includes `agents` (role, status, short summary and elapsed milliseconds for completed work) and `codes` (document, page, value and reading method for printed codes). For progressive updates send `Accept: application/x-ndjson`. The response contains newline-delimited JSON events of type agent with running, done, blocked or skipped status. Only a final result event contains the report. An error event or broken stream means there is no releasable result. Preflight validation errors remain HTTP errors. Default callers receive a single JSON report as before.

The records server advertises `guided: true` in `GET /health`. `POST /api/records/check` accepts multipart form data with a JSON string in `request` (16,000 bytes maximum) and optional repeated `files` fields. Use one patient and one expense, at most three PDF, JPEG or PNG files, 5 MiB per file and six pages combined. The check is stateless. The server reads attachments locally.

- `mode` is `personal` or `simulation`. Supply one or two distinct `plans` with `key` and `role`. Personal keys are 64-character edition hashes from the local policy library. Use primary, primary plus secondary, or unknown for all when the order is unavailable. Simulation keys are cedar and harbour with one employee and one dependent for a pair. A single simulated plan can have either relationship.
- Optional strings are `question` (500 characters), `treatment` (120), `amount` (32, INR) and ISO `date`. Provide a treatment in the input or supporting records. The simulator requires a treatment date. Optional personal `statement` requires confirmed true, eligible and primary INR strings plus secondary for a pair (32 characters each). A statement estimate requires the full hospital cost and confirmed payment order.
- Results include mode, treatment, date, amount, status, plans, extracted records, steps, needed evidence and letters. Each personal edition has separate page evidence. Review never certifies personal coverage. Simulated statuses are covered, excluded, waiting, outside_period or unknown. Cost, when available, reports gross, eligible, primary, secondary, insured and patient in paise. The transcript accompanies base64 WAV audio or a voice warning. Each letter has an issuer and base64 draft PDF. Invalid or conflicting details return an error without a previous result.
- `POST /api/records/simulation/coverage` takes JSON with provider, relationship, treatment and service_date. It exposes the same local mock adapter as the workflow. It returns issuer, status, role, terms and source. Only fictional campus-v1 schedules apply. This does not access the archived patient directory.
- `GET /api/records/simulation/example/{kind}` accepts only estimate or report. The optional practice button attaches those two fictional PDFs through the standard file input pipeline.

## Records launcher

The default launcher uses `claimdesk.server:create_app`. Health includes `records: true` and `demo: false`. Only local same-origin requests to the records, intelligence and stateless analysis endpoints are permitted. Archived member lookups, case history, sample assets and public demo exports are unavailable. The intelligence endpoints below use a separate policy index in this mode. It supports issuer PDFs up to 10 MiB, 100 pages and 2,500 passages. Long sections split into contiguous page excerpts. A source must pass the stored digest, edition and page-text checks. Gemini vision requires one file and explicit consent. Live question and policy selection also require consent. Coding suggestions are disabled in records mode.

`POST /api/records/estimate` accepts multipart field `entries` as a JSON list of 1–6 objects with `confirmed` set to true and nonempty INR strings `eligible`, `primary` and `secondary`. There is no default for a missing benefit. Attach files under files0 through files5 corresponding to the expense index, up to three PDF, JPEG or PNG files of 5 MiB each and six pages in all. Each result is independently calculated in integer paise. Responses contain `estimates` in entry order and `totals` by ledger field. Invalid, conflicting and duplicate evidence returns 422. This endpoint performs no model or insurer calls. Financial amounts must already reflect applicable limits. See [the records guide](RECORDS.md).

## Teaching and shared interfaces


Stage 5 adds public liveness and mode discovery via `GET /health` returning `{"status":"ok","demo":false}` for the full workspace. It does not probe OCR, models or remote providers. With `CLAIMDESK_DEMO=1` the only data route is `GET /api/demo`, returning a fixed synthetic graph result with sources, output and totals. There are no request parameters. The workspace returns 404 for this route. In demo mode other data paths and mutations return 403. Only the entry page, its assets, mark and health check remain available.

API and entry responses use no-store. Invalid FastAPI request schemas return a generic 422 detail without echoing input. For case multipart forms the only accepted parts are one request, optional revision and edit fields and up to three documents. Unexpected or repeated scalar fields fail validation. Local origin checks and the three-file envelope apply to the quick calculator as well. Full workspace endpoints have no per-user access control. Keep them private on loopback.

`POST /api/analyze` accepts multipart form data, or URL-encoded fields for manual entry. Use Content-Length. The React client uses multipart for both paths.

| Field | Contract |
| --- | --- |
| question | Required nonblank text, up to 500 characters after trimming |
| documents | Optional repeated file part, up to 3 files, 5 MiB each and 6 total pages. PDF, JPEG or PNG with matching media type. Single-frame images up to 12 MP |
| eligible, primary, secondary | Optional INR strings, supplied only for amounts absent from the documents. At most two decimal places. Zero is valid |

The parser recognizes lines such as `Eligible amount: INR 1500.75`, `Primary paid: 500` and `Secondary normal: 600`. The amounts can be split across pages and files for one bill. A repeated field, even if equal, needs review. Each page must yield evidence. Each amount must be below ten billion rupees.

A 200 response contains a ledger in integer paise with eligible_paise, primary_paid_paise, secondary_normal_paise, secondary_paid_paise and patient_paise. balance_paise is the amount outstanding immediately after the primary payment. The response also includes mode (local), focus (patient, primary, secondary, split or unsupported) and evidence. Each evidence item contains field, paise, line, method and one-based document and page, with null locations for manual entry.

For malformed forms the server returns 400, for request/file size or count violations 413 or parser-level 400, and for invalid amounts, missing values, contradictions or unreadable evidence 422. The detail message tells the user what to correct. These responses omit the ledger. Correct the input and resubmit the whole form. There is no persisted job or automatic retry.

## Stage 2 endpoints

All paths below use the /api/intelligence prefix. See /openapi.json for input models and structured document, intent and policy outputs.

| Method and path | Inputs | Result |
| --- | --- | --- |
| GET /status | None | Local default and live configuration availability. Does not contact Gemini. |
| POST /intent | JSON question, optional mode and consent | Intent list, literal mentions, normalized amounts, per-clause expenses, clarification and timing. Ambiguous person or treatment links are null. |
| POST /documents | Multipart files, optional mode and consent | Per-file records, extracted fields, source text, issues and optional coding suggestions. Up to three files, six pages total. One file per live review. |
| POST /policies | Multipart PDF file, insurer, product, version | Persistent uploaded edition ID. 10 MiB, 100 pages and 500 clauses maximum |
| GET /policies | None | Indexed editions and profile metadata |
| POST /policy-answer | JSON edition, question (1–500 characters), optional mode and consent | Local conclusion, required_information, status, mode, evidence and optional Gemini explanation points |
| GET /policies/{edition}/source | Exact edition ID | Original indexed PDF bytes |

A local question request can use `{"question":"What will I owe for 30k?"}`. The response contains COST_ANALYSIS and 3000000 in amounts_paise. A policy question requires an exact edition from the catalog. Invalid inputs are rejected. Provider failures return 503. Inspecting records never modifies the Phase 1 ledger.

The policy library ranks up to 12 candidates and checks original sections within one edition. It returns up to four supporting excerpts (420 characters each). Live mode requires consent even if retrieval is empty. With no evidence the response stays local. With evidence, Gemini receives only the question and whitespace-normalized passages. Each of up to three entries in `points` contains a server-assigned zero-based evidence index, an exact normalized quote (12–320 characters) and a review-only explanation (12–280 characters). A quote must match exactly one source. Several points can cite different text in the same passage. An invalid explanation or a provider failure returns 503 with `detail` and the current request’s validated `local` result. It contains no model points or live trace. The server chooses page, clause, conclusion and review status. A verified citation does not certify the interpretation.

## Saved cases and conversation

All routes below start with /api/cases. UUIDs are version 4. Use one local worker. See [graph state](WORKFLOW_STATE.md). One browser workspace represents a single local user. No authentication is provided.

| Request | Contract |
| --- | --- |
| GET collection | Summaries ordered by update time with case_id, title, created, updated, status, members, sample, documents, pending, artifacts and released totals where present |
| POST /{id} | Multipart request JSON, optional revision and edit=true for completed corrections. Up to 3 documents of 5 MiB each, 6 pages. Request fields include question (1–500), optional note (500), conversation and sample flags, mode, consent, profile, edition and 1–6 entries. Returns 202. Revisions 0–2 can advance once each |
| GET /{id} | Poll status and events. Terminal snapshots add messages, labels, title, artifacts, needed, letters, reimbursement and optional totals and scenario. Original output requires validated completion |
| POST /{id}/turn | JSON text (1–500), revision, turn (current message count, 0–200), optional member, explicit edition digest, live, consent and change. Returns new snapshot. Stale edits or turns return 409 |
| POST /{id}/metadata | Revision and title (1–80) or one-based document and recognized kind. Labels never replace extracted evidence |
| GET /{id}/source/{number}?revision=N | Original PDF, PNG or JPEG for this revision and document number |
| GET /{id}/pdf/{kind}?revision=N | report, summary and checklist cover the whole case. For primary, secondary and reimbursement append &member=M101 or the applicable ID. Member is required for multi-ledger drafts and optional for a single ledger. Unknown or ambiguous selection and insufficient evidence return 409. Application/pdf |
| GET /{id}/transcripts?revision=N and /{id}/audio/{language} | Available script mapping and audio/wav respectively. Language en, hi or mr. Pass revision on all downloads. A stale revision, hold or scenario returns 409 |

Change includes member, payer (first or second), gross or integer increase percent (1–500), remaining, deductible, sublimit, coinsurance_bps (0–10000) and primary_only. All money inputs are integer paise up to 10^13 with plan balance validation. Totals include gross, eligible, primary, secondary, patient, insured, per-member eligible_patient amounts, provider totals and coverage as percentage text. Scenario adds ledgers, totals, change, difference and explanation. The API never accepts a ledger or model-provided payment. Invalid inputs return 422. Provider errors are distinct from coverage values.

## Household cases

The case endpoint accepts one person per file and one bill per member within the current three-file limit. Submit one empty entry to let explicit IDs on the records establish member groups. With explicit rows, their order determines ledger order. A report without an ID can join only by a unique exact name among the submitted mock memberships. Unassigned files, contradictory fields, multiple totals for one member and duplicate invoices block release. The standalone document preview still checks a single bundle. Replacement uploads must contain the complete set.

A conversation can identify distinct treatment and amount clauses in a question. An unresolved member stays on hold. A note such as “Physiotherapy M101, knee surgery M102” supplies explicit bindings. Submitted charges remain subject to the original evidence checks.

- `document_groups` lists one-based document numbers per resolved row.
- `draft_options` contains member, patient, documents, needed and reimbursement for each released ledger. The case-level letters and reimbursement flags mean at least one member qualifies. A household estimate alone does not enable drafts.
- `codes` can include term, code, system, version, source, document, page, quote, provenance, review_required and optional caution. The optional service field is extracted from a labelled service, therapy service or treatment detail line. See [review-only patterns](HOUSEHOLD_DEMO.md#review-only-code-references).

## Product reliability additions

Use the records launcher on loopback. These routes accept fictional inputs only and make no external submissions. Unknowns are distinct from zero. Monetary outputs are integer paise. Preserve the original reported expression alongside the normalized amount. Malformed scales and unresolved combined services require correction before releasing a guided estimate.

| POST path | Input | Result and limits |
|---|---|---|
| /api/records/assistance | JSON question (1–1,200 characters), optional edition (up to 64), optional papers (up to 8 entries) | state contains admission, cashless, payment, journey, evidence, conflict and hypothetical flags. action and suggested guide navigation. money contains typed mentions. papers reports Available, Needs correction or Check requirement with page hints. evidence and notice describe the selected edition. |
| /api/records/settlement | JSON strings gross, eligible, received and deposit plus optional requested, each up to 40 characters. confirmed must be true. | Returns gross, eligible, received, deposit, outside, unexplained, liability, remaining, possible_refund, requested and difference. A positive difference means the hospital requested more than the computed balance. Compare actual posted credits only. |
| /api/records/simulation/review | JSON question (3–500), treatment (2–90) and a 64-character edition key | Accepts a verified public edition only. Runs an investigation with no assigned schedule or usable balance. No authenticated case, reply or persistent queue entry is created. |
| /api/records/review | Existing multipart bill review plus optional corrections as a JSON object string (800 characters max, string values up to 40 each) | For a bill, review_fields maps unique field names to original, value, paise, method, page, document, quote and status. Resubmit the files with edits. Conflicts or ambiguous fields require better evidence. Typed summary comparison remains separate. |
| /api/records/group/reply | Existing authenticated request with optional reviewed flag | The UI requires confirmation and sends true. A true flag records officer, review and timestamp with the reply. Explicit false returns 422. Older clients may omit the flag and will have no confirmation row. An already answered review returns 409. |

The new state describes the user's report. It cannot authenticate a claim status or establish a payment. Keep edition identifiers and quotes scoped to the same request. The server remains authoritative for calculations.

POST /api/records/compare-orders compares user-supplied written estimates for the same bill. Send gross as an INR string, source_a and source_b as nonblank document references (100 characters each), a_first and b_first as two INR strings each in payment order (40 characters per amount), and both_permitted as true. Both pairs are already coordinated. Overpayment, missing references and missing permission block comparison. Returns a_first and b_first remaining paise and lower as a_first, b_first or equal. This route neither verifies the references nor stores the quotes.
