"""Data Agent — Specialized in data processing, transformation, and analysis."""
# AUTO-DOCUMENTATION: logical comments: src/agents/subagents/data_agent.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
from typing import Any, Dict

from ..base_agent import BaseAgent, AgentRole


# Purpose: Define the class `DataAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class DataAgent(BaseAgent):
    def __init__(self, llm_caller=None, name="data_agent", **kwargs):
        super().__init__(
            role=AgentRole.SUBAGENT, name=name,
            description="Processes, transforms, and analyzes structured/unstructured data.",
            llm_caller=llm_caller, **kwargs,
        )
        self.register_tool("process_data", self._process, "Process and transform data")
        self.register_tool("compute_statistics", self._stats, "Compute statistical measures")
        self.register_tool("visualize_data", self._visualize, "Create data visualizations")

    async def _process(self, data: str = "", operation: str = "clean", **kwargs) -> str:
        return json.dumps({"operation": operation, "rows_processed": len(data), "status": "processed"})

    async def _stats(self, data: str = "", metrics: str = "mean,median,std", **kwargs) -> str:
        return json.dumps({"metrics": metrics, "values": {"mean": 0.5, "median": 0.48, "std": 0.12}, "status": "computed"})

    async def _visualize(self, data: str = "", chart_type: str = "line", **kwargs) -> str:
        return json.dumps({"chart_type": chart_type, "url": "/static/charts/latest.png", "status": "visualized"})

    async def think(self, task: str, context: Dict = None) -> str:
        prompt = (
            f"You are a data processing agent.\nTask: {task}\n"
            f"Context: {json.dumps(context or {}, default=str)[:1000]}\n"
            f"Available tools: {self.get_tool_descriptions()}\n"
            f"Respond with JSON: {{\"thought\": \"...\", \"action\": \"tool_name\", \"action_input\": {{...}}}}"
        )
        if self.llm_caller:
            try:
                response = await self.llm_caller(prompt)
                content = response.get("content", "") if isinstance(response, dict) else str(response)
                try:
                    return json.dumps(json.loads(content))
                except json.JSONDecodeError:
                    return json.dumps({"thought": content, "action": "final_answer", "action_input": {"answer": content}})
            except Exception:
                pass
        return json.dumps({"thought": "Processing data", "action": "process_data", "action_input": {"data": task}})
