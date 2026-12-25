# Start using ClaimDesk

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

