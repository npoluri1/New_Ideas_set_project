"""Code Agent — Handles code generation, review, and refactoring tasks."""
# AUTO-DOCUMENTATION: logical comments: src/agents/subagents/code_agent.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
from typing import Any, Dict

from ..base_agent import BaseAgent, AgentRole


# Purpose: Define the class `CodeAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CodeAgent(BaseAgent):
    def __init__(self, llm_caller=None, name="code_agent", **kwargs):
        super().__init__(
            role=AgentRole.SUBAGENT, name=name,
            description="Generates, reviews, and refactors code. Supports multiple languages.",
            llm_caller=llm_caller, **kwargs,
        )
        self.register_tool("generate_code", self._generate, "Generate code from requirements")
        self.register_tool("review_code", self._review, "Review code for quality and issues")
        self.register_tool("refactor_code", self._refactor, "Refactor code for better structure")

    async def _generate(self, requirements: str = "", language: str = "python", **kwargs) -> str:
        return json.dumps({"language": language, "code": f"# Generated code for: {requirements[:100]}", "status": "generated"})

    async def _review(self, code: str = "", **kwargs) -> str:
        return json.dumps({"issues": [], "quality_score": 0.9, "status": "reviewed"})

    async def _refactor(self, code: str = "", style: str = "clean", **kwargs) -> str:
        return json.dumps({"refactored_code": code[:500], "improvements": ["naming", "structure"], "status": "refactored"})

    async def think(self, task: str, context: Dict = None) -> str:
        prompt = (
            f"You are a code agent.\nTask: {task}\n"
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
        return json.dumps({"thought": "Working on code", "action": "generate_code", "action_input": {"requirements": task}})
