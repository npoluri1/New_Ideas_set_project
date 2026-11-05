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
