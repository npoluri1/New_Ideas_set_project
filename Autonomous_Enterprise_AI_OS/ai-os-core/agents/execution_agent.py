import json
import logging
from typing import Any

from agents.base_agent import BaseAgent, AgentContext
from kernel.message_bus import MessageBus

logger = logging.getLogger(__name__)


class ExecutionAgent(BaseAgent):
    def __init__(self, bus: MessageBus):
        super().__init__("execution", bus)

    async def execute(self, ctx: AgentContext, objective: str, payload: dict) -> dict:
        logger.info("Execution agent executing: %s", objective)
        result = await self._execute_task(objective, payload, ctx)
        return result

    async def _execute_task(self, objective: str, context: dict, ctx: AgentContext) -> dict:
        outputs = []
        steps = context.get("steps", ["analyze", "process", "generate"])

        for step in steps:
            step_result = await self._run_step(step, objective, context)
            outputs.append({"step": step, "result": step_result, "status": "completed"})

        return {
            "objective": objective,
            "outputs": outputs,
            "summary": f"Completed {len(outputs)} steps for: {objective}",
            "artifacts": [f"output/{ctx.task_id}/{step}.json" for step in steps],
        }

    async def _run_step(self, step: str, objective: str, context: dict) -> dict:
        return {
            "step": step,
            "data_processed": True,
            "records_affected": 100,
            "duration_ms": 450,
        }

    async def _call_tool(self, tool_name: str, params: dict) -> Any:
        return {"tool": tool_name, "status": "simulated", "result": params}
