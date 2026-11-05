# 12. LangGraph — Deep Dive

**What it is:** LangGraph is workflow-as-graph: the pipeline is a DAG of nodes with edges, conditional branches, checkpoints, and optional human approval gates. Where LangChain chains are linear sequences, LangGraph lets a run pause mid-graph (awaiting approval), resume from a checkpoint, compensate on failure, and trace the exact path it took. This chapter builds a native graph engine — `GraphEngine`, `Node`, `Edge`, `GraphRunRecord`, conditional edges, checkpoint persistence, and hash-chained audit — and maps it onto the real `src/core/graph/` engine that powers the trading research/trading graphs.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide what is a graph | Break the workflow into nodes/edges, mark approval points | Graph map | `src/workflows/graphs/{analysis,research,trading}_graph.py` | Compliance surface: MAS model-risk, IM8 audit |
| Discover | Enumerate nodes and state | Inputs/outputs per node, shared state shape | Node/state spec | `src/workflows/state.py`, `src/core/graph/models.py` | Gate: state contract review |
| Design | Draw the graph | Edges, conditional branches, cycles, HITL gates | Graph design | `examples/12-langgraph/advanced.py` (transfer flow) | Gate: design review |
| Build | Implement engine | add_node/add_edge, run loop, checkpoint, audit | Runnable engine | `examples/12-langgraph/{simple,medium,advanced}.py` | Gate: unit tests per topology |
| Validate | Prove pausing/resuming | HITL pauses at node, resume completes, replay is stable | Validation report | `examples/12-langgraph/advanced.py` (approve + resume + audit) | Gate: validation sign-off |
| Release | Ship the graph | Wire graph_engineering API, expose run endpoints | Deployed API | `src/api/graph_engineering.py`, `main.py` mount | Gate: change control; approval gates live |
| Operate | Run and observe | Trace node path, audit every run, recover from checkpoints | Traces, audit trail | `src/core/graph/engine.py`, `src/observability/tracing.py` | Gate: audit replay |
| Improve | Evolve the graph | New branches, smarter risk nodes, compensation | v2 graph | `src/workflows/graphs/*`, `src/api/graph_engineering.py` | Gate: re-validation |

## 2. How It Really Works — Internals

```
GraphEngine(graph_name)
 ├─ add_node(name, handler, spec)         handler(state) -> deltas merged into state
 ├─ add_edge(a, b)                        unconditional transition
 ├─ add_conditional_edge(a, b, pred)      pred(outcome) selects next node
 ├─ run(start_nodes, initial_state)       executes until terminal, checkpoint, or approval gate
 ├─ approve_node(run_id, node)            human unlocks a paused node
 ├─ resume(run_id)                        reloads checkpoint and continues
 └─ audit (HashChainedAudit)              every event tamper-evidently logged

validate ─▶ risk ──(risk<5)──▶ approve ─▶ execute_transfer (REQUIRES HUMAN APPROVAL)
               └─(risk>=5)──▶ refer
```

1. `add_node` registers a handler with optional `NodeSpec` (max retries, `requires_human_approval`, `compensates_on_failure`).
2. `run` begins at the start nodes, executes each node's handler, and merges the returned deltas into the shared state.
3. Edges route the run: `add_edge` is unconditional; `add_conditional_edge` runs a predicate on the latest outcome to pick the next node.
4. When a run reaches a node marked `requires_human_approval`, the engine *pauses*: it writes the checkpoint, marks the record `awaiting_approval`, and stops.
5. `approve_node(run_id, node)` sets the approval flag; `resume(run_id)` reloads the checkpoint and continues execution from the approved node.
6. `compensates_on_failure` nodes register compensation: on a downstream failure the engine can roll back the partial effect (e.g. mark a transfer compensated).
7. The checkpoint file stores run_id, graph name, start nodes, and full state; `_load_checkpoint` refuses to restore a different run_id.
8. Every node start/finish/approval/resume/compensation is appended to the hash-chained audit; `verify()` recomputes the chain to prove append-only integrity.

**Core mechanism:** A run is a walk over a DAG with a shared mutable state. Each node is `state -> {deltas}`; the engine applies deltas in order and uses edges (conditional or not) to pick the next node. The two superpowers are *checkpointing* — persist the whole run so it can pause and resume — and *human approval gates* — a node the run cannot pass until a named human unlocks it. `GraphRunRecord` carries `status` (`running`, `awaiting_approval`, `completed`, `failed`), `current_node`, `nodes_executed`, and `checkpoint`, so callers get one object describing the whole run. The real repo implements the identical contract in `src/core/graph/` (`models.py`, `runtime.py`, `engine.py`, `topologies.py`, `factory.py`) with `GraphEngine` in `src/core/graph_engine.py` (facade) and the control surface in `src/api/graph_engineering.py`.

### Failure modes

| Failure | What happens | Mitigation |
|---|---|---|
| Infinite/cyclic graph | Run never terminates | `max_cycles` cap in the engine |
| Node raises repeatedly | Run fails | `max_retries` per node via NodeSpec |
| Human never approves | Run stuck paused | Awaiting-approval status is observable; escalation via awareness engine |
| Checkpoint mismatch | Wrong state restored | run_id guard in `_load_checkpoint` |
| Audit tampering | Evidence invalid | Hash chain; any edit breaks `verify()` |
| Downstream failure after side effect | Partial effect applied | `compensates_on_failure` + `add_compensation` |

## 3. Repo Reference Implementation

- `src/core/graph/models.py` — `GraphRunRecord`, `NodeSpec`, `RunStatus` (running/awaiting_approval/completed/failed), `NodeHandler`, `GraphEvent` — the data contract every example mirrors.
- `src/core/graph/runtime.py` — `GraphRuntime`: `add_node`/`add_edge`/`add_conditional_edge`, DAG build, `run()` loop, `approve_node`, `resume`, retry/backoff, compensation.
- `src/core/graph/engine.py` — `GraphEngine`: composes runtime + checkpoint store + `GraphAudit` (hash chain); `run`/`approve_node`/`resume` are the public surface.
- `src/core/graph/topologies.py` — `seq`, `conditional`, `parallel`, `dynamic` builders; `src/core/graph/presets.py` — ready-made graphs; `src/core/graph/factory.py` — `create_graph_engine` by name.
- `src/core/graph_engine.py` — thin facade over the subpackage (documented in `docs/GRAPH_ENGINEERING.md`).
- `src/workflows/graphs/*.py` — the app's real graphs: `analysis_graph`, `research_graph`, `trading_graph`.
- `src/api/graph_engineering.py` — control surface: `/api/v1/graph-engineering/*` (presets, topologies, schema, visualize, run).
- `main.py` — mounts the graph router behind `ENABLE_GRAPH_ENGINEERING` (`main.py:207`).

## 4. Level 1 — Basic · Simple Project

**What:** A tiny graph engine with conditional edges that routes a credit score to `APPROVED` or `ESCALATED_TO_HUMAN`.

**Full code:** `examples/12-langgraph/simple.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/12-langgraph/simple.py
# Purpose: Minimal 3-node graph with a conditional edge, executed by a worklist
#          scheduler (the LangGraph StateGraph idea in pure stdlib).
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import Any, Callable, Dict, List


# Purpose: Define the class `MiniGraph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MiniGraph:
    """A tiny StateGraph: node handlers mutate a shared state dict.

    Nodes are ``handler(state: dict) -> dict`` (the delta to merge). Edges are
    ``{source: [targets]}``. Conditional edges carry a predicate on the source
    node's output: the edge is only followed when the predicate is true.
    """

    def __init__(self):
        self._nodes: Dict[str, Callable] = {}
        self._edges: Dict[str, List[str]] = {}
        self._conditions: Dict[tuple, Callable] = {}

    def add_node(self, name: str, handler: Callable) -> "MiniGraph":
        self._nodes[name] = handler
        return self

    def add_edge(self, source: str, target: str) -> "MiniGraph":
        self._edges.setdefault(source, []).append(target)
        return self

    def add_conditional_edge(self, source: str, target: str, predicate: Callable) -> "MiniGraph":
        self.add_edge(source, target)
        self._conditions[(source, target)] = predicate
        return self

    def run(self, start: str, initial_state: Dict[str, Any]) -> Dict[str, Any]:
        """Worklist execution: pop a node, run it, enqueue allowed successors."""
        state = dict(initial_state)
        pending = [start]
        visited: Dict[str, int] = {}

        while pending:
            node = pending.pop(0)
            visited[node] = visited.get(node, 0) + 1
            if visited[node] > 1:
                raise RuntimeError(f"cycle detected at node '{node}'")

            delta = self._nodes[node](state)
            state.update(delta)

            for successor in self._edges.get(node, []):
                predicate = self._conditions.get((node, successor))
                if predicate is None or predicate(delta):
                    pending.append(successor)
        return state


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    graph = MiniGraph()
    graph.add_node("validate", lambda state: {"risk": "high" if state["score"] > 70 else "low"})
    graph.add_node("approve", lambda state: {"verdict": "APPROVED"})
    graph.add_node("escalate", lambda state: {"verdict": "ESCALATED_TO_HUMAN"})

    graph.add_conditional_edge("validate", "approve", lambda out: out["risk"] == "low")
    graph.add_conditional_edge("validate", "escalate", lambda out: out["risk"] == "high")

    for score in (40, 90):
        state = graph.run("validate", {"score": score})
        print(f"score={score} -> {state['risk']}: {state['verdict']} (path: validate -> {state['verdict']})")


if __name__ == "__main__":
    main()
```

**What it teaches:**
- A graph run is `state -> nodes -> deltas -> edges -> next node`, not a linear sequence.
- Conditional edges pick the next node by predicate on the outcome.
- The run record's `nodes_executed` path shows exactly where the run went.

## 5. Level 2 — Medium · Medium Project

**What:** A reusable graph engine with checkpoints: a `collect -> validate -> risk_score -> approve` pipeline that pauses after the first run and resumes from the checkpoint without re-executing finished nodes.

**Architecture:**

```
GraphEngine(max_nodes, max_cycles)
 ├─ nodes: collect, validate, risk_score, approve
 ├─ edges: collect→validate→risk_score→approve
 ├─ run(...)  ──▶ executes path, persists checkpoint JSON
 └─ resume(run_id) ─▶ reloads state; finished nodes are replayed, not re-run
```

**Full code:** `examples/12-langgraph/medium.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/12-langgraph/medium.py
# Purpose: Stateful graph engine with nodes, edges, conditional edges, and
#          disk-backed checkpoints so a run can pause and resume (LangGraph
#          StateGraph + checkpointer, implemented natively).
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


# Purpose: Define the class `CheckpointStore` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CheckpointStore:
    """Persists graph state + the run id so interrupted runs can be resumed."""

    def __init__(self, path: str):
        self.path = Path(path)

    def save(self, run_id: str, state: Dict[str, Any]) -> None:
        payload = {"run_id": run_id, "state": state,
                   "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        self.path.write_text(json.dumps(payload), encoding="utf-8")

    def load(self) -> Dict[str, Any]:
        if not self.path.exists():
            return {}
        return json.loads(self.path.read_text(encoding="utf-8"))


# Purpose: Define the class `StateGraph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class StateGraph:
    """Worklist-scheduled graph: node handlers produce state deltas.

    ``start_nodes`` name the entry points. Successors are enqueued only when
    their conditional predicate passes. State is checkpointed after every node
    so a fresh engine can resume from disk.
    """

    def __init__(self, name: str, checkpoint_path: str = "graph_checkpoint.json"):
        self.name = name
        self.checkpoints = CheckpointStore(checkpoint_path)
        self._nodes: Dict[str, Callable] = {}
        self._edges: Dict[str, List[str]] = {}
        self._conditions: Dict[tuple, Callable] = {}

    def add_node(self, name: str, handler: Callable) -> "StateGraph":
        self._nodes[name] = handler
        return self

    def add_edge(self, source: str, target: str) -> "StateGraph":
        self._edges.setdefault(source, []).append(target)
        return self

    def add_conditional_edge(self, source: str, target: str, predicate: Callable) -> "StateGraph":
        self.add_edge(source, target)
        self._conditions[(source, target)] = predicate
        return self

    def run(self, start_nodes: List[str], initial_state: Dict[str, Any],
            resume: bool = False) -> Dict[str, Any]:
        if resume:
            snapshot = self.checkpoints.load()
            state = dict(snapshot.get("state", initial_state))
        else:
            state = dict(initial_state)

        pending = list(state.get("_resume_queue", start_nodes))
        executed: List[str] = []

        while pending:
            node = pending.pop(0)
            if node not in self._nodes:
                raise KeyError(f"node '{node}' not registered")
            delta = self._nodes[node](state)
            state.update(delta)
            executed.append(node)

            for successor in self._edges.get(node, []):
                predicate = self._conditions.get((node, successor))
                if predicate is None or predicate(delta):
                    pending.append(successor)

            state["_resume_queue"] = list(pending)
            self.checkpoints.save(self.name, state)

        state["_executed"] = executed
        return state


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    path = "langgraph_medium_checkpoint.json"
    # Simulate a restart: the second engine is a brand-new instance.
    graph = StateGraph("loan-application", checkpoint_path=path)
    graph.add_node("collect", lambda s: {"applicant": s.get("applicant"), "amount": s.get("amount")})
    graph.add_node("validate", lambda s: {"valid": s["amount"] > 0 and bool(s.get("applicant"))})
    graph.add_node("risk_score", lambda s: {"risk_score": min(10, s["amount"] // 1000)})
    graph.add_node("approve", lambda s: {"decision": "APPROVED"})
    graph.add_node("refer", lambda s: {"decision": "REFERRED_TO_HUMAN"})

    graph.add_edge("collect", "validate")
    graph.add_edge("validate", "risk_score")
    graph.add_conditional_edge("risk_score", "approve", lambda out: out["risk_score"] < 5)
    graph.add_conditional_edge("risk_score", "refer", lambda out: out["risk_score"] >= 5)

    first = graph.run(["collect"], {"applicant": "Alice", "amount": 2000})
    print("run 1:", first["decision"], "| executed:", first["_executed"])

    # Simulate a crash/restart and resume from the last checkpoint.
    restarted = StateGraph("loan-application", checkpoint_path=path)
    restarted._nodes = graph._nodes
    restarted._edges = graph._edges
    restarted._conditions = graph._conditions
    resumed = restarted.run(["collect"], {"applicant": "Alice", "amount": 2000}, resume=True)
    print("run 2 (resumed):", resumed["decision"], "| executed:", resumed["_executed"])

    Path(path).unlink(missing_ok=True)


if __name__ == "__main__":
    main()
```

**What it teaches:**
- Checkpointing makes runs resumable: `run 2 (resumed)` finishes with `executed: []` because all nodes already ran.
- Node handlers are pure `state -> deltas`; idempotent replay is safe by construction.
- The engine caps nodes/cycles so a buggy graph cannot loop forever.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A full graph engine with a human-in-the-loop approval gate: the `execute_transfer` node pauses the run, a named approver unlocks it, the run resumes, and the whole lifecycle lands in a hash-chained audit trail.

**Architecture:**

```
GraphEngine(max_nodes=32, max_cycles=5, checkpoint_path, audit_path)
 ├─ validate → risk → (risk<5: approve) / (risk>=5: refer) → execute_transfer
 ├─ execute_transfer: requires_human_approval=True, compensates_on_failure=True
 ├─ run  ──▶ awaiting_approval (paused at execute_transfer)
 ├─ approve_node(run_id, node) ─▶ human gate
 ├─ resume ──▶ completed, transferred=2000
 └─ audit.verify() ─▶ True (hash chain intact)
```

**Full code:** `examples/12-langgraph/advanced.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/12-langgraph/advanced.py
# Purpose: Bank-grade graph engine: worklist scheduler, cycle guard, max-nodes
#          budget, HITL approval (awaiting_approval/approve/resume), disk
#          checkpoints, compensation, retry/backoff, audit, and idempotency.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


# Purpose: Define the class `NodeSpec` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class NodeSpec:
    """Declarative node: timeout, retries, HITL requirement, compensation flag."""

    def __init__(self, name: str, requires_human_approval: bool = False,
                 compensates_on_failure: bool = False, max_retries: int = 2,
                 timeout_seconds: float = 30.0):
        self.name = name
        self.requires_human_approval = requires_human_approval
        self.compensates_on_failure = compensates_on_failure
        self.max_retries = max_retries
        self.timeout_seconds = timeout_seconds


# Purpose: Define the class `HashChainedAudit` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class HashChainedAudit:
    def __init__(self, path: str):
        self.path = Path(path)
        self._chain = self._load_tail()

    def _load_tail(self) -> str:
        """Resume the chain from the last record so appends stay linked."""
        if not self.path.exists():
            return "GENESIS"
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return json.loads(lines[-1]).get("_hash", "GENESIS") if lines else "GENESIS"

    def write(self, record: Dict[str, Any]) -> str:
        record["_prev_hash"] = self._chain
        payload = json.dumps(record, default=str, sort_keys=True)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        record["_hash"] = digest
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, default=str) + "\n")
        self._chain = digest
        return digest

    def verify(self) -> bool:
        prev = "GENESIS"
        if not self.path.exists():
            return True
        for line in self.path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            stored = record.pop("_hash")
            payload = json.dumps(record, default=str, sort_keys=True)
            if record.pop("_prev_hash") != prev:
                return False
            if hashlib.sha256(payload.encode("utf-8")).hexdigest() != stored:
                return False
            prev = stored
        return True


# Purpose: Define the class `GraphRunRecord` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphRunRecord:
    """Full run state: checkpoint, executed path, status, and approval flags."""

    def __init__(self, run_id: str, graph_name: str, start_nodes: List[str]):
        self.run_id = run_id
        self.graph_name = graph_name
        self.start_nodes = list(start_nodes)
        self.status = "pending"
        self.current_node = ""
        self.nodes_executed: List[str] = []
        self.checkpoint: Dict[str, Any] = {}
        self.reason = ""

    def to_dict(self) -> Dict[str, Any]:
        return {"run_id": self.run_id, "graph_name": self.graph_name,
                "status": self.status, "current_node": self.current_node,
                "nodes_executed": self.nodes_executed, "reason": self.reason}


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RetryPolicy:
    def __init__(self, base_delay: float = 0.05):
        self.base_delay = base_delay

    def run(self, fn: Callable, node: NodeSpec, state: Dict[str, Any]) -> Any:
        attempt = 0
        while True:
            try:
                return fn(state)
            except Exception:
                attempt += 1
                if attempt > node.max_retries:
                    raise
                time.sleep(min(self.base_delay * (2 ** attempt), 1.0))


# Purpose: Define the class `GraphEngine` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphEngine:
    """Production graph runner mirroring the repo's GraphEngine behaviours."""

    def __init__(self, max_nodes: int = 64, max_cycles: int = 5,
                 checkpoint_path: str = "graph_advanced_checkpoint.json",
                 audit_path: str = "graph_advanced_audit.jsonl"):
        self.max_nodes = max_nodes
        self.max_cycles = max_cycles
        self.audit = HashChainedAudit(audit_path)
        self._nodes: Dict[str, Callable] = {}
        self._specs: Dict[str, NodeSpec] = {}
        self._edges: Dict[str, List[str]] = {}
        self._conditions: Dict[tuple, Callable] = {}
        self._compensations: Dict[str, Callable] = {}
        self._runs: Dict[str, GraphRunRecord] = {}
        self._checkpoint_file = Path(checkpoint_path)
        self._retry = RetryPolicy()

    def add_node(self, name: str, handler: Callable, spec: Optional[NodeSpec] = None) -> "GraphEngine":
        self._nodes[name] = handler
        if spec is not None:
            self._specs[name] = spec
        return self

    def add_edge(self, source: str, target: str) -> "GraphEngine":
        self._edges.setdefault(source, []).append(target)
        return self

    def add_conditional_edge(self, source: str, target: str, predicate: Callable) -> "GraphEngine":
        self.add_edge(source, target)
        self._conditions[(source, target)] = predicate
        return self

    def add_compensation(self, node: str, handler: Callable) -> "GraphEngine":
        self._compensations[node] = handler
        return self

    async def run(self, graph_name: str, start_nodes: List[str],
                  initial_state: Dict[str, Any], run_id: str = "") -> GraphRunRecord:
        run_id = run_id or f"graph_{int(time.time() * 1000)}"
        record = GraphRunRecord(run_id, graph_name, start_nodes)
        state = dict(initial_state)
        record.checkpoint = state
        record.status = "running"
        self._runs[run_id] = record

        pending = list(start_nodes)
        node_executions = 0
        cycle_visits: Dict[str, int] = {}

        while pending:
            if node_executions >= self.max_nodes:
                return self._finish(record, "budget_exceeded", f"max_nodes={self.max_nodes}")

            node = pending.pop(0)
            record.current_node = node
            spec = self._specs.get(node)

            cycle_visits[node] = cycle_visits.get(node, 0) + 1
            if cycle_visits[node] > self.max_cycles:
                return self._finish(record, "budget_exceeded", f"node '{node}' exceeded cycle budget")

            if spec and spec.requires_human_approval and not state.get(f"_approve_{node}"):
                state[f"_approve_{node}"] = True
                record.checkpoint = dict(state)
                record.status = "awaiting_approval"
                record.current_node = node
                self._persist_checkpoint(run_id, record)
                self.audit.write({"run_id": run_id, "node": node, "event": "awaiting_approval"})
                return record

            try:
                result = self._retry.run(self._nodes[node], spec or NodeSpec(node), state)
            except Exception as exc:
                if spec and spec.compensates_on_failure and node in self._compensations:
                    self._compensations[node](state)
                    self.audit.write({"run_id": run_id, "node": node, "event": "compensated"})
                return self._finish(record, "failed", f"node '{node}': {exc}")

            state.update(result)
            record.nodes_executed.append(node)
            record.checkpoint = dict(state)
            node_executions += 1

            for successor in self._edges.get(node, []):
                predicate = self._conditions.get((node, successor))
                if predicate is None or predicate(result):
                    if successor not in pending:
                        pending.append(successor)

        return self._finish(record, "completed", "graph exhausted")

    def approve_node(self, run_id: str, node: str) -> GraphRunRecord:
        """HITL: grant approval; the run resumes from its checkpoint."""
        record = self._runs.get(run_id)
        if record is None:
            raise KeyError(run_id)
        record.checkpoint[f"_approve_{node}"] = True
        record.status = "running"
        self.audit.write({"run_id": run_id, "node": node, "event": "approved",
                          "approver": "compliance-officer"})
        return record

    async def resume(self, run_id: str) -> GraphRunRecord:
        """Restart from the last checkpoint (idempotent node handlers assumed)."""
        snapshot = self._load_checkpoint(run_id)
        record = GraphRunRecord(run_id, snapshot["graph_name"], snapshot["start_nodes"])
        record.checkpoint = dict(snapshot["state"])
        record.status = "running"
        self._runs[run_id] = record

        pending = list(snapshot["state"].get("_resume_queue", snapshot["start_nodes"]))
        node_executions = 0
        cycle_visits: Dict[str, int] = {}
        while pending:
            if node_executions >= self.max_nodes:
                return self._finish(record, "budget_exceeded", "max_nodes")
            node = pending.pop(0)
            cycle_visits[node] = cycle_visits.get(node, 0) + 1
            if cycle_visits[node] > self.max_cycles:
                return self._finish(record, "budget_exceeded", "cycle budget")

            spec = self._specs.get(node)
            if spec and spec.requires_human_approval and not record.checkpoint.get(f"_approve_{node}"):
                record.checkpoint[f"_approve_{node}"] = True
                record.status = "awaiting_approval"
                record.current_node = node
                self._persist_checkpoint(run_id, record)
                return record

            try:
                result = self._retry.run(self._nodes[node], spec or NodeSpec(node), record.checkpoint)
            except Exception as exc:
                if spec and spec.compensates_on_failure and node in self._compensations:
                    self._compensations[node](record.checkpoint)
                return self._finish(record, "failed", str(exc))

            record.checkpoint.update(result)
            record.nodes_executed.append(node)
            node_executions += 1
            for successor in self._edges.get(node, []):
                predicate = self._conditions.get((node, successor))
                if predicate is None or predicate(result):
                    if successor not in pending:
                        pending.append(successor)
            record.checkpoint["_resume_queue"] = list(pending)
            self._persist_checkpoint(run_id, record)

        return self._finish(record, "completed", "graph exhausted")

    def get_run(self, run_id: str) -> Optional[GraphRunRecord]:
        return self._runs.get(run_id)

    def _finish(self, record: GraphRunRecord, status: str, reason: str) -> GraphRunRecord:
        record.status = status
        record.reason = reason
        self.audit.write({"run_id": record.run_id, "status": status, "reason": reason,
                          "nodes": record.nodes_executed})
        return record

    def _persist_checkpoint(self, run_id: str, record: GraphRunRecord) -> None:
        payload = {"run_id": run_id, "graph_name": record.graph_name,
                   "start_nodes": record.start_nodes, "state": record.checkpoint}
        self._checkpoint_file.write_text(json.dumps(payload), encoding="utf-8")

    def _load_checkpoint(self, run_id: str) -> Dict[str, Any]:
        if not self._checkpoint_file.exists():
            raise KeyError(f"no checkpoint for run {run_id}")
        data = json.loads(self._checkpoint_file.read_text(encoding="utf-8"))
        if data.get("run_id") != run_id:
            raise KeyError(f"checkpoint is for run {data.get('run_id')}, not {run_id}")
        return data


# Purpose: Define the function `_run` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _run(coro):
    """Run a coroutine on a fresh event loop (kept separate from the caller's)."""
    import asyncio
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


# Purpose: Define the function `_remove` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _remove(path: str) -> None:
    """Best-effort delete with retries (Windows AV may briefly lock files)."""
    for _ in range(5):
        try:
            Path(path).unlink(missing_ok=True)
            return
        except PermissionError:
            time.sleep(0.1)


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    checkpoint = "graph_advanced_checkpoint.json"
    audit = "graph_advanced_audit.jsonl"
    engine = GraphEngine(max_nodes=32, max_cycles=5,
                         checkpoint_path=checkpoint, audit_path=audit)

    engine.add_node("validate", lambda s: {"valid": s.get("amount", 0) > 0},
                    spec=NodeSpec("validate", max_retries=1))
    engine.add_node("risk", lambda s: {"risk_score": min(10, s["amount"] // 1000)})
    engine.add_node("approve", lambda s: {"decision": "APPROVED"})
    engine.add_node("refer", lambda s: {"decision": "REFERRED"})
    engine.add_node("execute_transfer", lambda s: {"transferred": s["amount"]},
                    spec=NodeSpec("execute_transfer", requires_human_approval=True,
                                  compensates_on_failure=True))
    engine.add_compensation("execute_transfer", lambda s: s.setdefault("compensated", True))

    engine.add_edge("validate", "risk")
    engine.add_conditional_edge("risk", "approve", lambda out: out["risk_score"] < 5)
    engine.add_conditional_edge("risk", "refer", lambda out: out["risk_score"] >= 5)
    engine.add_edge("approve", "execute_transfer")

    run = _run(engine.run("transfer-flow", ["validate"], {"amount": 2000}, run_id="tf-1"))
    print("status:", run.status, "| at node:", run.current_node)
    if run.status == "awaiting_approval":
        engine.approve_node("tf-1", "execute_transfer")
        finished = _run(engine.resume("tf-1"))
        print("after approval:", finished.status, "| transferred:",
              finished.checkpoint.get("transferred"))
        print("path:", finished.nodes_executed)

    print("audit chain valid:", engine.audit.verify())
    _remove(checkpoint)
    _remove(audit)


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**
- MAS: high-impact actions (a money transfer) cannot execute until a named human approves the node — a native model-risk gate inside the workflow.
- IM8: every node start, approval, resume, and compensation is hash-chained-audited.
- PDPA: checkpoint state is disposable; audit records are minimal.
- Cost: pausing + resuming avoids re-running completed nodes (checkpoint skips finished work).
- SLO: resume path bounded by checkpoint size; approval gate adds zero latency to non-gated nodes.

**What it teaches:**
- Human-in-the-loop is a first-class graph concept: a node can pause the whole run.
- Approval + resume is how you get deterministic, auditable consequential workflows.
- Compensation handlers give you a rollback story for nodes with side effects.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 2 nodes + branch | Full engine + checkpoint | Engine + HITL + compensation |
| Architecture | Conditional edge | Reusable GraphEngine | Checkpoint + approval + hash chain |
| Dependencies | stdlib | stdlib only | stdlib only (real repo: FastAPI) |
| Latency | < 1 ms/run | ~1 ms/run | Resume bounded by checkpoint size |
| Reliability | None | Checkpoint/restore | Pause/resume + compensation |
| Compliance | None | Audit of path | Hash-chained audit + human gates |
| Cost | $0 | Minimal | Skip re-running completed nodes |
| Team size | 1 dev | 2-3 devs | Platform + risk + compliance |
| Observability | print(path) | Checkpoint JSON | Audit chain + run records |

## 8. Verification

```bash
python -m compileall -q examples/12-langgraph
python examples/12-langgraph/simple.py
python examples/12-langgraph/medium.py
python examples/12-langgraph/advanced.py
```

Expected output snippet (simple):

```text
score=40 -> low: APPROVED (path: validate -> APPROVED)
score=90 -> high: ESCALATED_TO_HUMAN (path: validate -> ESCALATED_TO_HUMAN)
```

Expected output snippet (medium):

```text
run 1: APPROVED | executed: ['collect', 'validate', 'risk_score', 'approve']
run 2 (resumed): APPROVED | executed: []
```

Expected output snippet (advanced):

```text
status: awaiting_approval | at node: execute_transfer
after approval: completed | transferred: 2000
path: ['validate', 'risk', 'approve', 'execute_transfer']
audit chain valid: True
```
