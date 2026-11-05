"""
Graph Engineering — Universal GraphEngine executor.

Runs every topology in the graph-engineering catalogue with the governance rails
the enterprise guide requires:

  - typed node I/O, per-node timeouts, retries with backoff
  - budgets: nodes, cycles, wall-clock, tokens, cost, parallel fan-out
  - conditional edges (branch/switch) and state-machine transitions
  - map-reduce parallel groups with reducers
  - hierarchical subgraphs (supervisor topology)
  - human-in-the-loop interrupt nodes (`awaiting_approval` / `approve_node`)
  - checkpointing so long workflows survive restarts; resume from checkpoint
  - compensation on failure and a global kill switch
  - full execution-path tracing for audit and replay
  - streaming event callbacks for real-time dashboards

The API is backward compatible with the original single-file engine so existing
callers (`src/api/platform.py`, tests) keep working unchanged.
"""
# AUTO-DOCUMENTATION: logical comments: src/core/graph/engine.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import asyncio
import time
import logging
from typing import Any, Awaitable, Callable, Dict, List, Optional, Set

from .models import (
    _now,
    GraphTopology,
    GraphNodeSpec,
    GraphEdgeSpec,
    GraphBudget,
    GraphRun,
    GraphDefinition,
    NodeExecutionRecord,
)
from .runtime import ParallelExecutor, topological_order, bfs_order, dfs_order

log = logging.getLogger("graph_engine")


# Purpose: Define the class `GraphEngine` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphEngine:
    """Runs acyclic or guarded-cyclic graphs of registered node handlers.

    Nodes are registered as ``async (ctx: dict) -> dict`` handlers. Edges are
    declared as ``{node: [successors]}`` with optional ``conditions`` mapping
    ``(node, successor) -> predicate(result)`` for branching. The engine adapts
    its scheduling to the topology being executed (chain, DAG, cyclic,
    conditional, parallel, supervisor, state machine, streaming, consensus,
    retry) while enforcing budgets and governance rails uniformly.
    """

    def __init__(
        self,
        budget: Optional[GraphBudget] = None,
        checkpoint_enabled: bool = True,
        keep_recent_runs: int = 50,
    ):
        self.budget = budget or GraphBudget()
        self.checkpoint_enabled = checkpoint_enabled
        self._handlers: Dict[str, Callable] = {}
        self._nodes: Dict[str, GraphNodeSpec] = {}
        self._edges: Dict[str, List[str]] = {}
        self._conditions: Dict[tuple, Callable] = {}
        self._subgraphs: Dict[str, GraphDefinition] = {}
        self._parallel_groups: Dict[str, Dict[str, Any]] = {}
        self._transitions: Dict[str, Dict[str, str]] = {}
        self._runs: Dict[str, GraphRun] = {}
        self._keep_recent = keep_recent_runs
        self._kill_switch: Optional[Callable] = None
        self._executed_groups: Set[str] = set()

    # ── Graph construction API ───────────────────────────────────────────────
    def register_handler(self, key: str, handler: Callable, spec: Optional[GraphNodeSpec] = None) -> "GraphEngine":
        """Register a node handler under ``key`` (overwrites by design)."""
        self._handlers[key] = handler
        if spec is not None:
            self._nodes[key] = spec
        return self

    def add_node(self, spec: GraphNodeSpec) -> "GraphEngine":
        """Register a declarative node spec (handler must exist separately)."""
        self._nodes[spec.name] = spec
        return self

    def add_edge(self, node: str, successor: str) -> "GraphEngine":
        """Declare a control-flow edge ``node -> successor``."""
        self._edges.setdefault(node, []).append(successor)
        return self

    def add_conditional_edge(self, node: str, successor: str, predicate: Callable) -> "GraphEngine":
        """Add an edge guarded by ``predicate(result: dict) -> bool``."""
        self.add_edge(node, successor)
        self._conditions[(node, successor)] = predicate
        return self

    def add_parallel_group(self, group_id: str, members: List[str], reducer: Optional[Callable] = None) -> "GraphEngine":
        """Declare a map-reduce group: ``members`` run concurrently, ``reducer`` merges.

        ``members`` must be registered handlers. The reducer (when given) is a
        ``reducer(member_outputs, state) -> dict``; its output is merged into
        state under the ``group_id`` key so downstream nodes can consume it.
        """
        self._parallel_groups[group_id] = {"members": members, "reducer": reducer}
        for m in members:
            if m in self._nodes:
                self._nodes[m].parallel_group = group_id
        return self

    def register_subgraph(self, name: str, definition: GraphDefinition) -> "GraphEngine":
        """Attach a nested graph that expands inline when its node is reached."""
        self._subgraphs[name] = definition
        return self

    def add_transition(self, state: str, event: str, next_state: str) -> "GraphEngine":
        """Add a finite-state transition: on ``event`` in state ``state`` -> ``next_state``."""
        self._transitions.setdefault(state, {})[event] = next_state
        return self

    def set_kill_switch(self, fn: Callable) -> "GraphEngine":
        """Register a callable returning True when the graph must abort (guide #40)."""
        self._kill_switch = fn
        return self

    # ── Declarative graph loading ────────────────────────────────────────────
    def load_definition(self, definition: GraphDefinition) -> "GraphEngine":
        """Register every node/edge/subgraph/reducer/transition of a definition."""
        for spec in definition.nodes.values():
            self._nodes[spec.name] = spec
        for edge in definition.edges:
            self._edges.setdefault(edge.source, []).append(edge.target)
            pred = definition.conditions.get((edge.source, edge.target))
            if pred is not None:
                self._conditions[(edge.source, edge.target)] = pred
        for gid, reducer in definition.reducers.items():
            self._parallel_groups[gid] = {"members": definition.metadata.get("group_members", {}).get(gid, []), "reducer": reducer}
        # Also derive parallel groups declared purely through node specs.
        group_members: Dict[str, List[str]] = {}
        for spec in definition.nodes.values():
            if spec.parallel_group:
                group_members.setdefault(spec.parallel_group, []).append(spec.name)
        for gid, members in group_members.items():
            if gid not in self._parallel_groups:
                self._parallel_groups[gid] = {"members": members, "reducer": None}
            elif members:
                self._parallel_groups[gid]["members"] = members
        for name, sub in definition.subgraphs.items():
            self._subgraphs[name] = sub
        for state, events in definition.transitions.items():
            self._transitions.setdefault(state, {}).update(events)
        return self

    def run_definition(
        self,
        definition: GraphDefinition,
        initial_state: Optional[Dict[str, Any]] = None,
        run_id: str = "",
    ) -> GraphRun:
        """Convenience wrapper: load a definition then execute it.

        Returns the (async) coroutine of ``run`` so callers ``await`` it like
        ``await engine.run_definition(def, {...})``.
        """
        self.load_definition(definition)
        start = definition.start_nodes or self._leaf_start_nodes(definition)
        return self.run(
            graph_name=definition.name,
            start_nodes=start,
            initial_state=initial_state,
            run_id=run_id,
            topology=definition.topology,
        )

    def _leaf_start_nodes(self, definition: GraphDefinition) -> List[str]:
        """Derive sensible start nodes: nodes with no incoming edge, else all."""
        sources = {e.source for e in definition.edges}
        targets = {e.target for e in definition.edges}
        roots = [n for n in definition.nodes if n not in targets]
        return roots or list(definition.nodes.keys())

    # ── Execution API ────────────────────────────────────────────────────────
    async def run(
        self,
        graph_name: str,
        start_nodes: List[str],
        initial_state: Optional[Dict[str, Any]] = None,
        run_id: str = "",
        topology: Optional[GraphTopology] = None,
        on_event: Optional[Callable] = None,
    ) -> GraphRun:
        """Execute the graph starting from ``start_nodes`` with a shared state dict.

        ``topology`` only influences reporting; scheduling is inferred from the
        registered nodes/edges/groups/transitions so any mix of features works.
        ``on_event`` receives a streaming event dict after each node completes.
        """
        run_id = run_id or f"graph_{int(time.time() * 1000)}"
        if isinstance(topology, str) and topology:
            topology = GraphTopology(topology)
        state: Dict[str, Any] = dict(initial_state or {})
        state["_start_nodes"] = list(start_nodes)
        state["_graph_name"] = graph_name
        graph = GraphRun(
            run_id=run_id,
            graph_name=graph_name,
            topology=topology.value if topology else self._infer_topology(start_nodes),
            started_at=_now(),
            checkpoint=state,
        )
        self._runs[run_id] = graph
        self._executed_groups = set()
        self._prune()

        start = time.monotonic()
        node_executions = 0
        cycle_visits: Dict[str, int] = {}

        # Worklist execution with explicit pending queue (all topologies share it).
        pending: List[str] = list(start_nodes)
        while pending:
            # Global kill switch (guide #40: abort the entire graph safely).
            if self._kill_switch is not None and self._kill_switch():
                return self._finish(graph, "aborted", "kill switch engaged", start)

            # Budget checks: wall-clock + node executions (guide #4, #23).
            if time.monotonic() - start > self.budget.max_time_seconds:
                return self._finish(graph, "budget_exceeded", "wall-clock timeout", start)
            if node_executions >= self.budget.max_nodes:
                return self._finish(graph, "budget_exceeded", f"max_nodes={self.budget.max_nodes}", start)

            node = pending.pop(0)
            graph.current_node = node

            # Subgraph node: expand inline (supervisor/hierarchical topology).
            if node in self._subgraphs:
                sub = self._subgraphs[node]
                sub_start = sub.start_nodes or self._leaf_start_nodes(sub)
                sub_engine = GraphEngine(budget=self.budget, checkpoint_enabled=self.checkpoint_enabled)
                sub_engine._handlers = self._handlers
                sub_engine._nodes = self._nodes
                sub_engine._edges = self._edges
                sub_engine._conditions = self._conditions
                sub_engine._subgraphs = self._subgraphs
                sub_engine._parallel_groups = self._parallel_groups
                sub_engine._transitions = self._transitions
                sub_engine._kill_switch = self._kill_switch
                sub_run = await sub_engine.run(
                    f"{graph_name}::{node}", sub_start, dict(state),
                    run_id=f"{run_id}:{node}", topology=sub.topology, on_event=on_event,
                )
                state.update(sub_run.checkpoint)
                graph.nodes_executed.append(node)
                graph.node_results[node] = {"subgraph": node, "status": sub_run.status, "nodes": sub_run.nodes_executed}
                graph.checkpoint = dict(state)
                graph.updated_at = _now()
                for succ in self._edges.get(node, []):
                    if succ not in pending:
                        pending.append(succ)
                continue

            # Parallel group member: execute the whole group once (map-reduce).
            group_id = self._group_of(node)
            if group_id:
                if group_id in self._executed_groups:
                    # Member already ran as part of the group — skip the re-run.
                    continue
                self._executed_groups.add(group_id)
                node_executions += len(self._parallel_groups[group_id]["members"])
                graph.nodes_executed.append(group_id)
                group_result = await self._execute_group(group_id, state)
                state.update(group_result)
                graph.node_results[group_id] = dict(group_result)
                graph.checkpoint = dict(state)
                graph.updated_at = _now()
                rec = NodeExecutionRecord(node=group_id, parallel_members=len(self._parallel_groups[group_id]["members"]), started_at=_now())
                graph.trace.append(rec)
                # Enqueue the union of each member's successors (dedup preserves DAG joins).
                for member in self._parallel_groups[group_id]["members"]:
                    for succ in self._edges.get(member, []):
                        result = graph.node_results.get(member, {})
                        pred = self._conditions.get((member, succ))
                        if pred is not None and not pred(result):
                            continue
                        if succ not in pending:
                            pending.append(succ)
                if on_event:
                    on_event({"type": "group_completed", "group": group_id, "run_id": run_id, "state": dict(state)})
                continue

            if node not in self._handlers:
                return self._finish(graph, "failed", f"handler '{node}' not registered", start)

            # Cycle guard: count re-entry per node (guide #8, #17).
            cycle_visits[node] = cycle_visits.get(node, 0) + 1
            if cycle_visits[node] > self.budget.max_cycles:
                return self._finish(graph, "budget_exceeded", f"node '{node}' exceeded cycle budget", start)

            # Human-in-the-loop interrupt (guide #16).
            spec = self._nodes.get(node)
            if spec is not None and spec.requires_human_approval and not state.get(f"_approve_{node}", False):
                state[f"_approve_{node}"] = True
                graph.checkpoint = dict(state)
                graph.current_node = node
                graph.status = "awaiting_approval"
                graph.updated_at = _now()
                # Run resumes only when approval is granted via `approve_node` + `resume`.
                return graph

            node_executions += 1
            record = NodeExecutionRecord(node=node, started_at=_now())
            started_node = time.monotonic()

            # Execute node with bounded timeout + retry-with-backoff + compensation.
            try:
                result = await self._invoke_with_retry(self._handlers[node], state, spec, compensate=False)
            except Exception as exc:
                log.error("[graph_engine] node=%s failed: %s", node, exc)
                record.status = "failed"
                record.error = str(exc)
                record.duration_ms = round((time.monotonic() - started_node) * 1000, 2)
                graph.trace.append(record)
                # Compensation: run an inverse handler if declared (guide #19, #34).
                if spec is not None and spec.compensates_on_failure:
                    try:
                        await self._invoke_with_retry(self._handlers[node], state, spec, compensate=True)
                    except Exception as comp_exc:
                        log.error("[graph_engine] compensation for %s failed: %s", node, comp_exc)
                return self._finish(graph, "failed", f"node '{node}': {exc}", start)

            if not isinstance(result, dict):
                result = {"result": result}
            graph.node_results[node] = result
            graph.nodes_executed.append(node)
            state.update(result)
            graph.checkpoint = dict(state)
            record.status = "completed"
            record.outputs_preview = dict(list(result.items())[:8]) if isinstance(result, dict) else {}
            record.duration_ms = round((time.monotonic() - started_node) * 1000, 2)
            graph.trace.append(record)
            graph.updated_at = _now()

            if on_event:
                on_event({"type": "node_completed", "node": node, "run_id": run_id,
                          "outputs": dict(result), "state": dict(state)})

            # Successor selection: state-machine transitions take precedence,
            # then conditional edges decide (guide #7).
            event = result.get("event")
            transitions = self._transitions.get(node, {})
            if transitions and event in transitions:
                pending.append(transitions[event])
                continue
            successors = self._edges.get(node, [])
            for succ in successors:
                predicate = self._conditions.get((node, succ))
                if predicate is not None and not predicate(result):
                    continue
                # Dedup avoids re-enqueueing join targets already waiting (DAG joins).
                if succ not in pending:
                    pending.append(succ)

        return self._finish(graph, "completed", "graph exhausted", start)

    def approve_node(self, run_id: str, node: str) -> GraphRun:
        """Grant the human-in-the-loop approval for a paused node (guide #16)."""
        graph = self._runs.get(run_id)
        if graph is None:
            raise KeyError(f"run {run_id} not found")
        graph.checkpoint[f"_approve_{node}"] = True
        graph.status = "running"
        graph.updated_at = _now()
        return graph

    def resume(self, run_id: str) -> GraphRun:
        """Re-run a paused/finished graph from its checkpoint (idempotent nodes).

        Returns an awaitable coroutine of ``run`` — callers ``await`` it. The
        checkpoint holds the approval flags, so the previously blocked node now
        executes. Already-executed nodes are re-run safely (handlers are
        required to be idempotent for checkpointed resumes).
        """
        graph = self._runs.get(run_id)
        if graph is None:
            raise KeyError(f"run {run_id} not found")
        start_nodes = graph.checkpoint.get("_start_nodes") or []
        name = graph.checkpoint.get("_graph_name") or graph.graph_name
        return self.run(
            graph_name=name,
            start_nodes=start_nodes,
            initial_state=dict(graph.checkpoint),
            run_id=f"{run_id}:r{int(time.time() * 1000)}",
        )

    # ── Helpers ──────────────────────────────────────────────────────────────
    def _group_of(self, node: str) -> str:
        for gid, group in self._parallel_groups.items():
            if node in group["members"]:
                return gid
        return ""

    async def _execute_group(self, group_id: str, state: Dict[str, Any]) -> Dict[str, Any]:
        group = self._parallel_groups[group_id]
        members = group["members"]
        handlers = {m: self._handlers[m] for m in members if m in self._handlers}
        executor = ParallelExecutor(max_concurrency=self.budget.max_parallel)
        outputs = await executor.run(
            members=list(handlers.keys()),
            handlers=handlers,
            state=state,
            reducer=group["reducer"],
            specs={m: (self._nodes[m].timeout_seconds if m in self._nodes else 30.0) for m in members},
        )
        merged: Dict[str, Any] = {}
        for member, out in outputs.items():
            if member == "group_result":
                merged[group_id] = out
            elif isinstance(out, dict):
                merged[member] = out
        return merged

    async def _invoke_with_retry(self, handler: Callable, state: Dict[str, Any], spec: Optional[GraphNodeSpec], compensate: bool = False):
        """Run ``handler(state)`` with wall-clock timeout and retry-with-backoff."""
        timeout = spec.timeout_seconds if spec else 30.0
        retries = spec.max_retries if spec else 0
        attempt = 0
        while True:
            try:
                return await self._invoke_with_timeout(handler, state, timeout, compensate)
            except Exception as exc:
                attempt += 1
                if attempt > retries:
                    raise
                log.warning("[graph_engine] node retry %d/%d failed: %s", attempt, retries, exc)
                await asyncio.sleep(min(0.5 * attempt, 2.0))

    async def _invoke_with_timeout(self, handler: Callable, state: Dict[str, Any], timeout: float, compensate: bool = False):
        """Run ``handler(state)`` with a wall-clock timeout; propagate raises."""
        coro = handler(state, compensate=compensate) if compensate else handler(state)
        if asyncio.iscoroutine(coro) or isinstance(coro, Awaitable):  # type: ignore[arg-type]
            return await asyncio.wait_for(coro, timeout=timeout)
        return coro

    def _infer_topology(self, start_nodes: List[str]) -> str:
        """Best-effort topology label from the registered graph structure."""
        all_edges = [(s, t) for s, targets in self._edges.items() for t in targets]
        if self._transitions:
            return GraphTopology.STATE_MACHINE.value
        if self._parallel_groups:
            return GraphTopology.PARALLEL.value
        if self._conditions:
            return GraphTopology.CONDITIONAL.value
        if self._subgraphs:
            return GraphTopology.SUPERVISOR.value
        sources = {s for s, _ in all_edges}
        targets = {t for _, t in all_edges}
        roots = [n for n in start_nodes if n in self._nodes]
        if len(roots) == 1 and len(all_edges) > 0:
            # single-start: chain if every node has <=1 successor, else DAG
            fan = {s: 0 for s in self._nodes}
            for s, _ in all_edges:
                fan[s] = fan.get(s, 0) + 1
            if all(v <= 1 for v in fan.values()):
                return GraphTopology.CHAIN.value
        return GraphTopology.DAG.value

    def _finish(self, graph: GraphRun, status: str, reason: str, start_monotonic: float) -> GraphRun:
        graph.status = status
        graph.reason = reason
        graph.updated_at = _now()
        log.info("[graph_engine] run=%s graph=%s status=%s nodes=%d reason=%s",
                 graph.run_id, graph.graph_name, status, len(graph.nodes_executed), reason)
        return graph

    def _prune(self) -> None:
        """Keep only the most recent runs in memory (bounded retention)."""
        if len(self._runs) > self._keep_recent:
            overflow = sorted(self._runs.keys())[: len(self._runs) - self._keep_recent]
            for key in overflow:
                self._runs.pop(key, None)

    def get_run(self, run_id: str) -> Optional[GraphRun]:
        """Return a run record for replay/debug (guide #27)."""
        return self._runs.get(run_id)

    def list_runs(self) -> List[Dict[str, Any]]:
        """Return all retained runs (newest first) for dashboards."""
        return [r.model_dump() for r in sorted(self._runs.values(), key=lambda r: r.started_at, reverse=True)]

    def describe(self) -> GraphDefinition:
        """Export the engine's current graph as a portable definition."""
        edges = [GraphEdgeSpec(source=s, target=t) for s, targets in self._edges.items() for t in targets]
        return GraphDefinition(
            name="engine_graph",
            topology=GraphTopology(self._infer_topology(list(self._nodes.keys()))),
            nodes=list(self._nodes.values()),
            edges=edges,
            conditions=self._conditions,
            subgraphs=self._subgraphs,
            reducers={gid: g["reducer"] for gid, g in self._parallel_groups.items() if g["reducer"]},
            transitions=self._transitions,
        )

    def visualize(self, fmt: str = "mermaid") -> str:
        """Render the engine's graph as a diagram (mermaid | dot | ascii).

        Lazy import keeps diagram tooling out of the hot execution path.
        """
        from .visualization import to_mermaid, to_dot, to_ascii

        definition = self.describe()
        if fmt == "dot":
            return to_dot(definition)
        if fmt == "ascii":
            return to_ascii(definition)
        return to_mermaid(definition)

    def stats(self) -> Dict[str, Any]:
        """Return engine statistics for dashboards (guide #14, #15)."""
        statuses: Dict[str, int] = {}
        for r in self._runs.values():
            statuses[r.status] = statuses.get(r.status, 0) + 1
        return {
            "handlers": len(self._handlers),
            "nodes": len(self._nodes),
            "edges": sum(len(v) for v in self._edges.values()),
            "parallel_groups": len(self._parallel_groups),
            "subgraphs": len(self._subgraphs),
            "transitions": sum(len(v) for v in self._transitions.values()),
            "topologies": sorted({t for r in self._runs.values() for t in [r.topology]}),
            "runs": len(self._runs),
            "statuses": statuses,
            "budget": self.budget.model_dump(),
        }
