"""
Graph Engineering — Declarative topology builders.

One builder per graph-engineering topology type. Each returns a
``GraphDefinition`` that the ``GraphEngine`` can load and execute, so a graph
is declared in data (portable, visualisable, testable) rather than scattered
across imperative registration calls.

Topology catalogue (the current mainstream types):
  chain / dag / cyclic / conditional / parallel (map-reduce) / supervisor /
  state_machine / streaming / consensus / retry
"""
# AUTO-DOCUMENTATION: logical comments: src/core/graph/topologies.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable, Dict, List, Optional

from .models import GraphTopology, GraphNodeSpec, GraphEdgeSpec, GraphDefinition

log = logging.getLogger("graph_topologies")


# Purpose: Define the function `_spec` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _spec(name: str, default_role: str, kwargs: Dict[str, Any]) -> GraphNodeSpec:
    """Build a node spec; caller-provided ``role`` wins over the topology default."""
    merged = dict(kwargs.get(name, {}))
    merged.setdefault("role", default_role)
    return GraphNodeSpec(name=name, **merged)


# Purpose: Define the function `chain` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def chain(name: str, node_names: List[str], **node_kwargs) -> GraphDefinition:
    """Linear pipeline: n1 -> n2 -> ... -> nk. The simplest topology."""
    nodes = [_spec(n, "process", node_kwargs) for n in node_names]
    edges = [GraphEdgeSpec(source=node_names[i], target=node_names[i + 1]) for i in range(len(node_names) - 1)]
    return GraphDefinition(name=name, topology=GraphTopology.CHAIN, nodes=nodes, edges=edges, start_nodes=[node_names[0]])


# Purpose: Define the function `dag` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def dag(name: str, nodes: List[str], edges: List[tuple], start_nodes: Optional[List[str]] = None, **node_kwargs) -> GraphDefinition:
    """Directed acyclic graph with explicit edges and optional joins."""
    specs = [_spec(n, "process", node_kwargs) for n in nodes]
    edge_specs = [GraphEdgeSpec(source=s, target=t) for s, t in edges]
    if start_nodes is None:
        targets = {t for _, t in edges}
        start_nodes = [n for n in nodes if n not in targets] or [nodes[0]]
    return GraphDefinition(name=name, topology=GraphTopology.DAG, nodes=specs, edges=edge_specs, start_nodes=start_nodes)


# Purpose: Define the function `cyclic` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def cyclic(name: str, nodes: List[str], edges: List[tuple], loop: tuple, max_iterations: int = 3, **node_kwargs) -> GraphDefinition:
    """Recurrence graph: a feedback edge `loop` is gated by a stop condition.

    The engine's per-node cycle budget guards runaway loops; the exit edges
    (towards sink nodes) only fire when the loop node reports ``done``.
    """
    specs = [_spec(n, "process", node_kwargs) for n in nodes]

    def _keep_looping(result: Dict[str, Any]) -> bool:
        return bool(result.get("should_continue", False))

    def _done(result: Dict[str, Any]) -> bool:
        return not bool(result.get("should_continue", False))

    src, dst = loop
    # Sink nodes (no outgoing edges) are the natural exit points of the cycle.
    outgoing = {s for s, _ in edges}
    sinks = {t for _, t in edges} - outgoing

    edge_specs: List[GraphEdgeSpec] = []
    conditions: Dict[tuple, Callable] = {}
    for s, t in edges:
        if (s, t) == (src, dst):
            edge_specs.append(GraphEdgeSpec(source=s, target=t, condition="while should_continue"))
            conditions[(s, t)] = _keep_looping
        elif t in sinks:
            edge_specs.append(GraphEdgeSpec(source=s, target=t, condition="when done"))
            conditions[(s, t)] = _done
        else:
            edge_specs.append(GraphEdgeSpec(source=s, target=t))
    return GraphDefinition(
        name=name, topology=GraphTopology.CYCLIC, nodes=specs, edges=edge_specs,
        conditions=conditions,
        metadata={"max_iterations": max_iterations},
    )


# Purpose: Define the function `conditional` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def conditional(name: str, router: str, branches: Dict[str, str], predicates: Dict[str, Callable], **node_kwargs) -> GraphDefinition:
    """Branch / switch topology: a router node fans out to exactly one branch."""
    node_names = [router] + list(branches.values())
    specs = [_spec(n, "router" if n == router else "branch", node_kwargs) for n in node_names]
    edges = [GraphEdgeSpec(source=router, target=branch, condition=f"route -> {branch}") for branch in branches.values()]
    return GraphDefinition(
        name=name, topology=GraphTopology.CONDITIONAL, nodes=specs, edges=edges,
        conditions={(router, branch): predicates.get(branch, lambda _: False) for branch in branches.values()},
        start_nodes=[router],
    )


# Purpose: Define the function `parallel` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def parallel(
    name: str,
    fan_out: str,
    members: List[str],
    fan_in: str,
    edges: List[tuple],
    reducer: Optional[Callable] = None,
    **node_kwargs,
) -> GraphDefinition:
    """Map-reduce topology: fan-out node → concurrent members → fan-in reducer."""
    node_names = [fan_out] + members + [fan_in]
    specs = [
        _spec(n, "fan_out" if n == fan_out else ("fan_in" if n == fan_in else "map"), node_kwargs)
        for n in node_names
    ]
    for spec in specs:
        if spec.name in members:
            spec.parallel_group = name
    edge_specs = [GraphEdgeSpec(source=s, target=t) for s, t in edges]
    # The fan-in node consumes the group result: fan_out -> fan_in via group id.
    edge_specs.append(GraphEdgeSpec(source=fan_out, target=fan_in, label="group result"))
    return GraphDefinition(
        name=name, topology=GraphTopology.PARALLEL, nodes=specs, edges=edge_specs,
        start_nodes=[fan_out], reducers={name: reducer} if reducer else {},
        metadata={"group_members": {name: members}, "fan_out": fan_out, "fan_in": fan_in},
    )


# Purpose: Define the function `supervisor` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def supervisor(name: str, supervisor_node: str, subgraphs: Dict[str, GraphDefinition], **node_kwargs) -> GraphDefinition:
    """Hierarchical topology: a supervisor node delegates to nested subgraphs."""
    root = _spec(supervisor_node, "supervisor", node_kwargs)
    definition = GraphDefinition(
        name=name, topology=GraphTopology.SUPERVISOR, nodes=[root],
        start_nodes=[supervisor_node],
    )
    for sub_name, sub in subgraphs.items():
        definition.add_subgraph(sub_name, sub)
    return definition


# Purpose: Define the function `state_machine` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def state_machine(name: str, states: List[str], transitions: Dict[str, Dict[str, str]], start_state: str, **node_kwargs) -> GraphDefinition:
    """Finite-state machine: states are nodes, transitions react to emitted events."""
    specs = [_spec(s, "state", node_kwargs) for s in states]
    return GraphDefinition(
        name=name, topology=GraphTopology.STATE_MACHINE, nodes=specs,
        start_nodes=[start_state], transitions=transitions,
    )


# Purpose: Define the function `streaming` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def streaming(name: str, producer: str, processors: List[str], consumer: str, edges: List[tuple], **node_kwargs) -> GraphDefinition:
    """Event-driven topology: producer emits events, processors handle them, consumer sinks."""
    node_names = [producer] + processors + [consumer]
    specs = [_spec(n, "producer" if n == producer else ("consumer" if n == consumer else "processor"), node_kwargs) for n in node_names]
    edge_specs = [GraphEdgeSpec(source=s, target=t) for s, t in edges]
    return GraphDefinition(name=name, topology=GraphTopology.STREAMING, nodes=specs, edges=edge_specs, start_nodes=[producer])


# Purpose: Define the function `consensus` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def consensus(name: str, agents: List[str], aggregator: str, votes_key: str = "votes", **node_kwargs) -> GraphDefinition:
    """Multi-agent voting topology: each agent votes, an aggregator decides."""
    specs = [_spec(a, "voter", node_kwargs) for a in agents]
    for spec in specs:
        spec.parallel_group = name
    specs.append(_spec(aggregator, "aggregator", node_kwargs))
    return GraphDefinition(
        name=name, topology=GraphTopology.CONSENSUS, nodes=specs,
        start_nodes=agents, metadata={"votes_key": votes_key, "group_members": {name: agents}},
    )


# Purpose: Define the function `retry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def retry(name: str, node_names: List[str], retries: int = 2, **node_kwargs) -> GraphDefinition:
    """Resilient chain: every node declares ``max_retries`` for transient failures."""
    specs = [_spec(n, "process", node_kwargs) for n in node_names]
    for spec in specs:
        if "max_retries" not in node_kwargs.get(spec.name, {}):
            spec.max_retries = retries
    edges = [GraphEdgeSpec(source=node_names[i], target=node_names[i + 1]) for i in range(len(node_names) - 1)]
    return GraphDefinition(name=name, topology=GraphTopology.RETRY, nodes=specs, edges=edges, start_nodes=[node_names[0]])
