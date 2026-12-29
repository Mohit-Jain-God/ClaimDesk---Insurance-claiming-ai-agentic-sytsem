# ClaimDesk AI

**A health insurance assistant for employees and claims officers.** ClaimDesk reads hospital documents, finds the relevant policy pages and checks how much of the bill is still unexplained. An officer can review the evidence and respond when the answer depends on missing plan details.

[Download the captioned tour](https://raw.githubusercontent.com/Mohit-Jain-God/ClaimDesk-AI/main/docs/assets/reliability/tour.mp4) · [Explore six scenarios](docs/DEMO_SCRIPT.md) · [View the sample PDF](docs/assets/reliability/draft.pdf) · [Listen to the summary](https://raw.githubusercontent.com/Mohit-Jain-God/ClaimDesk-AI/main/docs/assets/reliability/summary.wav) · [Run locally](#run-locally)

[![Screen recording of ClaimDesk handling a pending cashless request, conflicting records, two insurance plans, a hospital balance, a refusal and an officer review](docs/assets/reliability/preview.gif)](docs/DEMO_SCRIPT.md)

*Recorded in Chrome with fictional patients and payments. [Still screenshots](docs/DEMO_SCRIPT.md) are available for every example. The public policy wording is real. This independent prototype cannot access an insurer account, confirm a member’s balance, approve a claim or submit one.*

## Why does the hospital want another ₹15,000?

The final bill is ₹2,00,000. The hospital received ₹1,70,000 from the insurer and ₹20,000 from the patient. **That leaves ₹10,000 due.** ClaimDesk flags the extra ₹5,000 and prepares a question the patient can take to the billing desk.

![Hospital reconciliation showing ₹10,000 outstanding and ₹5,000 more requested than the entries explain](docs/assets/reliability/balance.png)

There are two different questions here. The **hospital** can explain the extra amount requested. The **insurer** can explain why it paid ₹1,70,000 against ₹1,95,000 of eligible expenses. An approval alone never counts as a payment.

## Try a hospital problem in under a minute

After [setup](#run-locally), open **Home → Explore demo**. The exercises use the same application endpoints as the corresponding workflows. You can change the inputs without creating an account.

| Situation | What ClaimDesk does | See the result |
|---|---|---|
| Emergency admission | Follows up on a pending cashless request and prepares a message for the hospital desk. | [Hospital guidance](docs/assets/reliability/pending.png) |
| Two insurance policies | Calculates each simulated contribution, checks the arithmetic and generates drafts and speech. | [Cost breakdown](docs/assets/reliability/agents.png) |
| A balance that looks wrong | Compares actual payments and deposits with the hospital’s request. | [Balance check](docs/assets/reliability/balance.png) |
| Cashless declined | Identifies the reason in the letter and prepares a request for clarification. | [Letter review](docs/assets/reliability/declined.png) |
| Officer review | Retrieves policy evidence and asks for the missing terms before a human replies. | [Practice review](docs/assets/reliability/review.png) |
| Conflicting reports | Withholds the estimate when the documents disagree and reruns the checks after correction. | [Conflict](docs/assets/reliability/conflict.png) → [Verified split](docs/assets/reliability/verification.png) |

[Desktop home](docs/assets/reliability/home-1366.png) · [Mobile home](docs/assets/reliability/home-390.png) · [Mobile hospital guidance](docs/assets/reliability/pending-360.png) · [All 30 user journeys](docs/PRODUCT_JOURNEYS.md)

## From employee question to officer review

### 1. An employee asks about a planned procedure

> Does a waiting period or exclusion apply to hip replacement?

Neel's workplace plan shows a ₹3,50,000 limit. The uploaded invoice shows ₹17,352.25. Neither figure tells him whether a waiting period applies. ClaimDesk checks the policy edition assigned by his employer, points to pages 32–33 and suggests asking when his continuous cover started and whether the employer obtained a waiver.

**His share stays unknown.** The app can find the clause, but the employer's terms and the insurer's decision are still missing. Neel chooses to send the question for review.

![Employee result showing the reported cost, the policy limit, an unknown share and the question to ask the benefits team](docs/assets/reliability/employee.png)

### 2. The officer checks the evidence and replies

The officer receives the question, reported cost and policy references together. **Check first** highlights the missing coverage dates and possible waiver. The officer can open the cited pages, revise the draft and confirm the evidence before posting. Editing the reply clears that confirmation.

![Insurance officer reviewing the same question, the first item to verify and an editable response with policy references](docs/assets/reliability/officer.png)

Private checks stay out of the queue. When an employee requests a review, the original uploads stay out of it too. HR manages enrollment and has no access to the review queue. The employee can refresh **My review requests** to read the response.

[Reproduce the handoff with three local accounts](docs/GROUP_INSURANCE.md) · [Read the desktop test](frontend/tests/group.spec.ts)

## How the seven agents work

On **Home**, expand **See how the seven agents check a sample case** and select **Run sample case**. This runs the guided coverage workflow on two synthetic PDFs and two mock plans. Select a role to see its finding and timing.

![All seven roles completed with the independent reconciliation result selected](docs/assets/reliability/verification.png)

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

For a personal comparison, open **Statement calculator**. If both plans allow either order and you have a written estimate for each one, enter the two pairs of payments. ClaimDesk compares the remaining amounts using those figures. It cannot verify that the order is allowed.

### What runs behind the interface

- **Policy retrieval** combines local MiniLM embeddings with keyword search inside one PDF edition. The original page is available for verification. [Retrieval code](claimdesk/policy.py) · [Question answering](claimdesk/policy_qa.py)
- **Optional Gemini explanations** require explicit permission for each request. The server verifies quoted passages. If verification fails, the current local search result remains available. [Privacy and processing](docs/RECORDS.md)
- **Money** is calculated in Python using integer paise. Model text cannot change the totals. [Calculation](claimdesk/finance.py) · [Independent checks](claimdesk/benefits.py)
- **Local application** uses React and TypeScript, FastAPI, SQLite, PyMuPDF and Tesseract. [API contracts](docs/API_CONTRACTS.md) · [Testing and limitations](docs/PORTFOLIO_EVIDENCE.md)

## What the evaluation showed

The [250-case evaluation](docs/FINAL_EVALUATION.md) uses a fixed development and holdout split. These results measure synthetic examples and selected public policy pages. No live Gemini or insurer calls were used.

| Check | Result | Scope |
|---|---:|---|
| Policy page Recall@5 | 52/53 | 50 questions about one PRUHealth Group edition |
| Verified citations | 88/88 | Quotation, PDF page and edition matched |
| Amount and monetary role | 40/40 | Includes lakhs, deposits and approvals |
| Financial checks | 30/30 | 20 payment and order cases, 10 settlement cases |
| Unsafe estimates withheld | 40/40 | Multiple services or conflicting evidence |
| Exact scanned amounts | 30/30 | Synthetic layouts with one repeated test amount |

Two cases illustrate the limits. Search missed the labelled room-rent page. The treatment recognizer also failed to identify both services in “chemotherapy with radiation”, although it still withheld the estimate.

[Technical architecture](docs/AI_ARCHITECTURE.md) · [Policy retrieval](docs/POLICY_RETRIEVAL_EVALUATION.md) · [Financial validation](docs/FINANCIAL_VALIDATION.md) · [Business case](docs/BUSINESS_CASE.md) · [Limitations](docs/KNOWN_LIMITATIONS.md)

## Run locally

Use Python 3.12, Node 22.12 or newer compatible with Vite 7, npm, English Tesseract and Google Chrome for browser tests. Windows was verified with Node 22.19. Tesseract can be on PATH, under Program Files or set via TESSERACT_CMD. On Linux install English Tesseract data, DejaVu Sans and libgomp using the system package manager. Linux execution remains unverified.

Clone the repository once and enter the project folder.

```sh
git clone https://github.com/Mohit-Jain-God/ClaimDesk-AI.git claimdesk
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

Open [ClaimDesk on localhost](http://127.0.0.1:8000/). Start with **Ask about a policy** or **Explore demo**. For workplace access, the first user sets up the insurance operations account. [See the role setup](docs/GROUP_INSURANCE.md).

The first model setup downloads public weights. The next command downloads and verifies the three public editions. Ordinary local estimates can run without either command. Policy search and its tests require the model. SQLite initializes automatically. Start one worker and rebuild after frontend changes. Use the built app on the same loopback origin as the API.

The launchers read optional Gemini settings from .env on the server. Use -Offline in PowerShell to disable live calls. Use `requirements.txt` for the app alone. The development file adds Hypothesis and its sortedcontainers dependency for reproducible financial tests. See [optional model configuration](docs/INTELLIGENCE.md) and [.env.example](.env.example). Never put keys in React.

### Optional Gemini mode

Keep the key and model in a private root `.env` file using [.env.example](.env.example) as a template. After local setup, use the following commands in PowerShell.

```powershell
$env:CLAIMDESK_LIVE = '1'
.\scripts\start.ps1 -Port 8021
```

Open the [policy library on port 8021](http://127.0.0.1:8021/#library), select the edition, enter a fictional question and opt in for that request. The server checks the returned quotes against the selected pages. A configured provider still needs a valid key, model access and available quota.

## Verify the examples

With the records launcher running on port 8000, use a second PowerShell terminal in the repository root.

```powershell
. .\.venv\Scripts\Activate.ps1
$env:CLAIMDESK_RECORDS_TEST = '1'
$env:CLAIMDESK_URL = 'http://127.0.0.1:8000'
npm --prefix frontend test -- --project=desktop records.spec.ts guided.spec.ts support.spec.ts reliability.spec.ts --timeout=90000
```

For the workplace flow, follow the [manual account walkthrough](docs/GROUP_INSURANCE.md). The [automated workplace test](frontend/tests/group.spec.ts) requires a separate disposable workspace on port 18147 with public policies indexed and no existing accounts.

Use fictional inputs on a trusted computer. Keep secrets in the server environment and keep local records out of Git. See the [security review](docs/SECURITY_REVIEW.md) before considering a shared deployment.

[Start here](START-HERE.md) · [Engineering evaluation](docs/FINAL_EVALUATION.md) · [Archived case workspace and reports](docs/ARCHIVED_DEMO.md)
