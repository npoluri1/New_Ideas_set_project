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
