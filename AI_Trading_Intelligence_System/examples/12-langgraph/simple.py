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
