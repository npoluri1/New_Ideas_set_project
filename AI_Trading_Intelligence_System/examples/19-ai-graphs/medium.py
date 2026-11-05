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
