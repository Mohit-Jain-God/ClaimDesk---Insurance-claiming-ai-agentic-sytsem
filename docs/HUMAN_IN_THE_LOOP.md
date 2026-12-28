# Clarification walkthrough

1. Open [coordination](http://127.0.0.1:8000/#coordination). Choose **Try missing schedule** and **Run analysis**. Member M108 lacks Cedar's attached benefit schedule.
2. Check the hold. No ledger or draft is available. Reload the tab or restart the local server while paused. Enter **S108** in Schedule reference and click **Resume analysis**.
3. The server atomically claims revision 0, resumes the same checkpoint and looks up the schedule again. The correction is labelled user-confirmed. Provider evidence remains distinct. A second revision 0 submission returns HTTP 409.
4. Use **Explain my share** to read the saved estimate. Use **New case** for a fresh identity. It never inherits another case's bill.

```mermaid
flowchart LR
  A[Hold] --> I[Checkpoint and interrupt]
  I --> U[Correct fields or replace evidence set]
  U --> V{Expected revision}
  V -->|stale| R[Reject duplicate]
  V -->|current| C[Resume same thread]
  C --> D[Discard old candidate]
  D -->|same files| E[Reuse extraction]
  D -->|replacement| F[Read new evidence]
  E & F --> P[Replan and revalidate]
```

For a conflict, supply a synthetic MRI report stating left knee and a surgery estimate stating right knee. Supply a corrected set including both records. Leaving the upload blank keeps the previous set. Supplying new files replaces the whole set, so include every required document. Original versions remain in local case storage. Typed corrections cannot erase a clinical contradiction. A case that exhausts the revision budget requires review.

For policy questions choose a specific indexed edition to inspect matching quotes. Keep the campus demo selected for mock insurance calculations. Use separate cases for separate document-backed patients. The household example accepts structured bill entries.
