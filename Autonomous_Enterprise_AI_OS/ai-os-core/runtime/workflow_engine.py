import asyncio
import json
import logging
import uuid
from enum import Enum
from typing import Any, Callable, Optional

from langgraph.graph import END, StateGraph
from langgraph.graph.state import CompiledStateGraph

logger = logging.getLogger(__name__)


class WorkflowStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class WorkflowNode:
    def __init__(self, name: str, handler: Callable, retries: int = 0, timeout: int = 300):
        self.name = name
        self.handler = handler
        self.retries = retries
        self.timeout = timeout


class WorkflowDefinition:
    def __init__(self, name: str, description: str = ""):
        self.id = str(uuid.uuid4())
        self.name = name
        self.description = description
        self.nodes: list[WorkflowNode] = []

    def add_node(self, node: WorkflowNode):
        self.nodes.append(node)
        return self


class WorkflowState(dict):
    workflow_id: str
    status: WorkflowStatus
    current_node: str
    context: dict[str, Any]
    outputs: dict[str, Any]
    errors: list[str]


class WorkflowEngine:
    def __init__(self):
        self.definitions: dict[str, WorkflowDefinition] = {}
        self.instances: dict[str, WorkflowState] = {}

    def register(self, definition: WorkflowDefinition):
        self.definitions[definition.name] = definition

    def build_graph(self, definition: WorkflowDefinition) -> CompiledStateGraph:
        workflow = StateGraph(WorkflowState)
        for i, node in enumerate(definition.nodes):
            workflow.add_node(node.name, self._node_fn(node))
        for i in range(len(definition.nodes) - 1):
            workflow.add_edge(definition.nodes[i].name, definition.nodes[i + 1].name)
        if definition.nodes:
            workflow.set_entry_point(definition.nodes[0].name)
            workflow.add_edge(definition.nodes[-1].name, END)
        return workflow.compile()

    def _node_fn(self, node: WorkflowNode):
        async def fn(state: WorkflowState) -> WorkflowState:
            state["current_node"] = node.name
            for attempt in range(node.retries + 1):
                try:
                    result = await asyncio.wait_for(node.handler(state), timeout=node.timeout)
                    state["outputs"][node.name] = result
                    break
                except asyncio.TimeoutError:
                    logger.warning("Node %s timed out (attempt %d/%d)", node.name, attempt + 1, node.retries + 1)
                    if attempt == node.retries:
                        raise
                except Exception as e:
                    logger.error("Node %s failed: %s (attempt %d/%d)", node.name, e, attempt + 1, node.retries + 1)
                    if attempt == node.retries:
                        state["errors"].append(f"{node.name}: {str(e)}")
                        raise
            return state
        return fn

    async def execute(self, workflow_name: str, context: dict) -> dict:
        definition = self.definitions.get(workflow_name)
        if not definition:
            raise ValueError(f"Unknown workflow: {workflow_name}")

        wf_id = str(uuid.uuid4())
        initial: WorkflowState = WorkflowState({
            "workflow_id": wf_id,
            "status": WorkflowStatus.RUNNING,
            "current_node": "",
            "context": context,
            "outputs": {},
            "errors": [],
        })
        self.instances[wf_id] = initial

        try:
            graph = self.build_graph(definition)
            result = await graph.ainvoke(initial)
            result["status"] = WorkflowStatus.COMPLETED
            self.instances[wf_id] = result
            return result
        except Exception as e:
            initial["status"] = WorkflowStatus.FAILED
            initial["errors"].append(str(e))
            self.instances[wf_id] = initial
            return initial

    def get_status(self, workflow_id: str) -> Optional[dict]:
        instance = self.instances.get(workflow_id)
        if instance:
            return {
                "workflow_id": instance["workflow_id"],
                "status": instance["status"].value if isinstance(instance["status"], WorkflowStatus) else instance["status"],
                "current_node": instance.get("current_node"),
                "completed_nodes": list(instance.get("outputs", {}).keys()),
                "errors": instance.get("errors", []),
            }
        return None
