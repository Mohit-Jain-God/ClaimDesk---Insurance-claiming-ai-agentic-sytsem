# Stage 3 work log

The feature/agentic-orchestration branch starts at 45f7280 with the uncommitted Stage 2 working tree. The ignored local-output/pre-stage3-45f7280.zip preserves the 47 changed or new Stage 2 source files. Excluded credentials and runtime data remain local. No history edits.

M1 audit found the assessment function and local document, coding, intent and policy services. The source has no insurer membership or benefit schedules. Versioned synthetic assumptions are required. The existing dashboard uses a segmented bar. No existing Sankey, graph or letter renderer was found.

## Milestones and files

- M1 passed 146 baseline tests. requirements.txt adds LangGraph 1.3.6 for graph execution and langgraph-checkpoint-sqlite 3.2.0 for thread persistence with their pinned dependencies.
- M2–M6 implemented in claimdesk/planning.py, capabilities.py, workflow.py and cases.py. api.py registers the endpoints. provider.py combines seven role prompts from prompts/ for optional planning.
- M7–M10 implemented for the synthetic campus profile in insurers.py and benefits.py. The 60 focused finance checks passed. A fresh 98,000 INR MRI case reconciled to 83,700 plus 14,300. Real-product ordering remains blocked on reviewed terms.
- M11–M12 implemented in review.py, workflow.py and cases.py. tests/test_orchestration.py, test_case_guards.py and test_coordination.py exercise local and mocked paths.
- M13–M14 implemented through the case event log, frontend/src/main.tsx, Coordination.tsx, coordination.css and frontend/tests/coordination.spec.ts. The original dashboard and intelligence workspace remain available.
- M15–M16 delivered through tests/measure_stage3.py, the linked [architecture](AGENT_ARCHITECTURE.md) and supporting guides, README, TASKS, PROGRESS, AGENTS.md and four new or updated engineering skills.

## Verification from the repository root

Use Python 3.12 in .venv with Tesseract installed. Run python -m pip install -r requirements.txt. Follow the README to populate the local embedding cache and demo index. Start the backend after the frontend build with python -m uvicorn claimdesk.api:app --host 127.0.0.1 --port 8000 --no-access-log. The optional ignored .env can be loaded with --env-file .env. Use only one server worker.

| Command or check | Final observed result |
| --- | --- |
| python -m pytest -q --tb=short | 237 passed in 72.67 seconds |
| python -m pytest -q -s tests/measure_stage3.py | 1 passed, [ten local cases](EVALUATION.md) |
| npm --prefix frontend run build | Passed, Lucide client directive warnings |
| npm --prefix frontend test | 12 passed in desktop and mobile Chrome |
| ruff check claimdesk samples tests and ruff format --check claimdesk samples tests | Passed, 42 files formatted |
| python -m pip check | No broken requirements |
| Git and file audit | No staged files, missing Stage 2 files, detected secret patterns or generated output in changes. Ten skill headers validated. |

Nine additional negative tests initially failed. Fixes covered unsupported wording, treatment conflicts, old invoice dates, loss of conflicting evidence, disclosure of missing benefits, misuse of an edition, unauthorized draft intent, abandoned jobs and ambiguous totals. No tests remain failing.

An independent HTTP smoke test created a 79,432.01 INR MRI case for M108. It waited for a missing schedule both before and after an actual server restart. Supplying S108 resumed revision 1. Harbour paid 55,945.61 and Cedar paid 23,486.40. Reposting revision 0 returned 409. Home returned HTTP 200.

## Boundaries and next action

Current milestone is M16 handoff. Local campus workflows are ready for Stage 4 UI work. No pre-existing verified product contract establishes selectable order or payment rules. Before enabling product estimates, obtain a reviewed schedule and applicable priority clause, add independent test vectors and implement only the documented scenarios. Live Stage 3 planning remains unmeasured. No external document transfer was authorized. Local speech requires an installed voice and was not independently played. Labelled document batches cover one member and one bill. A corrected upload replaces the set. Paused cases resume after restart, interrupted active jobs fail safely.

Suggested Git sequence after separate review and authorization of the earlier Stage 2 changes

1. feat: add synthetic insurance schedules and independently verified campus coordination
2. feat: orchestrate permissioned claim workflows with persistent clarification
3. feat: show case progress and validated per-member estimates
4. test: exercise recovery and measure local workflow accuracy
5. docs: document orchestration rules and Stage 3 verification

Keep associated unit tests with each implementation. No files were staged, committed or pushed during Stage 3.
