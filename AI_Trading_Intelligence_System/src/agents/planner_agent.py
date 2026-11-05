"""Planner Agent — Decomposes complex objectives into structured execution plans."""
# AUTO-DOCUMENTATION: logical comments: src/agents/planner_agent.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
from typing import Any, Dict, Optional

from .base_agent import BaseAgent, AgentRole


# Purpose: Define the class `PlannerAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PlannerAgent(BaseAgent):
    def __init__(self, llm_caller=None, name="planner", **kwargs):
        super().__init__(
            role=AgentRole.PLANNER,
            name=name,
            description="Breaks down complex objectives into structured, actionable plans with dependencies and priorities.",
            llm_caller=llm_caller,
            **kwargs,
        )

    async def think(self, task: str, context: Dict = None) -> str:
        prompt = (
            f"You are a strategic planning agent.\n"
            f"Task: {task}\n"
            f"Context: {json.dumps(context or {}, default=str)[:1500]}\n\n"
            f"Create a structured plan. Respond with JSON:\n"
            f'{{"thought": "analysis of the objective", '
            f'"action": "final_answer", '
            f'"action_input": {{"answer": "structured plan", '
            f'"steps": [{{"step": 1, "description": "...", "dependencies": [], "priority": "high"}}], '
            f'"estimated_rounds": 1, '
            f'"required_roles": ["researcher", "analyst"]}}}}'
        )
        if self.llm_caller:
            try:
                response = await self.llm_caller(prompt)
                content = response.get("content", "") if isinstance(response, dict) else str(response)
                try:
                    parsed = json.loads(content)
                    return json.dumps(parsed)
                except json.JSONDecodeError:
                    return json.dumps({
                        "thought": "Planning based on analysis",
                        "action": "final_answer",
                        "action_input": {
                            "answer": content,
                            "steps": [{"step": 1, "description": content[:200], "dependencies": [], "priority": "high"}],
                            "estimated_rounds": 2,
                            "required_roles": ["researcher", "analyst", "executor"],
                        },
                    })
            except Exception:
                pass
        return json.dumps({
            "thought": "Auto-planning",
            "action": "final_answer",
            "action_input": {"answer": f"Plan for: {task}", "steps": [{"step": 1, "description": task}], "estimated_rounds": 1, "required_roles": ["executor"]},
        })
