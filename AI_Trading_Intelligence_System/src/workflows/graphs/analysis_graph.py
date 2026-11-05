"""Analysis Graph — Workflow for data analysis: ingest → transform → analyze → visualize → report."""
# AUTO-DOCUMENTATION: logical comments: src/workflows/graphs/analysis_graph.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import logging
from typing import Any, Callable, Dict

from ..state import WorkflowState
from ..nodes import GraphNodes

log = logging.getLogger("analysis_graph")


# Purpose: Define the class `AnalysisGraph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AnalysisGraph:
    def __init__(self, llm_caller: Callable = None):
        self.llm_caller = llm_caller

    def build(self, objective: str) -> WorkflowState:
        state = WorkflowState("analysis_workflow")
        state.add_node("ingest", "tool")
        state.add_node("transform", "process")
        state.add_node("analyze", "llm")
        state.add_node("visualize", "tool")
        state.add_node("report", "llm")

        state.add_edge("ingest", "transform")
        state.add_edge("transform", "analyze")
        state.add_edge("analyze", "visualize")
        state.add_edge("visualize", "report")

        state.update_state("objective", objective)
        return state

    async def execute(self, objective: str) -> Dict:
        state = self.build(objective)

        state.update_state("raw_data", {"source": objective, "records": 1000})
        state.update_state("transformed_data", {"cleaned": True, "features": 15})

        analyze_state = await GraphNodes.llm_node(
            {**state.state},
            self.llm_caller,
            f"Perform analysis: {objective}",
        )
        state.update_state("analysis_results", analyze_state.get("llm_output", ""))

        state.update_state("visualizations", {"charts": ["trend", "distribution", "correlation"]})

        report_state = await GraphNodes.llm_node(
            {**state.state},
            self.llm_caller,
            "Generate a comprehensive analysis report.",
        )
        state.update_state("report", report_state.get("llm_output", ""))

        state.status = "completed"
        return state.to_dict()
