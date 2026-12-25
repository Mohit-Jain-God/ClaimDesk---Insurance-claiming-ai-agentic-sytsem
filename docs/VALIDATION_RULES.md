# Evidence and release gates

Every review compares the original request, action list, labelled evidence, membership, treatment and required outputs. A finding identifies a blocking field, correction type, reason, document and references when available. A successful tool invocation is separate from a passing decision. The final gate requires no findings, a completed validation pass and one independently verified ledger per requested expense.

```mermaid
flowchart LR
  U[Generated upload references] --> I[Stage 2 native text or OCR]
  I -->|no fields on image| R[Rotate or threshold and re-read]
  R --> F[Labelled evidence]
  I --> F
  F --> C[Compare identities, totals, dates and sides]
  C -->|conflict| H[Correct evidence]
  C -->|consistent| V[Check membership and evidence scope]
```

Invoices are limited to one expense per person. Multiple totals, duplicate invoices or repeated pages, incompatible patient names, conflicting laterality, invalid amounts, unsupported currency and unresolved source problems block output. Date precedence is explicit service or procedure date, admission, invoice, then the demo default. A hospital advance is settlement information only. Coding output is a documented code or an explicitly reviewable reference suggestion.

```mermaid
flowchart TD
  E[Failure] --> T{Failure type}
  T -->|timeout or connection| A[Retry only affected lookup]
  T -->|weak retrieval| Q[Add definitions and exceptions once]
  T -->|invalid live plan| P[Require corrected schema]
  T -->|invalid split| F[Recalculate then independently verify]
  T -->|missing evidence| H[Interrupt]
  A & Q & P & F --> B{Pass within budget}
  B -->|yes| N[Continue]
  B -->|no| X[Block release]
```

A run is limited to 30 graph supersteps per invocation, two retries per repairable operation and three user corrections. Store constructor arguments can lower retry limits or change the graph step budget. Provider validation failures and contradictory relationships escalate. A reported exhausted limit can legitimately yield zero. A failed request cannot.

Local OCR may still miss a plausible digit or unlabelled fact. A corrected clinical conflict must include evidence for the original record types and sites. The detector is limited to supported English labels and anatomy. There is no automatic live vision fallback in this graph. Stage 2 has a separate consent-gated vision preview. No treatment approval or external submission is implemented.
