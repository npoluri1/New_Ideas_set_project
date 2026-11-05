"""Research Graph — Workflow for research tasks with search, analyze, synthesize."""
# AUTO-DOCUMENTATION: logical comments: src/workflows/graphs/research_graph.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import logging
from typing import Any, Callable, Dict

from ..state import WorkflowState
from ..nodes import GraphNodes

log = logging.getLogger("research_graph")


# Purpose: Define the class `ResearchGraph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ResearchGraph:
    def __init__(self, llm_caller: Callable = None):
        self.llm_caller = llm_caller

    def build(self, objective: str) -> WorkflowState:
        state = WorkflowState("research_workflow")
        state.add_node("plan", "llm")
        state.add_node("search", "tool")
        state.add_node("analyze", "llm")
        state.add_node("synthesize", "llm")
        state.add_node("review", "llm")

        state.add_edge("plan", "search")
        state.add_edge("search", "analyze")
        state.add_edge("analyze", "synthesize")
        state.add_edge("synthesize", "review")

        state.update_state("objective", objective)
        state.update_state("plan", "")
        state.update_state("search_results", [])
        state.update_state("analysis", "")
        state.update_state("synthesis", "")
        state.update_state("review", "")
        return state

    async def execute(self, objective: str) -> Dict:
        state = self.build(objective)

        plan_state = await GraphNodes.llm_node(
            {"objective": objective, **state.state},
            self.llm_caller,
            f"Create a research plan for: {objective}",
        )
        state.update_state("plan", plan_state.get("llm_output", ""))

        search_state = await GraphNodes.tool_node(
            {"query": objective, **state.state},
        )
        state.update_state("search_results", search_state.get("tool_result", []))

        analyze_state = await GraphNodes.llm_node(
            {"data": state.state.get("search_results"), "objective": objective, **state.state},
            self.llm_caller,
            f"Analyze the search results for: {objective}",
        )
        state.update_state("analysis", analyze_state.get("llm_output", ""))

        synth_state = await GraphNodes.llm_node(
            {"analysis": state.state.get("analysis"), "plan": state.state.get("plan"), **state.state},
            self.llm_caller,
            "Synthesize findings into a comprehensive answer.",
        )
        state.update_state("synthesis", synth_state.get("llm_output", ""))

        review_state = await GraphNodes.reflect_node(
            {**state.state, "reflection_source": "synthesis"},
            self.llm_caller,
        )
        state.update_state("review", review_state.get("reflection", ""))

        state.status = "completed"
        return state.to_dict()
