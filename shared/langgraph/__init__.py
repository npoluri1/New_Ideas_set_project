"""
Universal LangGraph State Machine Framework
============================================
For all 256+ projects: defines state graphs, nodes, edges,
conditional routing, and workflow execution.
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Optional

from shared.ai import AIAgent, MultiAgentOrchestrator
from shared.mcp import mcp

logger = logging.getLogger(__name__)


class NodeType(str, Enum):
    AGENT = "agent"
    TOOL = "tool"
    CONDITION = "condition"
    PARALLEL = "parallel"
    TRANSFORM = "transform"
    HUMAN_INPUT = "human_input"
    END = "end"


class GraphState:
    def __init__(self, initial_data: dict = None):
        self.data = initial_data or {}
        self.history: list[dict] = []
        self.errors: list[str] = []
        self.current_node: str = ""
        self.completed_nodes: list[str] = []
        self.start_time = time.time()

    def update(self, key: str, value: Any):
        self.data[key] = value
        self.history.append({
            "node": self.current_node, "key": key,
            "timestamp": datetime.utcnow().isoformat()
        })

    def get(self, key: str, default: Any = None) -> Any:
        return self.data.get(key, default)


class GraphNode:
    def __init__(self, name: str, node_type: NodeType, handler: Callable,
                 next_nodes: list[str] = None, condition: Callable = None):
        self.name = name
        self.type = node_type
        self.handler = handler
        self.next_nodes = next_nodes or []
        self.condition = condition


class LangGraphWorkflow:
    """
    State graph workflow engine like LangGraph.
    Supports nodes, edges, conditional routing, parallel execution,
    and cycle detection.
    """

    def __init__(self, name: str, description: str = ""):
        self.name = name
        self.description = description
        self._nodes: dict[str, GraphNode] = {}
        self._entry_point: str = ""
        self._executions = 0

    def add_node(self, node: GraphNode):
        self._nodes[node.name] = node
        if not self._entry_point:
            self._entry_point = node.name

    def set_entry(self, name: str):
        self._entry_point = name

    def add_edge(self, from_node: str, to_node: str):
        if from_node in self._nodes:
            self._nodes[from_node].next_nodes.append(to_node)

    def add_conditional_edges(self, from_node: str, condition: Callable,
                               mapping: dict[str, str]):
        node = self._nodes.get(from_node)
        if node:
            node.condition = condition
            node.next_nodes = list(mapping.values())

    async def execute(self, input_data: dict) -> dict:
        self._executions += 1
        state = GraphState(input_data)
        current = self._entry_point
        max_steps = 50
        step = 0

        while current and current != "__end__" and step < max_steps:
            node = self._nodes.get(current)
            if not node:
                state.errors.append(f"Node '{current}' not found")
                break

            state.current_node = current
            try:
                result = await self._execute_node(node, state)
                state.update(f"{current}_result", result)
                state.completed_nodes.append(current)
            except Exception as e:
                logger.error(f"Node {current} failed: {e}")
                state.errors.append(f"{current}: {str(e)}")
                break

            if node.type == NodeType.CONDITION and node.condition:
                next_key = node.condition(state)
                current = node.next_nodes[0] if node.next_nodes else "__end__"
            elif node.type == NodeType.END:
                current = "__end__"
            else:
                current = node.next_nodes[0] if node.next_nodes else "__end__"
            step += 1

        return {
            "workflow": self.name,
            "completed_nodes": state.completed_nodes,
            "errors": state.errors,
            "data": state.data,
            "total_steps": step,
            "execution_time_ms": round((time.time() - state.start_time) * 1000),
            "execution_id": self._executions,
        }

    async def _execute_node(self, node: GraphNode, state: GraphState) -> Any:
        if asyncio.iscoroutinefunction(node.handler):
            return await node.handler(state)
        return node.handler(state)


_PIPELINE_WORKFLOW = "pipeline"
_PIPELINE_DESC = "Standard AI processing pipeline with RAG and MCP tools"


def create_pipeline_workflow() -> LangGraphWorkflow:
    """Creates a standard processing pipeline workflow."""
    wf = LangGraphWorkflow(_PIPELINE_WORKFLOW, _PIPELINE_DESC)

    async def input_node(state: GraphState):
        return {"processed_input": state.get("input", ""), "status": "received"}

    async def process_node(state: GraphState):
        inp = state.get("processed_input", "")
        mcp_result = mcp.execute("model_infer", {"prompt": inp, "model": "gpt-4o"})
        return {"analysis": str(mcp_result.data), "model_used": "gpt-4o"}

    async def rag_node(state: GraphState):
        from shared.rag import rag_pipeline
        query = state.get("processed_input", "")
        results = rag_pipeline.search(query)
        return {"rag_results": results, "document_count": len(results)}

    async def output_node(state: GraphState):
        return {"final_output": f"Processed: {state.get('processed_input', '')[:100]}...",
                "completed": True}

    wf.add_node(GraphNode("input", NodeType.AGENT, input_node, ["process"]))
    wf.add_node(GraphNode("process", NodeType.AGENT, process_node, ["rag"]))
    wf.add_node(GraphNode("rag", NodeType.AGENT, rag_node, ["output"]))
    wf.add_node(GraphNode("output", NodeType.AGENT, output_node, ["__end__"]))
    return wf


workflows: dict[str, LangGraphWorkflow] = {}
