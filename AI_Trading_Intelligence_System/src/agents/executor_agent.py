"""Executor Agent — Carries out actions, makes API calls, manages task execution."""
# AUTO-DOCUMENTATION: logical comments: src/agents/executor_agent.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
from typing import Any, Dict

from .base_agent import BaseAgent, AgentRole


# Purpose: Define the class `ExecutorAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ExecutorAgent(BaseAgent):
    def __init__(self, llm_caller=None, name="executor", **kwargs):
        super().__init__(
            role=AgentRole.EXECUTOR,
            name=name,
            description="Executes actions, calls APIs, manages task completion, and produces final outputs.",
            llm_caller=llm_caller,
            **kwargs,
        )
        self.register_tool("execute_task", self._execute_task, "Execute a specific task with given parameters")
        self.register_tool("call_api", self._call_api, "Make an API call to an external service")
        self.register_tool("write_output", self._write_output, "Write/format the final output")

    async def _execute_task(self, task: str = "", parameters: str = "{}", **kwargs) -> str:
        return json.dumps({"task": task[:200], "parameters": parameters[:200], "status": "executed", "result": "Task completed successfully"})

    async def _call_api(self, endpoint: str = "", method: str = "GET", body: str = "{}", **kwargs) -> str:
        return json.dumps({"endpoint": endpoint, "method": method, "status": "called", "response": "API response simulated"})

    async def _write_output(self, content: str = "", format: str = "json", **kwargs) -> str:
        return json.dumps({"content": content[:500], "format": format, "status": "written"})

    async def think(self, task: str, context: Dict = None) -> str:
        prompt = (
            f"You are an execution agent.\nTask: {task}\n"
            f"Context: {json.dumps(context or {}, default=str)[:1500]}\n"
            f"Available tools: {self.get_tool_descriptions()}\n"
            f"Decide how to execute this task.\n"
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
        return json.dumps({"thought": "Executing task", "action": "execute_task", "action_input": {"task": task}})
