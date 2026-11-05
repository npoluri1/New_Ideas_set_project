"""
Graph Engineering — Typed data models.

Every graph built and executed by the platform is described with these models.
They encode the enterprise requirements from the guide: typed node I/O (#3),
budgets (#23), checkpointable runs (#9), and full execution tracing (#26-#27).
"""
# AUTO-DOCUMENTATION: logical comments: src/core/graph/models.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import time
from enum import Enum
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, Field


# Purpose: Define the class `GraphTopology` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphTopology(str, Enum):
    """The full catalogue of graph engineering topology types.

    These are the current mainstream graph engineering architectures used in
    production agentic systems (LangGraph, Temporal, DAG schedulers, etc.):
    """
    CHAIN = "chain"                       # linear single-path pipeline
    DAG = "dag"                           # directed acyclic graph with join points
    CYCLIC = "cyclic"                     # recurrence/feedback loops with guards
    CONDITIONAL = "conditional"           # branch / switch / router graphs
    PARALLEL = "parallel"                 # map-reduce: fan-out, execute, fan-in
    SUPERVISOR = "supervisor"             # hierarchical: supervisor → subgraphs
    STATE_MACHINE = "state_machine"       # finite-state transitions
    STREAMING = "streaming"               # event-driven producer/processor graph
    CONSENSUS = "consensus"               # multi-agent voting / aggregation
    RETRY = "retry"                       # resilient retry chain with backoff


# Purpose: Define the class `GraphNodeSpec` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphNodeSpec(BaseModel):
    """Declarative node definition: one responsibility, explicit I/O schema.

    ``role`` and ``tags`` let operators classify nodes for governance; they are
    carried by the API and visualisations but do not change execution. Fields
    ``requires_human_approval`` / ``compensates_on_failure`` / ``max_retries``
    enable the HITL, compensation, and retry rails of the engine.
    """
    name: str
    handler: str = ""                     # registered handler key (defaults to name)
    description: str = ""
    role: str = "process"                 # data_loader | analyst | executor | router | reducer | ...
    timeout_seconds: float = 30.0
    requires_human_approval: bool = False
    compensates_on_failure: bool = False
    max_retries: int = 0
    parallel_group: str = ""              # non-empty => member of a fan-out group
    input_schema: Dict[str, Any] = Field(default_factory=dict)
    output_schema: Dict[str, Any] = Field(default_factory=dict)
    tags: List[str] = Field(default_factory=list)


# Purpose: Define the class `GraphEdgeSpec` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphEdgeSpec(BaseModel):
    """Declarative edge: control/data flow between two nodes.

    ``condition`` names an optional predicate registered on the engine by
    ``(source, target)`` — it is stored as a *description* string here so the
    model stays JSON-serialisable; the callable lives on the engine.
    """
    source: str
    target: str
    condition: Optional[str] = None       # description of the gate (human readable)
    weight: float = 1.0
    label: str = ""


# Purpose: Define the class `GraphBudget` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphBudget(BaseModel):
    """Per-run budgets that bound graph execution (guide #23)."""
    max_nodes: int = 64
    max_cycles: int = 5
    max_time_seconds: float = 300.0
    max_tokens: int = 64000
    max_cost_usd: float = 2.0
    max_parallel: int = 8                 # concurrent fan-out members


# Purpose: Define the class `NodeExecutionRecord` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class NodeExecutionRecord(BaseModel):
    """One line of the execution trace: who ran, for how long, with what I/O.

    Kept on every ``GraphRun`` so paths can be replayed and audited (#26-#27).
    """
    node: str
    status: str = "completed"             # completed | failed | skipped | awaiting_approval
    started_at: str = ""
    duration_ms: float = 0.0
    inputs_preview: Dict[str, Any] = Field(default_factory=dict)
    outputs_preview: Dict[str, Any] = Field(default_factory=dict)
    error: str = ""
    parallel_members: int = 1


# Purpose: Define the class `GraphRun` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphRun(BaseModel):
    """Full record of one graph execution (checkpointable + replayable)."""
    run_id: str
    graph_name: str
    topology: str = "dag"
    status: str = "pending"               # pending | running | completed | failed | aborted | budget_exceeded | awaiting_approval
    current_node: str = ""
    nodes_executed: List[str] = Field(default_factory=list)
    node_results: Dict[str, Any] = Field(default_factory=dict)
    checkpoint: Dict[str, Any] = Field(default_factory=dict)
    trace: List[NodeExecutionRecord] = Field(default_factory=list)
    reason: str = ""
    started_at: str = ""
    updated_at: str = ""


# Purpose: Define the class `GraphDefinition` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphDefinition:
    """Plain (non-pydantic) declarative graph — the portable contract.

    A ``GraphDefinition`` is topology + nodes + edges + metadata plus optional
    ``conditions`` (callables keyed by ``(source, target)``) and ``subgraphs``
    (nested definitions for the supervisor/hierarchical topology). Using a plain
    class (instead of a pydantic model) keeps callables inside the graph while
    ``to_dict()`` / ``from_dict()`` provide JSON portability.
    """

    def __init__(
        self,
        name: str,
        topology: GraphTopology = GraphTopology.DAG,
        description: str = "",
        nodes: Optional[List[GraphNodeSpec]] = None,
        edges: Optional[List[GraphEdgeSpec]] = None,
        conditions: Optional[Dict[tuple, Callable]] = None,
        subgraphs: Optional[Dict[str, "GraphDefinition"]] = None,
        start_nodes: Optional[List[str]] = None,
        metadata: Optional[Dict[str, Any]] = None,
        reducers: Optional[Dict[str, Callable]] = None,   # group_id -> reducer handler
        transitions: Optional[Dict[str, Dict[str, str]]] = None,  # state -> {event: next_state}
    ):
        self.name = name
        self.topology = topology
        self.description = description
        self.nodes: Dict[str, GraphNodeSpec] = {n.name: n for n in (nodes or [])}
        self.edges: List[GraphEdgeSpec] = edges or []
        self.conditions: Dict[tuple, Callable] = conditions or {}
        self.subgraphs: Dict[str, GraphDefinition] = subgraphs or {}
        self.start_nodes: List[str] = start_nodes or []
        self.metadata: Dict[str, Any] = metadata or {}
        self.reducers: Dict[str, Callable] = reducers or {}
        self.transitions: Dict[str, Dict[str, str]] = transitions or {}

    def add_node(self, spec: GraphNodeSpec) -> "GraphDefinition":
        self.nodes[spec.name] = spec
        return self

    def add_edge(self, source: str, target: str, condition: Optional[Callable] = None, label: str = "") -> "GraphDefinition":
        edge = GraphEdgeSpec(
            source=source,
            target=target,
            condition=(f"predicate {condition.__name__}" if condition else None),
            label=label,
        )
        self.edges.append(edge)
        if condition is not None:
            self.conditions[(source, target)] = condition
        return self

    def add_subgraph(self, name: str, sub: "GraphDefinition") -> "GraphDefinition":
        self.subgraphs[name] = sub
        return self

    def set_reducer(self, group_id: str, reducer: Callable) -> "GraphDefinition":
        self.reducers[group_id] = reducer
        return self

    def to_dict(self) -> Dict[str, Any]:
        """Serialise to a JSON-safe dict (callables replaced by descriptions)."""
        return {
            "name": self.name,
            "topology": self.topology.value if isinstance(self.topology, GraphTopology) else str(self.topology),
            "description": self.description,
            "start_nodes": self.start_nodes,
            "nodes": [n.model_dump() for n in self.nodes.values()],
            "edges": [e.model_dump() for e in self.edges],
            "subgraphs": {k: v.to_dict() for k, v in self.subgraphs.items()},
            "reducers": {k: getattr(v, "__name__", str(v)) for k, v in self.reducers.items()},
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "GraphDefinition":
        """Rebuild a definition from the JSON-safe representation."""
        nodes = [GraphNodeSpec(**n) for n in data.get("nodes", [])]
        edges = [GraphEdgeSpec(**e) for e in data.get("edges", [])]
        subs = {k: cls.from_dict(v) for k, v in data.get("subgraphs", {}).items()}
        return cls(
            name=data["name"],
            topology=GraphTopology(data.get("topology", "dag")),
            description=data.get("description", ""),
            nodes=nodes,
            edges=edges,
            start_nodes=data.get("start_nodes", []),
            subgraphs=subs,
            metadata=data.get("metadata", {}),
        )


# Purpose: Define the function `_now` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _now() -> str:
    """UTC timestamp used for run records (ISO-8601 second precision)."""
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
