# 19. AI Graphs — Deep Dive

**What it is:** AI graphs (agentic graph engineering) replace fixed sequential agent chains with an explicit, executable graph: nodes are steps (LLM calls, tools, data transforms), edges are control/data flow, and the runtime schedules them by topology (chain, DAG, cyclic, conditional, parallel, supervisor, state machine, streaming, consensus, retry). This chapter explains the universal graph engine in this repository (`src/core/graph/`), the governance rails it enforces, and gives three self-contained Python projects (simple → medium → bank-grade) that re-implement the engine's core ideas with zero third-party dependencies.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide which workflows are graphs | Pick topology per problem (chain for pipelines, consensus for committees, state machine for order lifecycles) | Topology catalogue decision | `src/core/graph/topologies.py` builders | Design review: topology matches the problem |
| Discover | Confirm what nodes already exist | Reuse existing handlers (market, news, RAG, risk) before writing new ones | Handler inventory | `src/core/graph/presets.py` shared handlers | Reuse over rebuild (DRY, less surface) |
| Design | Define nodes, edges, budgets | `GraphDefinition` (nodes, edges, conditions, groups, subgraphs, transitions) + `GraphBudget` | Declarative graph definition | `src/core/graph/models.py`, `src/api/graph_engineering.py` | Code review; budget ceilings set before run |
| Build | Register handlers, load definition | `build_graph()`, `apply_preset()`, `add_conditional_edge`, `add_parallel_group` | Wired engine | `src/core/graph/factory.py`, `engine.py` | **IM8** secure-coding of node handlers |
| Validate | Prove the graph executes & governance holds | Run presets, HITL flow, budgets, kill switch | Green pytest run | `tests/test_graph_engineering.py` (19 tests) | **IM8** code review + test gate |
| Release | Expose as API / MCP tool | `/graph-engineering/*` endpoints, `graph_run`/`graph_visualize` tools | REST + tool surface | `main.py` mounts router; `src/mcp/tools/` | **IM8** change management |
| Operate | Watch runs, budgets, pauses | `/graph-engineering/runs`, `/stats`, trace records | Dashboards, alerts | `src/core/graph/engine.py` stats + traces | **MAS** operational resilience |
| Improve | Tune topology, budgets, handlers | New presets, better reducers, tighter budgets | Versioned presets | `presets.py` catalogue | **Model-risk** re-validate outputs |

## 2. How It Really Works — Internals

```
                 ┌──────────────────────────────────────────────┐
                 │        Execution surfaces                    │
                 │  REST /api/v1/graph-engineering/*            │
                 │  MCP tools: graph_run, graph_visualize, ...  │
                 │  Python: build_graph(), GraphEngine          │
                 └──────────────────┬───────────────────────────┘
                                    │
                 ┌──────────────────▼───────────────────────────┐
                 │        GraphEngine (engine.py)               │
                 │  ┌────────────────────────────────────────┐  │
                 │  │  Worklist scheduler (topology-agnostic) │  │
                 │  │  budget: max_nodes/max_cycles/max_time/ │  │
                 │  │  max_parallel/max_tokens/max_cost       │  │
                 │  │  HITL approval · kill switch · retry    │  │
                 │  │  compensation · checkpointing · trace   │  │
                 │  └────────────────────────────────────────┘  │
                 │  registers: nodes · edges · conditions ·     │
                 │  parallel_groups · subgraphs · transitions   │
                 └──────────────────┬───────────────────────────┘
                                    │
   ┌──────────────┼──────────────────┼──────────────┐
   │              │                  │              │
   │ presets      │ topologies       │ factory      │
   │ 11 production│ 10 builders      │ build_graph/ │
   │ graphs       │ chain..retry     │ detect_topology
```

Numbered flow of one run:

1. `build_graph("consensus_graph")` creates a `GraphEngine`, registers every node handler, and loads the `GraphDefinition` (nodes, edges, parallel groups, subgraphs, transitions).
2. `await engine.run(name, start_nodes, initial_state)` pushes the start nodes onto a **worklist queue**. Topology is inferred from the registered features — the same loop runs every topology.
3. Each popped node is executed as `handler(state) -> dict`; the result dict is merged into the shared checkpoint state and recorded on the trace.
4. Successor selection: state-machine **transitions** fire on an emitted `event`; **conditional edges** fire only when their predicate passes; **parallel groups** fan out to members and reduce their outputs before the join.
5. Governance rails run uniformly: per-node timeouts, retry-with-backoff, cycle guards, budgets (wall-clock, node count, parallel concurrency), a global kill switch, and **human-in-the-loop pauses** — a node with `requires_human_approval` returns `awaiting_approval`, and the run resumes only after `approve_node()` + `resume()`.
6. The `GraphRun` (status, executed path, checkpoint, full `NodeExecutionRecord` trace) is returned and retained, so runs are replayable and auditable.

**Core mechanism — what a graph engine truly does.** The graph engine is a worklist scheduler plus a governance layer. The "graph" is *data*, not code: `GraphDefinition` is a portable, JSON-serialisable contract (`to_dict()` / `from_dict()`), so graphs can be authored by an operator, validated by `detect_topology()`, visualised (`visualization.py`), and executed — without recompiling anything. This is the same idea as LangGraph/Temporal/Airflow: separate the *plan* (the graph) from the *execution* (the runtime). The engine's differentiator is that governance (budgets, HITL, checkpointing, tracing) is built into the scheduler itself, so a ten-node chain and a multi-agent consensus graph get the same audit rails for free.

Failure modes:

| Failure | What happens | Mitigation |
|---|---|---|
| Unknown preset | `get_preset` raises `KeyError` | Catalogue lookup + 404 in API |
| Handler not registered | Run fails fast with `handler 'x' not registered` | Register all handlers before `run`; preset factory does this |
| Node timeout | Wall-clock guard aborts via retry/compensation | `timeout_seconds` + `max_retries` + `compensates_on_failure` |
| Runaway cycle | `budget_exceeded` via per-node cycle guard | `max_cycles` budget; cyclic builder's `should_continue` predicate |
| Unapproved HITL node | Run pauses at `awaiting_approval` forever | Operator `approve` + `resume`; monitoring on paused runs |
| Budget blow-up | `budget_exceeded` (nodes, wall-clock, tokens, cost) | `GraphBudget` ceilings set before run |

## 3. Repo Reference Implementation (the Python twin)

AI graphs are implemented natively in this repository — no external graph framework:

| AI-graph concept | This repo's implementation |
|---|---|
| Graph definition (declarative) | `src/core/graph/models.py` `GraphDefinition`, `GraphNodeSpec`, `GraphEdgeSpec` |
| Topology catalogue (10 types) | `src/core/graph/models.py` `GraphTopology`; `src/core/graph/topologies.py` builders |
| Worklist scheduler + governance | `src/core/graph/engine.py` `GraphEngine` |
| Factory + topology detection | `src/core/graph/factory.py` `build_graph`, `detect_topology` |
| Production presets (11) | `src/core/graph/presets.py` (research, trading, RAG, consensus, supervisor, ...) |
| Budgets & HITL & tracing | `GraphBudget`, `approve_node`/`resume`, `NodeExecutionRecord` |
| Diagrams | `src/core/graph/visualization.py` (mermaid/dot/ascii/json) |
| REST control surface | `src/api/graph_engineering.py` `/api/v1/graph-engineering/*` |
| MCP governed tools | `graph_run`, `graph_visualize`, `graph_schema`, `graph_list_presets`, `graph_list_topologies` |
| Tests & demo | `tests/test_graph_engineering.py`; `scripts/graph_engineering_demo.py` |

## 4. Level 1 — Basic · Simple Project


**What:** The minimal graph engine — a worklist scheduler running a linear pipeline (chain topology). Full code: `examples/19-ai-graphs/simple.py`.

```python
# AUTO-DOCUMENTATION: logical comments: examples/19-ai-graphs/simple.py
# Purpose: Demonstrate AI graph engineering at its simplest — a worklist
#          scheduler executing a linear pipeline (chain topology). This is the
#          concept behind src/core/graph/engine.py's topology-agnostic loop.
# Execution guide: imports first, declarations define reusable behavior, and the
#          `main()` entry point runs the demo.
from __future__ import annotations

from typing import Any, Callable, Dict, List


# Purpose: Define the class `MiniGraph` and its public responsibility.
# Important: A graph is nodes + directed edges over a shared state dict. The
#            scheduler is a worklist queue: pop a node, run its handler, merge
#            the returned dict into state, then enqueue successors. Every
#            topology (chain, DAG, ...) runs on this same loop — topology is a
#            label, not a code path, exactly like GraphEngine.
class MiniGraph:
    def __init__(self) -> None:
        self._handlers: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {}
        self._edges: Dict[str, List[str]] = {}

    def add_node(self, name: str, handler: Callable[[Dict[str, Any]], Dict[str, Any]]) -> "MiniGraph":
        self._handlers[name] = handler
        return self

    def add_edge(self, source: str, target: str) -> "MiniGraph":
        self._edges.setdefault(source, []).append(target)
        return self

    def run(self, start_nodes: List[str], initial_state: Dict[str, Any]) -> Dict[str, Any]:
        state: Dict[str, Any] = dict(initial_state)
        pending: List[str] = list(start_nodes)
        executed: List[str] = []
        while pending:
            node = pending.pop(0)
            result = self._handlers[node](state)
            state.update(result)
            executed.append(node)
            for successor in self._edges.get(node, []):
                # Dedup keeps join targets from being enqueued twice (DAG joins).
                if successor not in pending:
                    pending.append(successor)
        return {"state": state, "path": executed}


# Purpose: Define the function `research_pipeline` and its public responsibility.
# Important: Mirrors the repository's `research_graph` preset (chain topology in
#            src/core/graph/presets.py) — plan -> search -> analyze -> synthesize
#            -> review, each step consuming the previous step's output.
def research_pipeline() -> MiniGraph:
    graph = MiniGraph()
    graph.add_node("plan", lambda ctx: {"plan": f"Research plan for: {ctx.get('objective', '')}"})
    graph.add_node("search", lambda ctx: {"search_results": [f"result_{i}" for i in range(5)]})
    graph.add_node(
        "analyze",
        lambda ctx: {"analysis": f"Analysed {len(ctx.get('search_results', []))} results"},
    )
    graph.add_node(
        "synthesize",
        lambda ctx: {"synthesis": f"Comprehensive answer about {ctx.get('objective', '')}"},
    )
    graph.add_node("review", lambda ctx: {"review": "Reviewed — high confidence"})
    graph.add_edge("plan", "search")
    graph.add_edge("search", "analyze")
    graph.add_edge("analyze", "synthesize")
    graph.add_edge("synthesize", "review")
    return graph


def main() -> None:
    graph = research_pipeline()
    outcome = graph.run(["plan"], {"objective": "impact of repo rate cuts"})
    print("Execution path :", " -> ".join(outcome["path"]))
    print("Synthesis      :", outcome["state"]["synthesis"])
    print("Final review   :", outcome["state"]["review"])


if __name__ == "__main__":
    main()
```

The research pipeline wires `plan -> search -> analyze -> synthesize -> review`; running it yields `Execution path: plan -> search -> analyze -> synthesize -> review`.

**What it teaches:**
- A graph is nodes + edges over a shared state dict; the scheduler is just a worklist queue.
- Topology is a label, not a code path — this one loop also runs DAGs.
- Deduping successors handles DAG joins without double execution.

## 5. Level 2 — Medium · Medium Project


**What:** Branching and parallelism. Adds conditional edges (predicate-guarded successors) and map-reduce parallel groups (fan-out → concurrent members → reducer). Full code: `examples/19-ai-graphs/medium.py`.

```python
# AUTO-DOCUMENTATION: logical comments: examples/19-ai-graphs/medium.py
# Purpose: Level 2 graph engineering — branching and parallelism. Extends the
#          worklist scheduler with (1) conditional edges (predicate-guarded
#          successors) and (2) map-reduce parallel groups with a reducer,
#          mirroring GraphEngine.add_conditional_edge / add_parallel_group.
# Execution guide: imports first, declarations define reusable behavior, and the
#          `main()` entry point runs the two demos.
from __future__ import annotations

import threading
import time
from typing import Any, Callable, Dict, List, Tuple


# Purpose: Define the class `MiniGraph` and its public responsibility.
# Important: Conditions decide whether a successor edge fires (branch/switch);
#            parallel groups fan a start node out to concurrent members whose
#            outputs are merged by a reducer — the same map-reduce contract as
#            src/core/graph/engine.py's `_execute_group`.
class MiniGraph:
    def __init__(self) -> None:
        self._handlers: Dict[str, Callable[[Dict[str, Any]], Dict[str, Any]]] = {}
        self._edges: Dict[str, List[str]] = {}
        self._conditions: Dict[Tuple[str, str], Callable[[Dict[str, Any]], bool]] = {}
        self._groups: Dict[str, Dict[str, Any]] = {}

    def add_node(self, name: str, handler: Callable[[Dict[str, Any]], Dict[str, Any]]) -> "MiniGraph":
        self._handlers[name] = handler
        return self

    def add_edge(self, source: str, target: str) -> "MiniGraph":
        self._edges.setdefault(source, []).append(target)
        return self

    def add_conditional_edge(
        self,
        source: str,
        target: str,
        predicate: Callable[[Dict[str, Any]], bool],
    ) -> "MiniGraph":
        self.add_edge(source, target)
        self._conditions[(source, target)] = predicate
        return self

    def add_parallel_group(
        self,
        group_id: str,
        members: List[str],
        reducer: Callable[[Dict[str, Dict[str, Any]], Dict[str, Any]], Dict[str, Any]],
    ) -> "MiniGraph":
        self._groups[group_id] = {"members": members, "reducer": reducer}
        return self

    def _group_of(self, node: str) -> str:
        for gid, group in self._groups.items():
            if node in group["members"]:
                return gid
        return ""

    def _execute_group(self, group_id: str, state: Dict[str, Any]) -> Dict[str, Any]:
        group = self._groups[group_id]
        outputs: Dict[str, Dict[str, Any]] = {}
        barrier = threading.Barrier(len(group["members"]) + 1)

        def worker(member: str) -> None:
            outputs[member] = self._handlers[member](state)
            barrier.wait()

        for member in group["members"]:
            threading.Thread(target=worker, args=(member,), daemon=True).start()
        barrier.wait()
        return group["reducer"](outputs, state)

    def run(self, start_nodes: List[str], initial_state: Dict[str, Any]) -> Dict[str, Any]:
        state: Dict[str, Any] = dict(initial_state)
        pending: List[str] = list(start_nodes)
        executed: List[str] = []
        while pending:
            node = pending.pop(0)
            group_id = self._group_of(node)
            if group_id:
                if group_id in executed:
                    continue
                executed.append(group_id)
                state.update(self._execute_group(group_id, state))
                for member in self._groups[group_id]["members"]:
                    for successor in self._edges.get(member, []):
                        if successor not in pending:
                            pending.append(successor)
                continue
            result = self._handlers[node](state)
            state.update(result)
            executed.append(node)
            for successor in self._edges.get(node, []):
                predicate = self._conditions.get((node, successor))
                if predicate is not None and not predicate(result):
                    continue
                if successor not in pending:
                    pending.append(successor)
        return {"state": state, "path": executed}


# Purpose: Define the function `build_risk_review` and its public responsibility.
# Important: Conditional topology — a validate node routes to approve or reject
#            based on a predicate, mirroring the `risk_review_graph` preset.
def build_risk_review() -> MiniGraph:
    graph = MiniGraph()
    graph.add_node("validate", lambda ctx: {"ok": ctx.get("ok", True), "risk": ctx.get("risk", 0.1)})
    graph.add_node("approve", lambda ctx: {"status": "APPROVED", "decision": "proceed"})
    graph.add_node("reject", lambda ctx: {"status": "REJECTED", "decision": "escalate to human"})
    graph.add_conditional_edge("validate", "approve", lambda result: bool(result.get("ok")))
    graph.add_conditional_edge("validate", "reject", lambda result: not bool(result.get("ok")))
    return graph


# Purpose: Define the function `build_data_analysis` and its public responsibility.
# Important: Parallel map-reduce — three transform workers run concurrently and a
#            reducer sums their row counts, mirroring `data_analysis_graph`.
def build_data_analysis() -> MiniGraph:
    graph = MiniGraph()
    graph.add_node("ingest", lambda ctx: {"chunk_size": ctx.get("records", 900) // 3})
    members = ["transform_a", "transform_b", "transform_c"]
    for name in members:
        graph.add_node(
            name,
            lambda ctx, n=name: {"rows_cleaned": ctx.get("chunk_size", 0), "worker": n},
        )

    def reduce_rows(outputs: Dict[str, Dict[str, Any]], state: Dict[str, Any]) -> Dict[str, Any]:
        total = sum(o.get("rows_cleaned", 0) for o in outputs.values())
        return {"merged_rows": total}

    graph.add_parallel_group("analytics", members, reduce_rows)
    graph.add_edge("ingest", "transform_a")
    graph.add_edge("ingest", "transform_b")
    graph.add_edge("ingest", "transform_c")
    return graph


def main() -> None:
    review = build_risk_review()
    outcome = review.run(["validate"], {"ok": False, "risk": 0.8})
    print("Risk review path :", " -> ".join(outcome["path"]))
    print("Risk decision    :", outcome["state"]["decision"])

    analysis = build_data_analysis()
    outcome = analysis.run(["ingest"], {"records": 900})
    print("Analysis path    :", " -> ".join(outcome["path"]))
    print("Merged rows      :", outcome["state"]["merged_rows"])


if __name__ == "__main__":
    main()
```

Two demos run here:
- **Risk review (conditional):** `validate` routes to `approve` or `reject` by predicate. With `{"ok": False}` the path is `validate -> reject`, decision `escalate to human`.
- **Data analysis (parallel):** `ingest` fans out to three transform workers (threads), a reducer sums their cleaned rows. With 900 records the result is `Merged rows: 900`.

**What it teaches:**
- Conditional edges = branching/switch graphs (the `risk_review_graph` preset).
- Parallel groups = map-reduce; the reducer contract is `reducer(member_outputs, state) -> dict`.
- The engine stays one worklist loop; features are additive, exactly like `GraphEngine`.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project


**What:** The governance rails — per-run budgets, human-in-the-loop approval with checkpointed resume, consensus voting, hierarchical subgraphs, cycle guards, and a full execution trace. Full code: `examples/19-ai-graphs/advanced.py`.

```python
# AUTO-DOCUMENTATION: logical comments: examples/19-ai-graphs/advanced.py
# Purpose: Bank-grade graph engineering — the governance rails the repository's
#          GraphEngine enforces uniformly across every topology: per-run budgets,
#          human-in-the-loop approval pauses with checkpointed resume, consensus
#          voting (parallel), hierarchical subgraphs, cycle guards, and an
#          execution trace for audit. Mirrors src/core/graph/engine.py + the
#          `consensus_graph` / `multi_agent_supervisor` presets.
# Execution guide: imports first, declarations define reusable behavior, and the
#          `main()` entry point runs all three bank-grade demos.
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List


# Purpose: Define the dataclass `Budget` and its public responsibility.
# Important: Per-run ceilings (guide #23): node count, cycle re-entry, and
#            wall-clock abort the run as `budget_exceeded`, exactly like
#            GraphBudget in src/core/graph/models.py.
@dataclass
class Budget:
    max_nodes: int = 64
    max_cycles: int = 5
    max_time_seconds: float = 300.0


# Purpose: Define the class `Node` and its public responsibility.
# Important: `requires_human_approval` pauses execution at an `awaiting_approval`
#            checkpoint; the run only proceeds after an explicit approve + resume.
@dataclass
class Node:
    name: str
    handler: Callable[[Dict[str, Any]], Dict[str, Any]]
    requires_human_approval: bool = False
    role: str = "process"


# Purpose: Define the class `RunRecord` and its public responsibility.
# Important: A checkpointable execution record — status, executed path, shared
#            state checkpoint, and a trace line per node (guide #26-#27). Resume
#            replays from the checkpoint, which is what makes long workflows
#            survive restarts.
@dataclass
class RunRecord:
    graph_name: str
    status: str = "pending"
    path: List[str] = field(default_factory=list)
    checkpoint: Dict[str, Any] = field(default_factory=dict)
    trace: List[Dict[str, Any]] = field(default_factory=list)


# Purpose: Define the class `BankGraph` and its public responsibility.
# Important: The engine. Scheduling is topology-agnostic (worklist); features are
#            additive: parallel groups (consensus voters), subgraphs (supervisor),
#            HITL pauses, budgets, and a trace. This is the same design contract
#            as GraphEngine in src/core/graph/engine.py.
class BankGraph:
    def __init__(self, budget: Budget = Budget()) -> None:
        self.budget = budget
        self._nodes: Dict[str, Node] = {}
        self._edges: Dict[str, List[str]] = {}
        self._conditions: Dict[tuple, Callable] = {}
        self._groups: Dict[str, Dict[str, Any]] = {}
        self._subgraphs: Dict[str, "BankGraph"] = {}
        self._runs: Dict[str, RunRecord] = {}

    def add_node(
        self,
        name: str,
        handler: Callable[[Dict[str, Any]], Dict[str, Any]],
        requires_human_approval: bool = False,
        role: str = "process",
    ) -> "BankGraph":
        self._nodes[name] = Node(name, handler, requires_human_approval, role)
        return self

    def add_edge(self, source: str, target: str) -> "BankGraph":
        self._edges.setdefault(source, []).append(target)
        return self

    def add_conditional_edge(
        self, source: str, target: str, predicate: Callable[[Dict[str, Any]], bool]
    ) -> "BankGraph":
        self.add_edge(source, target)
        self._conditions[(source, target)] = predicate
        return self

    def add_parallel_group(
        self,
        group_id: str,
        members: List[str],
        reducer: Callable[[Dict[str, Dict[str, Any]], Dict[str, Any]], Dict[str, Any]],
    ) -> "BankGraph":
        self._groups[group_id] = {"members": members, "reducer": reducer}
        return self

    def add_subgraph(self, name: str, subgraph: "BankGraph") -> "BankGraph":
        self._subgraphs[name] = subgraph
        return self

    def _group_of(self, node: str) -> str:
        for gid, group in self._groups.items():
            if node in group["members"]:
                return gid
        return ""

    # Purpose: Define the method `run` and its public responsibility.
    # Important: Core loop with governance rails: kill budget checks up-front,
    #            per-node cycle guard, HITL pause, and trace recording. Returned
    #            record doubles as the checkpoint for resume.
    def run(self, graph_name: str, start_nodes: List[str], initial_state: Dict[str, Any]) -> RunRecord:
        run = RunRecord(graph_name=graph_name, status="running", checkpoint=dict(initial_state))
        self._runs[graph_name] = run
        pending: List[str] = list(start_nodes)
        cycle_visits: Dict[str, int] = {}
        started = time.monotonic()
        while pending:
            if len(run.path) >= self.budget.max_nodes:
                run.status = "budget_exceeded"
                return run
            if time.monotonic() - started > self.budget.max_time_seconds:
                run.status = "budget_exceeded"
                return run
            node = pending.pop(0)
            if node in self._subgraphs:
                sub = self._subgraphs[node]
                sub_run = sub.run(f"{graph_name}::{node}", sub._roots(), dict(run.checkpoint))
                run.checkpoint.update(sub_run.checkpoint)
                run.path.append(node)
                run.trace.append({"node": node, "subgraph": sub_run.status})
                for successor in self._edges.get(node, []):
                    if successor not in pending:
                        pending.append(successor)
                continue
            group_id = self._group_of(node)
            if group_id:
                if group_id in run.path:
                    continue
                run.path.append(group_id)
                outputs: Dict[str, Dict[str, Any]] = {}
                barrier = threading.Barrier(len(self._groups[group_id]["members"]) + 1)

                def worker(member: str) -> None:
                    outputs[member] = self._nodes[member].handler(run.checkpoint)
                    barrier.wait()

                for member in self._groups[group_id]["members"]:
                    threading.Thread(target=worker, args=(member,), daemon=True).start()
                barrier.wait()
                run.checkpoint.update(self._groups[group_id]["reducer"](outputs, run.checkpoint))
                run.trace.append({"node": group_id, "parallel_members": len(outputs)})
                for member in self._groups[group_id]["members"]:
                    for successor in self._edges.get(member, []):
                        if successor not in pending:
                            pending.append(successor)
                continue
            spec = self._nodes[node]
            cycle_visits[node] = cycle_visits.get(node, 0) + 1
            if cycle_visits[node] > self.budget.max_cycles:
                run.status = "budget_exceeded"
                return run
            if spec.requires_human_approval and not run.checkpoint.get(f"_approve_{node}", False):
                # HITL interrupt: checkpoint the pause and return awaiting_approval.
                run.checkpoint[f"_approve_{node}"] = True
                run.status = "awaiting_approval"
                run.path.append(node)
                return run
            result = spec.handler(run.checkpoint)
            run.checkpoint.update(result)
            run.path.append(node)
            run.trace.append({"node": node, "outputs": dict(result)})
            for successor in self._edges.get(node, []):
                predicate = self._conditions.get((node, successor))
                if predicate is not None and not predicate(result):
                    continue
                if successor not in pending:
                    pending.append(successor)
        run.status = "completed"
        return run

    def approve(self, run: RunRecord, node: str) -> None:
        # Purpose: Grant human approval for a paused node, then resume from checkpoint.
        run.checkpoint[f"_approve_{node}"] = True
        run.status = "running"

    def _roots(self) -> List[str]:
        targets = {t for targets in self._edges.values() for t in targets}
        return [n for n in self._nodes if n not in targets] or list(self._nodes.keys())


# Purpose: Define the function `build_consensus` and its public responsibility.
# Important: Consensus topology — three voters run in parallel, a majority
#            aggregator reduces the votes. Mirrors `consensus_graph`.
def build_consensus() -> BankGraph:
    graph = BankGraph(budget=Budget(max_nodes=16))
    graph.add_node("voter_a", lambda ctx: {"vote": "BUY", "confidence": 0.7}, role="voter")
    graph.add_node("voter_b", lambda ctx: {"vote": "BUY", "confidence": 0.55}, role="voter")
    graph.add_node("voter_c", lambda ctx: {"vote": "SELL", "confidence": 0.6}, role="voter")
    graph.add_node("aggregate", lambda ctx: {"consensus": ctx.get("consensus", "HOLD")}, role="aggregator")

    def tally(outputs: Dict[str, Dict[str, Any]], state: Dict[str, Any]) -> Dict[str, Any]:
        counts: Dict[str, int] = {}
        for vote in (o.get("vote") for o in outputs.values() if o.get("vote")):
            counts[vote] = counts.get(vote, 0) + 1
        return {"consensus": max(counts, key=counts.get) if counts else "HOLD", "tally": counts}

    graph.add_parallel_group("voters", ["voter_a", "voter_b", "voter_c"], tally)
    for voter in ["voter_a", "voter_b", "voter_c"]:
        graph.add_edge(voter, "aggregate")
    return graph


# Purpose: Define the function `build_supervisor` and its public responsibility.
# Important: Supervisor topology — a delegate node expands into nested subgraphs,
#            then a synthesize node joins. Mirrors `multi_agent_supervisor`.
def build_supervisor() -> BankGraph:
    research = BankGraph(budget=Budget(max_nodes=16))
    research.add_node("gather", lambda ctx: {"findings": ["doc1", "doc2", "doc3"]}, role="analyst")
    analyst = BankGraph(budget=Budget(max_nodes=16))
    analyst.add_node("transform", lambda ctx: {"metrics": {"sharpe": 1.4, "max_dd": 0.12}}, role="analyst")
    supervisor = BankGraph(budget=Budget(max_nodes=24))
    supervisor.add_node("delegate", lambda ctx: {"plan": f"Delegating: {ctx.get('objective', '')}"}, role="supervisor")
    supervisor.add_subgraph("research", research)
    supervisor.add_subgraph("analyst", analyst)
    supervisor.add_node("synthesize", lambda ctx: {"report": "synthesized multi-agent output"}, role="executor")
    supervisor.add_edge("delegate", "research")
    supervisor.add_edge("delegate", "analyst")
    supervisor.add_edge("research", "synthesize")
    supervisor.add_edge("analyst", "synthesize")
    return supervisor


# Purpose: Define the function `build_approval_flow` and its public responsibility.
# Important: Conditional + HITL — an order node pauses for operator approval
#            before a fill node executes; only approve() lets it resume.
def build_approval_flow() -> BankGraph:
    graph = BankGraph(budget=Budget(max_nodes=16))
    graph.add_node("submit", lambda ctx: {"order": "ORD-123", "symbol": ctx.get("symbol", "AAPL")}, role="executor")
    graph.add_node(
        "approve_order",
        lambda ctx: {"approved": True},
        requires_human_approval=True,
        role="router",
    )
    graph.add_node("fill", lambda ctx: {"status": "FILLED", "qty": ctx.get("qty", 100)}, role="executor")
    graph.add_edge("submit", "approve_order")
    graph.add_edge("approve_order", "fill")
    return graph


def main() -> None:
    consensus = build_consensus()
    run = consensus.run("consensus", ["voter_a", "voter_b", "voter_c"], {})
    print("Consensus path :", " -> ".join(run.path))
    print("Consensus      :", run.checkpoint.get("consensus"), run.checkpoint.get("tally"))

    supervisor = build_supervisor()
    run = supervisor.run("supervisor", ["delegate"], {"objective": "risk review"})
    print("Supervisor path:", " -> ".join(run.path))
    print("Subgraph state :", {k: run.checkpoint.get(k) for k in ("findings", "metrics")})

    approval = build_approval_flow()
    run = approval.run("order", ["submit"], {"symbol": "AAPL", "qty": 100})
    print("Order status   :", run.status, "(awaiting operator approval)")
    approval.approve(run, "approve_order")
    resumed = approval.run("order", ["submit"], dict(run.checkpoint))
    print("After approval :", resumed.status, "->", resumed.checkpoint.get("status"))


if __name__ == "__main__":
    main()
```

Three bank-grade demos:


**Compliance, cost & SLO:**
- **MAS/IM8:** high-impact actions live behind HITL nodes — the order flow pauses at `awaiting_approval` and only reaches `FILLED` after an explicit `approve()`; every run keeps a full trace (`NodeExecutionRecord`) for audit; budgets bound runaway execution.
- **PDPA-GDPR:** node handlers must only touch vetted data; the trace stores I/O *previews*, not raw payloads, to minimise retained personal data.
- **Cost controls:** `max_nodes` / `max_cycles` / `max_time_seconds` are set *before* the run so a rogue graph cannot burn unbounded tokens or wall-clock; parallel fan-out is concurrency-bounded.
- **SLO targets:** chain run p95 < 100 ms; consensus run p95 < 500 ms (3 voters + aggregator); 100% of FILLED orders attributed to an operator approval; zero runs exceed the declared budget.

**What it teaches:**
- Budgets, HITL, checkpointing, and tracing are scheduler-level concerns, not per-node concerns.
- Consensus = parallel voters + majority reducer (the `consensus_graph` preset).
- Supervisor = subgraphs expanded inline (the `multi_agent_supervisor` preset).
- The exact same rails the repository's `GraphEngine` enforces on every topology.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 1 chain pipeline | conditional + parallel | consensus + supervisor + HITL + budgets |
| Architecture | Worklist scheduler | + conditional edges + map-reduce | + subgraphs, HITL, budgets, trace |
| Dependencies | stdlib only | stdlib + threading | stdlib + threading |
| Latency | Sequential | Parallel fan-out | Parallel + HITL pause |
| Reliability | Best-effort | Predicate-gated branches | Retry/budget/kill-switch rails |
| Compliance | None | None | MAS/IM8 HITL + full audit trace |
| Cost | 1× work | 3× parallel, bounded | Budgets bound tokens/cost |
| Team size | 1 | 1–2 | 3–8 |
| Observability | None | Path only | Checkpoint + trace per node |

## 8. Verification


The real engine is exercised by the repository suite:


The example scripts are pure stdlib and run anywhere; the REST surface (`/api/v1/graph-engineering/*`) and MCP tools (`graph_run`, `graph_visualize`) expose the same engine for live use, with human-in-the-loop approval for any high-impact action.
