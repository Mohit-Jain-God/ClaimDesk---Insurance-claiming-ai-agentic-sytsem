# ClaimDesk

**A health insurance assistant for employees and the officers who review their questions.** ClaimDesk finds relevant policy pages, highlights what still needs confirmation and turns a hospital bill or settlement statement into a breakdown the employee can check.

[See the employee and officer walkthrough](#from-employee-question-to-officer-review) · [Try the seven agents](#how-the-seven-agents-work) · [Run locally](#run-locally) · [View the architecture](docs/AGENT_ARCHITECTURE.md)

![ClaimDesk home with entry points for policy questions, workplace sign-in, bills, treatment and insurer letters](docs/assets/walkthrough/home.png)

> **Independent local prototype.** The examples use fictional patients, employers and payments. Policy search can use published insurer wording. ClaimDesk has no live insurer account, cannot verify a member's remaining balance and never submits or approves a claim.

## From employee question to officer review

### 1. An employee asks about a planned procedure

> Does a waiting period or exclusion apply to hip replacement?

Neel's workplace plan shows a ₹3,50,000 limit. The uploaded invoice shows ₹17,352.25. Neither figure tells him whether a waiting period applies. ClaimDesk checks the policy edition assigned by his employer, points to pages 32–33 and suggests asking when his continuous cover started and whether the employer obtained a waiver.

**His share stays unknown.** The app can find the clause, but the employer's terms and the insurer's decision are still missing. Neel chooses to send the question for review.

![Employee result showing the reported cost, the policy limit, an unknown share and the question to ask the benefits team](docs/assets/walkthrough/employee-review.png)

### 2. The officer checks the evidence and replies

The officer receives the question, reported cost and policy references together. **Check first** highlights the missing coverage dates and possible waiver. The officer can open the cited pages, revise the draft and confirm the evidence before posting. Editing the reply clears that confirmation.

![Insurance officer reviewing the same question, the first item to verify and an editable response with policy references](docs/assets/walkthrough/officer-review.png)

Private checks stay out of the queue. When an employee requests a review, the original uploads stay out of it too. HR manages enrollment and has no access to the review queue. The employee can refresh **My review requests** to read the response.

[Reproduce the handoff with three local accounts](docs/GROUP_INSURANCE.md) · [Read the desktop test](frontend/tests/group.spec.ts)

## Two more questions to try

### “Which papers should I keep after paying for a hospital stay?”

Open **Ask about a policy**, select **PRUHealth Group** and choose **Search policy** after entering the question. No bill, login or medical code is required. In this example the local search points to page 43. The reader can open the passage, check which originals are required and verify the deadline.

![Local search returning a reimbursement checklist and the link to page 43 of the selected edition](docs/assets/walkthrough/policy-search.png)

### “My hospital bill was ₹2 lakh. Why is my share ₹30,000.01?”

In this separate example, an employee enters the figures from a fictional settlement statement. The app shows how the amounts fit together.

| Item | Amount | What it means |
| --- | ---: | --- |
| Hospital bill | ₹2,00,000.00 | Total before insurance |
| Eligible amount | ₹1,95,000.00 | ₹5,000.00 falls outside this amount |
| Insurer payment | ₹1,69,999.99 | Leaves ₹25,000.01 of the eligible amount unpaid |
| **Employee share** | **₹30,000.01** | ₹5,000.00 + ₹25,000.01 |

The employee still needs to check deposits and receipts to know the balance due at discharge.

![Statement result showing the insurer payment, employee share and an audio explanation](docs/assets/walkthrough/settlement.png)

[Try a fictional discharge invoice](samples/interview/discharge.pdf) · [Follow the bill-check steps](START-HERE.md#try-a-discharge-check)

## How the seven agents work

On **Home**, expand **See how the seven agents check a sample case** and select **Run sample case**. This runs the guided coverage workflow on two synthetic PDFs and two mock plans. Select a role to see its finding and timing.

![All seven roles completed with the independent reconciliation result selected](docs/assets/walkthrough/seven-agents.png)

| Role | Job in the knee surgery example |
| --- | --- |
| Supervisor | Chooses the checks needed for a two-plan cost question. |
| Documents | Reads the hospital estimate and clinical report and keeps the source evidence. |
| Medical coding | Checks for codes printed in the records. Suggestions cannot change benefits. |
| Insurance | Checks treatment, date and plan order against the simulated schedules. |
| Benefits | Calculates each plan's benefit and limits the second payment to the remaining eligible expense. |
| Independent check | Recalculates the split against the source amounts before release. |
| Communication | Presents the verified amounts, drafts and audio summary. |

In this simulation, Cedar Health pays ₹1,43,392.68 of ₹1,64,325.20. Harbour Care pays the remaining ₹20,932.52. The estimated patient share is ₹0. Other schedules can produce a different split.

These are seven software roles in a [LangGraph workflow](claimdesk/guided.py). A typed question can skip document processing. The policy library, bill checker and workplace review have their own flows.

### What runs behind the interface

- **Policy retrieval** combines local MiniLM embeddings with keyword search inside one PDF edition. The original page is available for verification. [Retrieval code](claimdesk/policy.py) · [Question answering](claimdesk/policy_qa.py)
- **Optional Gemini explanations** require explicit permission for each request. The server verifies quoted passages. If verification fails, the current local search result remains available. [Privacy and processing](docs/RECORDS.md)
- **Money** is calculated in Python using integer paise. Model text cannot change the totals. [Calculation](claimdesk/finance.py) · [Independent checks](claimdesk/benefits.py)
- **Local application** uses React and TypeScript, FastAPI, SQLite, PyMuPDF and Tesseract. [API contracts](docs/API_CONTRACTS.md) · [Testing and limitations](docs/PORTFOLIO_EVIDENCE.md)

## Run locally

Use Python 3.12, Node 22.12 or newer compatible with Vite 7, npm, English Tesseract and Google Chrome for browser tests. Windows was verified with Node 22.19. Tesseract can be on PATH, under Program Files or set via TESSERACT_CMD. On Linux install English Tesseract data, DejaVu Sans and libgomp using the system package manager. Linux execution remains unverified.

Clone the repository once and enter the project folder.

```sh
git clone https://github.com/Mohit-Jain-God/ClaimDesk---Insurance-claiming-ai-agentic-sytsem.git claimdesk
cd claimdesk
```

### Windows PowerShell

```powershell
py -3.12 -m venv .venv
. .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
npm --prefix frontend ci
python -m samples.setup_embeddings
python -m claimdesk.public_policies
npm --prefix frontend run build
.\scripts\start.ps1 -Offline
```

### Linux

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-dev.txt
npm --prefix frontend ci
python -m samples.setup_embeddings
python -m claimdesk.public_policies
npm --prefix frontend run build
CLAIMDESK_LIVE=0 sh scripts/start.sh
```

Open [ClaimDesk on localhost](http://127.0.0.1:8000/). Start with **Ask about a policy** or **Run sample case**. For workplace access, the first user sets up the insurance operations account. [See the role setup](docs/GROUP_INSURANCE.md).

The first model setup downloads public weights. The next command downloads and verifies the three public editions. Ordinary local estimates can run without either command. Policy search and its tests require the model. SQLite initializes automatically. Start one worker and rebuild after frontend changes. Use the built app on the same loopback origin as the API.

The launchers read optional Gemini settings from .env on the server. Use -Offline in PowerShell to disable live calls. Use `requirements.txt` for the app alone. The development file adds Hypothesis and its sortedcontainers dependency for reproducible financial tests. See [optional model configuration](docs/INTELLIGENCE.md) and [.env.example](.env.example). Never put keys in React.

## Verify the examples

With the records launcher running on port 8000, use a second PowerShell terminal in the repository root.

```powershell
. .\.venv\Scripts\Activate.ps1
$env:CLAIMDESK_RECORDS_TEST = '1'
$env:CLAIMDESK_URL = 'http://127.0.0.1:8000'
npm --prefix frontend test -- --project=desktop records.spec.ts guided.spec.ts support.spec.ts -g "records workspace|Choose wording|Choose a task"
```

For the workplace flow, follow the [manual account walkthrough](docs/GROUP_INSURANCE.md). The [automated workplace test](frontend/tests/group.spec.ts) requires a separate disposable workspace on port 18147 with public policies indexed and no existing accounts.

Use fictional inputs on a trusted computer. Keep secrets in the server environment and keep local records out of Git. See the [security review](docs/SECURITY_REVIEW.md) before considering a shared deployment.

[Start here](START-HERE.md) · [Engineering evaluation](docs/STAGE_5_EVALUATION.md) · [Archived case workspace and reports](docs/ARCHIVED_DEMO.md)
