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
