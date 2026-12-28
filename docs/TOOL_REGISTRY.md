# Controlled tools

capabilities.py reuses the Stage 2 Tool contract. All capabilities are read-only. The host validates arguments, output schemas and role membership for each operation. Documents use generated references under the case directory. The model has no filesystem, URL, SQL or shell capability.

| Agent | Operation | Input → output |
| --- | --- | --- |
| Supervisor | classify_intent | TextInput → UserIntent |
| Document | extract | Files → Records |
| Coding | suggest | Records → Suggestions |
| Insurance | benefits | Check → Evidence |
| Insurance | clauses | Search → Clauses |
| COB | estimate | Financial → Ledger |
| Critic | reconcile | Audit → Valid |

The host also records plan, check_evidence, explain and explain_saved as timed operations. These are private graph functions. A model proposal contains only recognized intents and action identifiers. Dependencies and the release gate are enforced by code. Mandatory operations cannot be removed. Unauthorized or malformed calls fail before execution.

Tools run in a bounded six-thread pool. The host waits up to 5 seconds for ordinary calls and 90 seconds for extraction and retrieval. Intake also has a 24-second batch deadline and bounded OCR. A timed-out worker may finish read-only work in the background. Gemini has its own configured timeout. The outer supervisor controls its retry cap. No transport exceptions or raw provider payloads are returned in the timeline. Event identifiers pair operation starts with completions. API clients should use the finished event for duration and validation outcome.
