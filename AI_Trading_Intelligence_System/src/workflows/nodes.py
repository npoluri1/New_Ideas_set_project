"""
Graph Nodes — Built-in node implementations for LangGraph workflows.
Each node is a callable that takes state and returns updated state.
"""
# AUTO-DOCUMENTATION: logical comments: src/workflows/nodes.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
import logging
from typing import Any, Callable, Dict, List, Optional

log = logging.getLogger("graph_nodes")


# Purpose: Define the class `GraphNodes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphNodes:
    """Collection of reusable graph node implementations."""

    @staticmethod
    async def llm_node(state: Dict, llm_caller: Callable = None, prompt_template: str = "", **kwargs) -> Dict:
        if llm_caller:
            prompt = prompt_template.format(**state) if prompt_template else json.dumps(state, default=str)
            try:
                result = await llm_caller(prompt)
                state["llm_output"] = result.get("content", "") if isinstance(result, dict) else str(result)
            except Exception as e:
                state["llm_output"] = f"LLM error: {e}"
        return state

    @staticmethod
    async def condition_node(state: Dict, condition_key: str = "", true_branch: str = "", false_branch: str = "") -> Dict:
        value = state.get(condition_key, False)
        state["next_node"] = true_branch if value else false_branch
        return state

    @staticmethod
    async def tool_node(state: Dict, tool: Callable = None, tool_name: str = "tool", **kwargs) -> Dict:
        if tool:
            try:
                import inspect
                if inspect.iscoroutinefunction(tool):
                    result = await tool(**state)
                else:
                    result = tool(**state)
                state[f"{tool_name}_result"] = result
            except Exception as e:
                state[f"{tool_name}_error"] = str(e)
        return state

    @staticmethod
    async def merge_node(state: Dict, merge_keys: List[str] = None, **kwargs) -> Dict:
        merged = {}
        for key in (merge_keys or []):
            if key in state:
                merged[key] = state[key]
        state["merged"] = merged
        return state

    @staticmethod
    async def reflect_node(state: Dict, llm_caller: Callable = None, **kwargs) -> Dict:
        reflection_key = state.get("reflection_source", "llm_output")
        content = state.get(reflection_key, "")
        if llm_caller:
            try:
                result = await llm_caller(f"Reflect on and improve this: {str(content)[:1000]}")
                state["reflection"] = result.get("content", "") if isinstance(result, dict) else str(result)
            except Exception:
                state["reflection"] = f"Reflection on: {str(content)[:200]}"
        else:
            state["reflection"] = f"Auto-reflection: {str(content)[:200]}"
        return state

    @staticmethod
    async def loop_node(state: Dict, max_iterations: int = 5, iteration_key: str = "iteration", **kwargs) -> Dict:
        current = state.get(iteration_key, 0) + 1
        state[iteration_key] = current
        state["should_continue"] = current < max_iterations
        return state
