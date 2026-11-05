"""
Workflow State — Manages state for LangGraph-style workflows.
Includes state persistence, checkpointing, and conditional branching.
"""
# AUTO-DOCUMENTATION: logical comments: src/workflows/state.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import uuid
import json
import logging
from typing import Any, Dict, List, Optional
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

log = logging.getLogger("workflow_state")


# Purpose: Define the class `NodeStatus` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class NodeStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    SKIPPED = "skipped"


# Purpose: Define the class `GraphNode` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphNode(BaseModel):
    id: str = Field(default_factory=lambda: f"node_{uuid.uuid4().hex[:8]}")
    name: str
    node_type: str = "process"
    status: str = NodeStatus.PENDING
    input_data: Dict[str, Any] = {}
    output_data: Dict[str, Any] = {}
    error: str = ""
    started_at: str = ""
    completed_at: str = ""


# Purpose: Define the class `GraphEdge` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphEdge(BaseModel):
    source: str
    target: str
    condition: Optional[str] = None
    weight: float = 1.0


# Purpose: Define the class `WorkflowState` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class WorkflowState:
    def __init__(self, workflow_name: str = ""):
        self.workflow_id = f"wf_{uuid.uuid4().hex[:10]}"
        self.workflow_name = workflow_name
        self.nodes: Dict[str, GraphNode] = {}
        self.edges: List[GraphEdge] = []
        self.state: Dict[str, Any] = {}
        self.execution_order: List[str] = []
        self.current_node: Optional[str] = None
        self.status = "idle"
        self.checkpoints: List[Dict] = []
        self.created_at = datetime.now().isoformat()

    def add_node(self, name: str, node_type: str = "process", input_data: Dict = None) -> GraphNode:
        node = GraphNode(name=name, node_type=node_type, input_data=input_data or {})
        self.nodes[name] = node
        return node

    def add_edge(self, source: str, target: str, condition: str = None):
        edge = GraphEdge(source=source, target=target, condition=condition)
        self.edges.append(edge)

    def get_node(self, name: str) -> Optional[GraphNode]:
        return self.nodes.get(name)

    def get_successors(self, node_name: str) -> List[str]:
        return [e.target for e in self.edges if e.source == node_name]

    def update_state(self, key: str, value: Any):
        self.state[key] = value

    def checkpoint(self):
        self.checkpoints.append({
            "state": dict(self.state),
            "node_statuses": {n: self.nodes[n].status for n in self.nodes},
            "timestamp": datetime.now().isoformat(),
        })

    def to_dict(self) -> Dict:
        return {
            "workflow_id": self.workflow_id,
            "workflow_name": self.workflow_name,
            "nodes": {n: node.model_dump() for n, node in self.nodes.items()},
            "edges": [e.model_dump() for e in self.edges],
            "state": self.state,
            "execution_order": self.execution_order,
            "status": self.status,
            "checkpoints": len(self.checkpoints),
        }
