# Group insurance on one computer

Start ClaimDesk with the usual PowerShell command `./scripts/start.ps1`. Open [Group insurance](http://127.0.0.1:8000/#group). The first local user creates the insurance operations administrator. There are no default sign-ins, clients, employees or payment amounts. Do this first on a trusted machine. Keep the password safe. This local version has no password recovery or email verification.

## Walk through the three roles

Use three **separate browser profiles** to keep the accounts signed in together. Tabs in the same profile share one account. Alternatively, copy an invitation, sign out, then choose **Use invitation** on the same computer. Use a different email for each role. Test with non-identifying records. No messages leave your computer.

1. **Insurance operations** — Choose **Create administrator**. Enter the employer and HR administrator email. Match the exact product and edition on the issued group schedule, then enter the group reference and date range. Select PRUHealth Group only when the schedule actually names that product. Leave an unconfirmed sum insured blank. Schedule notes are visible to all members. Never include member details there. Check everything before saving. The current version supports one fixed schedule per employer. Copy the HR code.
2. **HR** — Open **Use invitation**. Enter the HR email, code and a new password. Register an employee using the name and member ID printed on the enrollment record. For a batch, save a worksheet as CSV UTF-8 with headers `name,email,member`. Keep IDs as text. Preview the names, emails and IDs and confirm. Up to 100 employees can be added at once. A duplicate rolls back the whole batch. Copy each code while visible. Expand an employee row to register a dependent with a distinct member ID. Disabling employee access ends their local sessions and blocks access to dependent records. It does not change an insurer policy.
3. **Employee** — Activate with the employee email and code. Select the enrolled person and treatment date. Ask a question in your own words or enter a treatment. Add a hospital estimate or bill if available. The server selects the assigned edition. Open the cited pages and compare them with the employer schedule. Schedule notes are displayed separately. For one completed settlement, enter the full hospital cost, eligible amount and confirmed payment to calculate your share. An available balance cannot be inferred from a sum insured.
4. **Review** — A private check creates no review record. To request a response, tick **Request a review from insurance operations** before submitting. The local queue includes enrollment identity, employer reference, treatment, date, question, hospital cost when available and cited page references. It omits the files, extracted document fields, settlement figures and drafts. In the administrator profile choose **Refresh**, inspect the schedule and citations, then post a response. Select **Refresh** as the employee to read the reply above the original result or in **My review requests**. Sharing resets after each successful check. HR has no queue access.

Each invitation lasts 48 hours and works once. If a pending code is lost, expand the company or employee and replace the invitation. This invalidates the old code. Account sessions expire after eight hours. For private handling, close all shared browser sessions after the walkthrough.

## What an employee can do privately

Enter a date within the group schedule. Try “I’m in hospital and haven’t paid yet. Can insurance pay the hospital directly?” Leave **Treatment** blank for a general question. Select **Check assigned policy**. Start with the suggested action and the question you can copy for the hospital, insurer or benefits team. Read the highlighted finding first. Expand **More policy details** for the other findings when available. Edit the question to describe a bill you have already paid and run it again to see reimbursement guidance. Sharing with the officer is optional.

The workflow uses explicit statements before local semantic matching. Similarity can suggest a topic but cannot confirm a hospital stay or payment. A deposit alone does not count as a paid final bill. The app separates clinic care, day care and admissions when the wording is clear. Ambiguous wording can require clarification. A member can correct a suggestion with **Edit treatment**.

| Question | What ClaimDesk can check | Information still needed for a decision |
| --- | --- | --- |
| Does my plan apply? | Enrollment record, group dates, assigned policy wording and relevant sections | Issued schedule and endorsements, selected options, continuity, live member status |
| Can the hospital bill the insurer directly? | Cashless instructions, member ID requirements when cited, a question for the insurance desk | Current hospital network and the insurer’s written authorisation |
| How much will I pay? | Reported cost, recorded sum insured, verified arithmetic on entered settlement figures | Available balance, eligible line items, exclusions, cost sharing and actual authorisation |

Additional public disease names cannot supply these private data. Keep private schedules and member records out of the shared policy index.

## What happens outside ClaimDesk

An employee needs to know who acts next and which figures can change. ClaimDesk can explain the usual handoffs, find policy evidence and help the employee ask for the missing confirmation. Its diagrams describe typical steps. They do not show a live claim.

| Situation | What the employee needs | What to look for in the result |
| --- | --- | --- |
| In hospital, payment pending | Ask the hospital insurance desk if the request was sent and obtain the reference | Cashless instructions, supporting records and a question to copy |
| Initial approval received | Ask when the hospital submitted the final bill and get a breakdown of any amount owed | Follow-up wording for the existing request. Initial approval can change. |
| Already paid | Collect receipts and ask the claims team where and when to submit | Reimbursement checklist, submission details to confirm and settlement follow-up |
| Settlement statement in hand | Compare the insurer payment with the total bill and any deposit already paid | Expand **Add a bill or settlement statement**. Enter the verified amounts. The resulting split describes the total personal share. The hospital receipt determines what remains unpaid. |

[Prudential Health India’s claims guide](https://www.prudentialhealth.in/how-to-claim) describes the hospital and insurer handoff. [Medi Assist’s patient FAQ](https://blog.mediassist.in/wp-content/uploads/2025/05/Medi-Assist-Frequently-Asked-Questions-FAQs-for-Patients-Hospitals-Helpdesk.pdf) distinguishes provisional approval from the discharge decision. [Care’s group insurance guide](https://www.careinsurance.com/corporate-insurance/group-health-insurance) describes both direct settlement and reimbursement. Use the assigned edition and issued schedule for individual requirements.

Two personal accounts informed the wording. One family described [uncertainty about final approval](https://www.reddit.com/r/indiahealthinsurance/comments/1rzovw5). Another described [unexpected charges after a hospital estimate](https://www.reddit.com/r/Insurance/comments/1p642mz). Treat these as examples of confusing handoffs, never as policy rules or evidence of how often this happens.

## Investigate an open review

In **Insurance operations**, the **Coverage review queue** shows open requests first. Select **Review with AI** beside a request. Existing requests work without another upload. Only the employee's shared details are shown. The original upload stays private.

1. Read the employee's question and **Check first**. A hospital awaiting final approval needs a different follow-up from a clinic visit or a paid bill.
2. Expand **Policy evidence** and **View evidence** to check the quoted pages. A procedure can appear in an exclusion or limit. Check **Plan and remaining checks** against the signed schedule, endorsements and enrollment history. A schedule date alone cannot establish continuous membership.
3. Open **How AI checked this** if you need to trace the searches. Local MiniLM ranks wording and helps identify questions. The workflow can check general benefits when a diagnosis is absent. Fixed rules compose a short draft. No remote model runs here.
4. Edit the reply, check the confirmation box and select **Post response** to close this review. Editing or reopening requires confirmation again. Closing without posting keeps your edits only while the queue stays mounted. Select **Resume review** to reopen and check the policy again. If research fails, retry or write a manual response after checking the policy.

For example, when a named illness has no direct match, **Policy evidence** can still show the inpatient and outpatient sections. Ask about the care setting, treatment dates and payment status before choosing the claim route. Check the table columns for that route. The document summary is a starting list. Never request bank data or identity documents in the reply field. Verify contact information on the current certificate.

The lookup can miss synonyms, unusual layouts and headings outside the search window. Nearby wording can concern another benefit. Always verify the clause in context. The application never infers coverage, remaining balance or an approval from these findings.

## Limits

- This is an independent local workflow. It does not connect to an insurer enrollment system, check live benefit utilization, issue approval or send a claim. The group review uses the existing local LangGraph workflow and exact policy edition. No Gemini request is needed. The general user tools and optional simulations remain available separately.
- General policy PDFs remain in the shared policy library. Never index a private company schedule or patient file there. If a public edition is missing see [policy setup](RECORDS.md#find-your-policy).
- Accounts, roster entries, schedule notes and explicitly requested reviews persist in `local-output/records/groups.sqlite`. The database is local and not encrypted by ClaimDesk. File-system access can expose this data. Only passwords and invitation/session secrets have one-way storage. Do not use this local setup for production patient data or expose it publicly.
- The company schedule and enrollment are operator-supplied. The software checks identifiers where readable and dates against the assigned schedule. A missing field, a policy wording match or a user's assertion cannot establish live entitlement. Consult authorized records before acting.
