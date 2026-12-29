# ClaimDesk reliability handoff

**Decision.** Ready for a supervised internship demonstration with synthetic inputs. A person can bring a concrete problem, see what the evidence supports and ask a better question. A real insurer would still need to supply authenticated eligibility, policy schedules, cashless status and posted payment records. This prototype cannot approve, submit, settle or guarantee a claim.

## Run the current application

Use the [setup instructions](../README.md#run-locally) for Python 3.12, Node, English Tesseract and policy indexing. Once configured, run from the repository root in PowerShell.

~~~powershell
.\.venv\Scripts\Activate.ps1
npm --prefix frontend run build
.\scripts\start.ps1 -Offline -Port 8019
~~~

Open [Home](http://127.0.0.1:8019/) or [Explore demo](http://127.0.0.1:8019/#demo). Use a free port and the matching URL. Press Ctrl+C in the serving terminal to stop it. No Gemini key is needed for these examples. Existing local accounts and saved policies belong to the records directory selected at launch. Use a separate empty records directory for a disposable group review. Index the public editions there before selecting a plan. No password or working database is included.

**Three minutes.** Start with pending cashless help. Show a conflicting report and rerun with the correction. Play the summary and inspect the PDF. Explain the ₹5,000 gap in the example balance. End with the officer checking a waiting period and editing a reply. [Timed script](DEMO_SCRIPT.md) · [Video](assets/reliability/tour.mp4) · [30 situations](PRODUCT_JOURNEYS.md)

## What changed

| Area | Implementation and evidence |
|---|---|
| Inputs | money.py and intent.py preserve full INR expressions. documents.py, intake.py and document_review.py improve scan handling, retain original fields, revalidate corrections and distinguish a reason heading from a separate decision. |
| Guidance | claim_state.py, care_route.py, assistance.py and guided.py separate reported events from confirmed payments. finance.py reconciles deposits, balances and explicit written quotes. |
| Policy and officers | policy.py, policy_qa.py, public_policies.py, investigation.py and review_guidance.py check edition-specific evidence. group.py and group_store.py record UI review confirmations. |
| Contracts and outputs | api.py, contracts.py, outputs.py, prompts and [API contracts](API_CONTRACTS.md) cover request routing, evidence and draft generation. |
| Client | Records, Assistance, Support, Guided, Group, ProductDemo and assistance.css provide six situations, six editable exercises, corrections, cost breakdowns and role-specific replies. |
| Verification | tests/test_claimdesk_review.py, test_reliability.py, measure_reliability.py, fixtures/reliability.txt, frontend/tests/reliability.spec.ts, the capture script, documentation and six project skills. |

See [actual measurements](FINAL_EVALUATION.md), [public editions](POLICY_RETRIEVAL_EVALUATION.md), [seven-role design](AI_ARCHITECTURE.md), [financial checks](FINANCIAL_VALIDATION.md) and the [seven-persona review](FINAL_ENGINEERING_REVIEW.md).

## Verification snapshot

The 375-test Python run passed. A further 75 focused checks passed after the order comparison change. These suites overlap. All 19 independent regressions passed. Ruff and the production frontend build passed. The latest records run passed 14/14 desktop journeys. A separate mobile run and the employee-to-officer workflow each passed. The historical workspace passed 32 applicable checks across runs. See [the evaluation](FINAL_EVALUATION.md) for the timeout settings, original failures and reruns.

[Desktop](assets/reliability/home-1366.png) · [Mobile](assets/reliability/home-390.png) · [Hospital question](assets/reliability/pending-360.png) · [Employee](assets/reliability/employee.png) · [Officer](assets/reliability/officer.png) · [Balance](assets/reliability/balance.png) · [Calculated split](assets/reliability/agents.png)

## How to present it honestly

- **Implemented and exercised locally.** OCR, document holds and corrections, local embeddings, edition filtering, guided calculations, cashless routing, statement review, practice replies, a generated PDF and audio playback. Read the evaluation for coverage and failures.
- **Simulated.** The campus insurer schedules, examples, draft decisions and practice officer session. The published wording is real. Demonstration membership, costs and payment events are fictional.
- **Implemented with limited verification.** Optional Gemini handling uses local validation and injected failures. No live provider requests were made. No human usability study, contract adjudication or independent accessibility audit was performed.
- **External requirements.** Identity, coverage verification, member balances, approved payer order, network information, submissions, consent records and authoritative status updates require organizational integration and governance.
- **Known limits.** Review the [failure cases](KNOWN_LIMITATIONS.md) before showing the prototype. A user confirmation cannot authenticate a document. A missing page or an unrecognized phrase must never be presented as proof of exclusion.

## Sharing and deployment

Use the synthetic video or a local screen share for a recruiter. A static site can serve reviewed screenshots and the recording without access to case data. For the older restricted demonstration run the following in a separate terminal.

~~~powershell
.\scripts\start.ps1 -Demo -Port 8020
~~~

That mode uses a fixed sample and a small route allowlist. A loopback smoke test returned the sample and denied policy listing, group sessions and settlement requests. It excludes the current writable records app and group portal. Before any hosting, inspect the build for secrets and private artifacts, isolate it from all local records and test denied routes. Never publish the writable server or its data directory. No purchase, deployment or remote update was performed.

## Refresh the recording

Run the records launcher offline with reviewed public editions indexed. From frontend, install the optional capture tool with **node node_modules/playwright/cli.js install ffmpeg**. Set CLAIMDESK_URL to the local server origin, then run **node scripts/reliability-demo.mjs**. This updates the scenario screenshots and records the browser in local-output/claimdesk-live-capture.webm. Review that recording before publishing. The captioned MP4 and GIF are edited excerpts. No additional runtime dependency is required.
