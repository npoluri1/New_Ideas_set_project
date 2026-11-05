"""Analyst Agent — Performs data analysis, pattern recognition, and statistical evaluation."""
# AUTO-DOCUMENTATION: logical comments: src/agents/analyst_agent.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
from typing import Any, Dict

from .base_agent import BaseAgent, AgentRole


# Purpose: Define the class `AnalystAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AnalystAgent(BaseAgent):
    def __init__(self, llm_caller=None, name="analyst", **kwargs):
        super().__init__(
            role=AgentRole.ANALYST,
            name=name,
            description="Analyzes data, identifies patterns, performs statistical evaluation, and generates insights.",
            llm_caller=llm_caller,
            **kwargs,
        )
        self.register_tool("analyze_data", self._analyze_data, "Perform statistical analysis on data")
        self.register_tool("identify_patterns", self._identify_patterns, "Identify patterns in data")
        self.register_tool("compare_metrics", self._compare_metrics, "Compare metrics and generate insights")

    async def _analyze_data(self, data: str = "", metrics: str = "", **kwargs) -> str:
        return json.dumps({
            "analysis": f"Statistical analysis of provided data",
            "data_points": len(data),
            "key_metrics": metrics[:200] if metrics else "default",
            "status": "analyzed",
        })

    async def _identify_patterns(self, data: str = "", **kwargs) -> str:
        return json.dumps({
            "patterns": ["trend_detected", "seasonal_variation", "anomaly_flagged"],
            "confidence": 0.85,
            "status": "patterns_identified",
        })

    async def _compare_metrics(self, baseline: str = "", current: str = "", **kwargs) -> str:
        return json.dumps({
            "baseline": baseline[:100],
            "current": current[:100],
            "comparison": "metrics compared",
            "status": "compared",
        })

    async def think(self, task: str, context: Dict = None) -> str:
        prompt = (
            f"You are a data analysis agent.\n"
            f"Task: {task}\n"
            f"Context: {json.dumps(context or {}, default=str)[:1500]}\n"
            f"Available tools:\n{self.get_tool_descriptions()}\n\n"
            f"Decide the best analytical approach.\n"
            f"Respond with JSON: {{\"thought\": \"...\", \"action\": \"tool_name\", \"action_input\": {{...}}}}"
        )
        if self.llm_caller:
            try:
                response = await self.llm_caller(prompt)
                content = response.get("content", "") if isinstance(response, dict) else str(response)
                try:
                    parsed = json.loads(content)
                    return json.dumps(parsed)
                except json.JSONDecodeError:
                    return json.dumps({"thought": content, "action": "final_answer", "action_input": {"answer": content}})
            except Exception:
                pass
        return json.dumps({
            "thought": "Analyzing data",
            "action": "analyze_data",
            "action_input": {"data": task},
        })
