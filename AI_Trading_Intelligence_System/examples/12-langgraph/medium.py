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
