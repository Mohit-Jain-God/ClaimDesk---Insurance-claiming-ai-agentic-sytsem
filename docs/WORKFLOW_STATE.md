# Case state and storage

A random UUIDv4 is both case and checkpoint thread ID. The caller submits only a validated Request and up to three synthetic PDF, PNG or JPEG files. The graph assigns a session ID. State is a TypedDict. Nested contracts cross checkpoints as JSON-compatible data after Pydantic validation.

| Data | Lifetime |
| --- | --- |
| Request, mode, consent, profile, entries, edition | Initial request or full corrected request |
| Plan and model trace | Recomputed per revision |
| Upload references and labelled records | Reused until replacement, page text stripped |
| Codes, resolved inputs, sources, clauses | Rebuilt for each pass |
| Findings, required clinical sites, corrections | Review history retained in checkpoints |
| Candidate, recalculation count, validated, output | Cleared on replan, public result only after completion |
| Operation starts, finishes, retries and failures | Ordered event table by case ID, outside parallel graph writes |

The application creates local-output/cases on first use. cases.sqlite contains the status and revision index and append-only events. checkpoints.sqlite is managed by SqliteSaver. Each case folder holds generated file IDs. Neither user filenames nor file bytes enter checkpoints. Evidence quotes and synthetic values remain local. This educational store has no authentication, encryption or production retention system. Bind only to loopback. Do not supply personal records.

POST /api/cases/{uuid} accepts multipart request as a JSON string, optional documents and an optional zero-based revision for resume. GET the same URL to poll. A reservation changes CREATED to PROCESSING. RETRYING and VALIDATING are observable during processing. WAITING_FOR_DOCUMENTS and WAITING_FOR_CLARIFICATION allow revision-checked resumption. COMPLETED releases the validated result. REQUIRES_REVIEW, CANCELLED and FAILED cannot release drafts. DELETE cancels a waiting case. POST /explain under the case reads a previously released estimate.

Use one local worker. On restart, paused threads remain resumable. An interrupted active request without a final checkpoint fails closed so it cannot repeat a paid request. Start a fresh case after a crash during processing. The client stores only its current case ID in session storage. To reset demo cases, stop the server and archive only local-output/cases under a new local name. Restart to initialize fresh databases. Policy indexes, credentials and unrelated work remain untouched.
