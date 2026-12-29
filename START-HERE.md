# Start using ClaimDesk AI

[Watch the captioned demo](https://raw.githubusercontent.com/Mohit-Jain-God/ClaimDesk-AI/main/docs/assets/reliability/tour.mp4) or [browse the six examples](docs/DEMO_SCRIPT.md) without installing anything. For a fresh checkout, follow the [installation steps](README.md#run-locally).

Run `./scripts/start.ps1` in PowerShell from the project folder and open [Home](http://127.0.0.1:8000/). Use fictional records only.

## First visit

Open [Explore demo](http://127.0.0.1:8000/#demo). Choose **A balance that looks wrong**, inspect the fictional numbers, confirm them and choose **Reconcile payments**. The hospital is asking for ₹5,000 more than the figures explain. Try changing the deposit and calculate again. For the document workflow try **Conflicting reports**. See [the three-minute demo](docs/DEMO_SCRIPT.md).

## Ask about a policy

Choose [Ask about a policy](http://127.0.0.1:8000/#library) to start without an account, bill or medical code. Select the plan and version on the policy schedule. Try **Reimbursement**, then **Search policy**. Read the next step and open the cited page to check it. Use **Edit question** to change the wording or type a new question below the answer. Gemini is optional and requires permission for each request.

## Workplace sign-in

Choose **Workplace sign-in** on Home. With an invitation, select **Use invitation**, enter the invited email and code, and choose a password. Returning users select **Sign in**. Employees can start with **Already paid** and edit the suggested question. Leave **Request a review** unchecked to keep the check private.

Open [Group insurance](http://127.0.0.1:8000/#group). Create the first insurance operations account, select the issued plan edition for a company and invite HR. Copy each invitation code before signing out. HR can enroll employees and dependents. Employees can check their assigned wording privately or request a local review. Follow the [three-account walkthrough](docs/GROUP_INSURANCE.md) for the complete handoff and limits.

## Try a discharge check

1. Open [I have a hospital bill](http://127.0.0.1:8000/#bill). Enter the amount requested at the desk if you know it. Otherwise leave it blank.
2. Upload the final bill first. For this workspace, try the [fictional invoice](samples/interview/discharge.pdf). You can also attach separate receipts if the payments are missing from the bill. Use one patient and one visit. Avoid repeating the same payment.
3. Optionally paste a message such as “Please supply the discharge summary by 14 January 2027.” Choose **Check my bill**. Compare the source lines on the right with the originals. The example leaves ₹37,400 after the deposit and the recorded insurer payment. Change the requested amount to ₹40,000 and rerun to see the ₹2,600 difference.
4. Edit the question for the billing desk. Follow **See message and next steps** for insurer questions. Print the report or download the editable reply. Nothing is submitted.

An approval alone leaves the payment unconfirmed. Ask for a statement showing credits actually received. Refunds, repeated amounts and conflicting records need manual review.

For a message alone, open [I heard from my insurer](http://127.0.0.1:8000/#rejection). Upload one letter or paste its text. Check quoted dates and reasons against the full message.

For the seven-role demo, expand **See how the seven agents check a sample case** on Home and choose **Run sample case**. It reads two fictional PDFs and checks two sample policies. Open **How we checked this** on a coverage report for findings and elapsed time. These are local software roles in a LangGraph workflow. Bill checks and letter review use separate local rules. No case runs on page load.

## Check a photographed bill summary

Open [Check a bill](http://127.0.0.1:8000/#bill). Use a fictional single-page INR bill and keep the full receipts section and amount column in the photo. Select **Check my bill**. Compare the figures to the original using **Enlarge**. A receipt total can include payments from different sources. It does not establish an insurer contribution.

If the scan is unclear, use **Enter printed totals**. Copy the overall bill total above the receipts, the total below the receipt rows and the outstanding amount. Leave the optional requested amount blank unless you want to compare a separate request. Click **Compare totals**. This checks only your entries. It does not override a hold on the uploaded file.

## Check treatment coverage

Open [Check coverage](http://127.0.0.1:8000/#check). Start with the plan that covers the person receiving treatment.

1. In **My policies**, match the insurer, product and UIN on the policy schedule. Add the second plan if applicable. If the payment order is unclear, choose **I haven’t confirmed the order**.
2. Select **Continue to treatment**. Ask a question, type the treatment or attach a hospital estimate. Check one expense at a time.
3. Select **Check coverage**. Open the quoted policy pages to review them with the insurer. A personal estimate requires the full bill and confirmed benefit amounts. ClaimDesk has no access to insurer accounts and cannot submit a claim.

**Want a walkthrough without personal records?** Choose **Try sample plans**, select Cedar Health and add Harbour Care. Choose Cedar as the employee plan. Continue to treatment and click **Use a fictional estimate and report**. Enter 19 May 2026 and leave the treatment and amount blank. Select **Check coverage** to see the split, play the summary and download draft letters. These plans and documents are fictional.

After initial [setup](README.md#run-locally), start the app from the project folder with `./scripts/start.ps1`. The [records guide](docs/RECORDS.md) covers source documents, download checks, optional Gemini calls, local storage and verification.

## Archived teaching workspace

The following materials describe an isolated fictional demonstration. Its case history, insurer fixtures and sample records are unavailable in the standard records workspace.

Try the [two-patient household demo](docs/HOUSEHOLD_DEMO.md) to see the three original records, both insurer calculations, four separate drafts and the spoken summary.

For the current demonstration, open the [three-minute script](docs/DEMO_SCRIPT.md), [recorded offline run](docs/assets/offline-walkthrough.webm) and [Stage 5 handoff](docs/STAGE_5_HANDOFF.md). The walkthrough uses the fictional files in [samples/interview](samples/interview).

Follow [README.md](README.md) to install dependencies, build the frontend and run the local server. Open the home page, choose a sample, submit a cost question and expand the calculation. To test a recovery, upload a synthetic statement with only the eligible amount, then fill the missing plan benefits and submit again.

Read [the current progress](docs/PROGRESS.md) before choosing a milestone and [the backlog](docs/TASKS.md) for acceptance criteria. The original starter prompts below are preserved as historical examples.

## Original starter guidance

1. Extract the archive and open the folder containing AGENTS.md in VS Code. When adding it to an existing repository, compare and merge matching files first. Include the hidden .agents directory.
2. For a new folder, use Source Control → Initialize Repository. Review and commit the starter files, then create a branch such as feat/secondary-payment.
3. Start a new Codex conversation in the workspace root. Paste the first prompt below. Check that Codex identifies the rule for secondary payment and the test data boundary.
4. Implement one milestone at a time. Run the commands yourself at least once. Review every changed file in Source Control. A new conversation can review the diff before you commit.
5. Make a focused commit, open a pull request on your own repository if using GitHub, review checks and merge completed work. Never upload credentials, patient data or other candidates' submissions.

## First prompt

> Read AGENTS.md, docs/milestones.md and docs/assessment.md. No edits yet. Explain milestone 1 with one worked example. Identify the proposed function contract, the files you would touch, the failure cases and how you would verify the results. Call out unknowns rather than inventing insurance rules.

## Build prompt

> Implement milestone 1 only. Use Python and pytest. Write tests against the supplied fixtures first, run them, then implement and rerun. Add one unseen boundary test. Record the smallest reproducible setup and test commands. Keep expected values unchanged. Show the changed files, exact commands, failures, final results and any remaining limitations. Do not commit or push.

## Review prompt for a fresh chat

> $review-claim-change Review the changes for milestone 1, including untracked files. Do not edit anything. Look for a counterexample even if tests pass. Give the file, function, failing input and impact of each finding. Explain one design decision I should be able to defend in an interview.

If the skill is missing in the Codex IDE extension, confirm .agents/skills/review-claim-change/SKILL.md exists, restart the session and check /skills. You can also ask Codex to read that path directly.

## Repeatable task template

> Goal and user outcome — ...
> Read these files — ...
> Scope and exclusions — ...
> Examples and expected outcomes — ...
> Verification commands and evidence — ...
> If blocked, explain what is missing and continue independent checks.

## Handoff after a milestone

Record the working feature, commands that passed, any failures, open decisions and next smallest deliverable in the PR or a short progress note. Keep AGENTS.md for stable rules. When a bug recurs, add a failing test first. Add a project rule if it would prevent another class of mistakes.

Official references
- https://learn.chatgpt.com/docs/agent-configuration/agents-md
- https://learn.chatgpt.com/docs/build-skills
- https://learn.chatgpt.com/guides/best-practices

