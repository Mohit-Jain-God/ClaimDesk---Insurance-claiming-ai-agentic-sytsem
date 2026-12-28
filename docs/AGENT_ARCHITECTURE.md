# Stage 3 architecture

ClaimDesk is one local FastAPI process. The React app submits a case and polls its status. A compiled LangGraph StateGraph makes conditional transitions, including a fan-out when identifiers and treatment are already available. The two branches update different channels, and a shared join waits for both. When membership depends on a document, the join resolves the extracted fields before lookup. Date or treatment changes trigger fresh checks. The graph never accepts a caller-supplied state or an executable path.

```mermaid
flowchart TD
  A[Supervisor] -->|uploads| B[Document intelligence]
  A -->|known inputs or edition| C[Insurance and policy]
  A -->|no external evidence| J[Join]
  B --> J
  C --> J
  J -->|clinical request| D[Medical coding]
  J --> E[Critic checks evidence]
  D --> E
  E -->|costs| F[COB]
  E -->|nonfinancial| G[Critic release gate]
  F --> G
  G -->|independent mismatch| F
  G -->|pass| H[Communication]
  E -->|gap| I[Hold or interrupt]
  G -->|budget exhausted| I
  I -->|correction| A
```

There are seven roles. Join, pause and hold are graph controls. Insurance handles both mock data and the separate indexed wording path. A policy question skips calculation. A checklist can run with no provider lookup. A saved explanation reads the validated result directly. Communication builds each letter, chart data and speech text from the same released result. Medical suggestions require an operator reference and remain subject to human review.

The local supervisor uses Stage 2 intent extraction plus action dependencies in planning.py. With explicit consent the supervisor can use Gemini to classify intent and propose allowed actions. The seven prompt files are combined by provider.py for that planning call. Specialists execute code locally. The model sees only the question, upload presence and retry ordinal. It cannot select a file, issuer response, arithmetic parameter or arbitrary executable. Invalid proposals are retried within budget and otherwise held. No model is needed for local runs.

LangGraph provides [conditional edges and parallel supersteps](https://docs.langchain.com/oss/python/langgraph/graph-api). Its SQLite adapter persists [thread checkpoints](https://docs.langchain.com/oss/python/langgraph/persistence). The [interrupt protocol](https://docs.langchain.com/oss/python/langgraph/interrupts) resumes a case on the same thread. Both packages are pinned in requirements.txt. The graph uses synchronous SQLite and the standard FastAPI worker pool. No queue service is needed.

See [state](WORKFLOW_STATE.md), [tools](TOOL_REGISTRY.md), [insurance](INSURANCE_API.md), [math](COB_CALCULATIONS.md), [review](VALIDATION_RULES.md), [corrections](HUMAN_IN_THE_LOOP.md) and [measurement](EVALUATION.md).
