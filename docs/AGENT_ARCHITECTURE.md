# Stage 3 architecture

## Guided coverage in the records workspace

`claimdesk/guided.py` implements the seven logical roles for the stateless records launcher. The local supervisor applies intent and dependency rules from `planning.decide` within the coverage task. With files, document intelligence reads them first. Documented code extraction and insurance checks can then run in the same LangGraph superstep, writing separate channels. Coding reports only codes printed on the records and cannot change benefits. Without files the supervisor validates typed inputs and skips document and coding work.

The insurance result and available evidence determine whether cost coordination is allowed. The critic checks either the scope of a nonfinancial report or the candidate ledger against source amounts before communication can release a result. The UI receives role status events from the graph. No durable thread, autonomous retries or live planning calls are created by this endpoint. A user correction starts a fresh check. The separate bill and rejection tools do not run this graph.

## Archived case workspace

ClaimDesk is one local FastAPI process. The React app submits a case and polls its status. A compiled LangGraph StateGraph makes conditional transitions. With uploads, benefits can run in parallel when member, treatment and service date are explicit. An edition lookup can also run independently. The branches update separate channels and join before review. When documents can supply missing benefit inputs the join resolves them before lookup. Corrections trigger fresh checks. The graph never accepts a caller-supplied state or executable path.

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

There are seven roles. Join, pause and hold are graph controls. Insurance handles both mock data and the separate indexed wording path. A policy question skips calculation. A checklist can run with no provider lookup. A saved explanation reads the validated result directly. Communication builds each letter, chart data and speech text from the same released result. Coding uses an operator reference when configured. Otherwise two narrow [physiotherapy patterns](HOUSEHOLD_DEMO.md#review-only-code-references) can supply review-only candidates. No suggestion changes the ledger.

The local supervisor uses Stage 2 intent extraction plus action dependencies in planning.py. With explicit consent the supervisor can use Gemini to classify intent and propose allowed actions. The seven prompt files are combined by provider.py for that planning call. Specialists execute code locally. The model sees only the question, upload presence and retry ordinal. It cannot select a file, issuer response, arithmetic parameter or arbitrary executable. Invalid proposals are retried within budget and otherwise held. No model is needed for local runs.

LangGraph provides [conditional edges and parallel supersteps](https://docs.langchain.com/oss/python/langgraph/graph-api). Its SQLite adapter persists [thread checkpoints](https://docs.langchain.com/oss/python/langgraph/persistence). The [interrupt protocol](https://docs.langchain.com/oss/python/langgraph/interrupts) resumes a case on the same thread. Both packages are pinned in requirements.txt. The graph uses synchronous SQLite and the standard FastAPI worker pool. No queue service is needed.

See [state](WORKFLOW_STATE.md), [tools](TOOL_REGISTRY.md), [insurance](INSURANCE_API.md), [math](COB_CALCULATIONS.md), [review](VALIDATION_RULES.md), [corrections](HUMAN_IN_THE_LOOP.md) and [measurement](EVALUATION.md).
