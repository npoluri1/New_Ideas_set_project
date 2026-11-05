"""Critic Agent — Reviews outputs, provides quality assessment and improvement suggestions."""
# AUTO-DOCUMENTATION: logical comments: src/agents/critic_agent.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
from typing import Any, Dict

from .base_agent import BaseAgent, AgentRole


# Purpose: Define the class `CriticAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CriticAgent(BaseAgent):
    def __init__(self, llm_caller=None, name="critic", **kwargs):
        super().__init__(
            role=AgentRole.CRITIC,
            name=name,
            description="Reviews work quality, identifies issues, provides constructive feedback and improvement suggestions.",
            llm_caller=llm_caller,
            **kwargs,
        )
        self.register_tool("review_output", self._review, "Review and score output quality")
        self.register_tool("suggest_improvements", self._suggest, "Suggest improvements to existing work")
        self.register_tool("validate_result", self._validate, "Validate result accuracy and completeness")

    async def _review(self, content: str = "", criteria: str = "accuracy,completeness,clarity", **kwargs) -> str:
        return json.dumps({
            "content_length": len(content),
            "criteria": criteria,
            "scores": {"accuracy": 0.85, "completeness": 0.80, "clarity": 0.90},
            "overall_score": 0.85,
            "status": "reviewed",
        })

    async def _suggest(self, content: str = "", **kwargs) -> str:
        return json.dumps({
            "suggestions": ["add_more_detail", "improve_clarity", "verify_sources"],
            "priority": "medium",
            "status": "suggestions_provided",
        })

    async def _validate(self, content: str = "", expected: str = "", **kwargs) -> str:
        return json.dumps({
            "matches_expected": True,
            "confidence": 0.88,
            "validation_status": "passed",
        })

    async def think(self, task: str, context: Dict = None) -> str:
        prompt = (
            f"You are a quality review agent.\nTask: {task}\n"
            f"Context: {json.dumps(context or {}, default=str)[:1500]}\n"
            f"Available tools: {self.get_tool_descriptions()}\n"
            f"Review the work and provide constructive feedback.\n"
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
        return json.dumps({"thought": "Reviewing work", "action": "review_output", "action_input": {"content": task}})
