# Graph Engineering — AI Trading Intelligence System

> **The universal AI graph engine.** A single engine (`src/core/graph/`)
> executes all ten mainstream agentic-graph architectures — chain, DAG, cyclic,
> conditional, parallel, supervisor, state-machine, streaming, consensus, retry —
> plus eleven production presets wired for trading, RAG, risk, sentiment,
> portfolio health, and multi-agent collaboration.

---

## 1. Why a universal graph engine

Agentic systems in production (LangGraph, Temporal, Airflow DAGs, state machines)
share one problem: each topology re-implements scheduling, budgets, tracing,
checkpoints, and human-in-the-loop handling. The platform instead uses one
worklist scheduler that is topology-agnostic:

- **Topology is a label, not a code path.** Scheduling is inferred from the
  registered nodes, edges, groups, subgraphs, and transitions. A chain, a DAG,
  a state machine, and a consensus graph all run on the same loop.
- **Governance is built-in.** Per-run budgets (`GraphBudget`), kill switch,
  node timeouts, retry-with-backoff, compensation handlers, and approval gates
  apply uniformly to every topology.
- **Everything is checkpointed.** Every run records node results, a state
  checkpoint, and a full execution trace (`NodeExecutionRecord`) for replay,
  audit, and resume.

The engine sits behind three execution surfaces: the **REST API**
(`/graph-engineering/*` and `/platform/graphs/*`), the **governed MCP tool
library** (`graph_run`, `graph_visualize`, ...), and **direct Python** via
`build_graph()`.

---

## 2. Topology catalogue

| # | Topology | Use case | Preset example |
|---|----------|----------|----------------|
| 1 | `chain` | linear single-path pipeline | `research_graph`, `rag_query_graph` |
| 2 | `dag` | branch + join points | `trading_analysis_graph` |
| 3 | `cyclic` | feedback/refinement loops | `cyclic_optimizer_graph` |
| 4 | `conditional` | router / switch graphs | `risk_review_graph` |
| 5 | `parallel` | map-reduce fan-out / fan-in | `data_analysis_graph` |
| 6 | `supervisor` | hierarchical subgraphs | `multi_agent_supervisor` |
| 7 | `state_machine` | finite-state transitions | `portfolio_health_graph` |
| 8 | `streaming` | producer → processors → publisher | `news_sentiment_graph` |
| 9 | `consensus` | multi-agent voting / aggregation | `consensus_graph` |
| 10 | `retry` | resilient retry chain with backoff | `retry_fetch_graph` |

Topology auto-detection (`detect_topology`) classifies an arbitrary node/edge
set so user-supplied graphs are validated before run.

---

## 3. Architecture

```
                      ┌────────────────────────────────────────────────┐
                      │          Execution surfaces                    │
                      │  REST /api/v1/graph-engineering/*              │
                      │  MCP tools: graph_run, graph_visualize, ...    │
                      │  Python: build_graph(), GraphEngine            │
                      └───────────────┬────────────────────────────────┘
                                      │
                      ┌───────────────▼────────────────────────────────┐
                      │        GraphEngine (src/core/graph/engine.py)  │
                      │  ┌──────────────────────────────────────────┐  │
                      │  │  Worklist scheduler (topology-agnostic)  │  │
                      │  │  node timeout · retry/backoff · kill     │  │
                      │  │  switch · HITL approval · budgets        │  │
                      │  │  (max_nodes, max_cycles, max_time,       │  │
                      │  │   max_parallel, max_tokens, max_cost)    │  │
                      │  └──────────────────────────────────────────┘  │
                      │  registers: nodes · edges · conditions ·      │
                      │  parallel_groups · subgraphs · transitions    │
                      └───────────────┬────────────────────────────────┘
                                      │
      ┌───────────────────────────────┼───────────────────────────────┐
      │                               │                               │
┌─────▼─────┐              ┌──────────▼─────────┐        ┌───────────▼─────────┐
│  presets  │              │  visualization     │        │  factory + models   │
│ 11 prod   │              │  Mermaid · DOT     │        │  GraphDefinition     │
│ graphs    │              │  ASCII · JSON      │        │  GraphBudget / Run   │
└───────────┘              └────────────────────┘        └─────────────────────┘
```

**Engine guarantees**

- **Budgets** — node count, cycle re-entry, wall-clock, parallel concurrency,
  token, and cost ceilings abort the run with `budget_exceeded`.
- **Human-in-the-loop** — a node with `requires_human_approval` pauses the run
  at `awaiting_approval`; `approve_node()` + `resume()` continues from the
  checkpoint.
- **Resilience** — per-node `max_retries` with exponential backoff,
  `timeout_seconds` wall-clock limits, and optional compensation handlers
  (`compensates_on_failure`) on error.
- **Streaming** — `on_event` receives `node_completed` / `group_completed`
  events so dashboards and websockets can stream progress live.
- **Tracing** — each run keeps `nodes_executed`, `node_results`, a state
  checkpoint, and a `trace` list (node, duration, I/O previews) for audit (#26-#27).

---

## 4. Design diagrams

The engine renders any graph as a Mermaid flowchart, a Graphviz DOT file, an
ASCII tree, or a JSON schema. Examples from production presets:

### 4.1 Mermaid — `trading_analysis_graph` (DAG)

```mermaid
flowchart LR
    %% topology: dag
    fetch["📥 fetch"]
    indicators["📊 indicators"]
    news["📰 news"]
    signal["🧮 signal"]
    risk["🛡️ risk"]
    decide["✅ decide"]
    fetch --> indicators
    fetch --> news
    indicators --> signal
    news --> signal
    signal --> risk
    risk --> decide
```

### 4.2 Mermaid — `consensus_graph` (consensus)

```mermaid
flowchart LR
    %% topology: consensus
    voter_a["🗳️ voter_a"]
    voter_b["🗳️ voter_b"]
    voter_c["🗳️ voter_c"]
    aggregate["⚖️ aggregate"]
    subgraph consensus_graph[consensus_graph · parallel fan-out]
        voter_a --> aggregate
        voter_b --> aggregate
        voter_c --> aggregate
    end
```

### 4.3 ASCII — `data_analysis_graph` (parallel map-reduce)

```
Graph: data_analysis_graph  [parallel]
--------------------------------------------------
START: ingest
  • ingest (data_loader)
  • w1 (analyst)
  • w2 (analyst)
  • w3 (analyst)
  • merge (reducer)
  • report (analyst)
EDGES:
    ingest --> w1
    ingest --> w2
    ingest --> w3
    w1 --> merge
    w2 --> merge
    w3 --> merge
    merge --> report
```

---

## 5. Production presets

| Preset | Topology | Purpose |
|--------|----------|---------|
| `research_graph` | chain | plan → gather → analyze → synthesize → review |
| `trading_analysis_graph` | dag | fetch → indicators+news → signal → risk → decide |
| `data_analysis_graph` | parallel | parallel transform workers + reduce into report |
| `rag_query_graph` | chain | retrieve → rerank → generate → guard |
| `risk_review_graph` | conditional | validate then route to approve/reject |
| `news_sentiment_graph` | streaming | producer fans to processors feeding a publisher |
| `portfolio_health_graph` | state_machine | health monitor with alert/ok states |
| `multi_agent_supervisor` | supervisor | delegate to research/analyst subgraphs, then synthesize |
| `consensus_graph` | consensus | three voters, majority aggregator |
| `retry_fetch_graph` | retry | resilient fetch chain with retry-with-backoff |
| `cyclic_optimizer_graph` | cyclic | refine until score target or cycle budget |

---

## 6. REST API

All endpoints are under `/api/v1` (and mirrored on `/platform/graphs/*`).

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/graph-engineering/topologies` | catalogue of 10 topologies |
| GET | `/graph-engineering/presets` | list 11 presets + descriptions |
| GET | `/graph-engineering/presets/{name}` | preset definition (nodes/edges/schema) |
| POST | `/graph-engineering/run` | run a preset or custom definition |
| GET | `/graph-engineering/run/{run_id}` | fetch a checkpointed run |
| POST | `/graph-engineering/run/{run_id}/approve` | approve a paused node (HITL) |
| POST | `/graph-engineering/run/{run_id}/resume` | resume from checkpoint |
| GET | `/graph-engineering/runs` | run history (newest first) |
| GET | `/graph-engineering/visualize` | Mermaid/DOT/ASCII/JSON of a preset |
| GET | `/graph-engineering/stats` | aggregate engine statistics |

### Example — run a consensus graph

```bash
curl -s -X POST http://localhost:8189/api/v1/graph-engineering/run \
  -H "Content-Type: application/json" \
  -d '{"preset":"consensus_graph","state":{"signals":["BUY","SELL","BUY"]}}'
```

```json
{
  "ok": true,
  "run_id": "graph_...",
  "status": "completed",
  "consensus": "BUY",
  "tally": {"BUY": 2, "SELL": 1},
  "nodes_executed": ["consensus_graph", "aggregate"]
}
```

---

## 7. MCP tools

Five read-only graph tools are registered on the governed `ToolRegistry`
(`/platform/mcp-tools` lists them):

| Tool | Purpose |
|------|---------|
| `graph_list_presets` | list the production preset catalogue |
| `graph_list_topologies` | list the 10 topology types |
| `graph_schema` | return a preset's JSON schema |
| `graph_visualize` | render a preset as Mermaid/DOT/ASCII |
| `graph_run` | execute a read-only analysis preset |

All are `risk=low`, read-only, rate-limited, schema-validated, and audited —
orders and portfolio mutation stay behind the OMS API with human approval.

---

## 8. Python quick start

```python
import asyncio
from src.core.graph.factory import build_graph

async def main():
    engine = build_graph("consensus_graph")          # preset -> wired engine
    run = await engine.run(
        "my_run",
        start_nodes=["voter_a", "voter_b", "voter_c"],
        initial_state={"signals": ["BUY", "SELL", "BUY"]},
    )
    print(run.status, run.checkpoint["consensus"])

asyncio.run(main())
```

Custom definitions are built with `GraphDefinition` (nodes, edges, conditions,
parallel groups, subgraphs, transitions) and loaded via
`GraphEngine.load_definition()` or `build_graph(definition_dict, handlers=...)`.

---

## 9. Tests & demo

- `tests/test_graph_engineering.py` — 19 tests: catalogue execution, topology
  detection, chain/DAG/conditional/state-machine/parallel runs, HITL approval
  flow, kill switch, budgets, stats, and visualization.
- `scripts/graph_engineering_demo.py` — end-to-end demo of all three core
  topologies (chain, parallel, consensus) plus diagram generation.

```powershell
python -m pytest tests/test_graph_engineering.py -q
python scripts/graph_engineering_demo.py
```
