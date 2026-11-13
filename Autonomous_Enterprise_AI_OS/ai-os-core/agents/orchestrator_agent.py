import json
import logging
from typing import Any

from agents.base_agent import BaseAgent, AgentContext
from kernel.message_bus import MessageBus

logger = logging.getLogger(__name__)


class OrchestratorAgent(BaseAgent):
    def __init__(self, bus: MessageBus):
        super().__init__("orchestrator", bus)

    async def execute(self, ctx: AgentContext, objective: str, payload: dict) -> dict:
        logger.info("Orchestrator decomposing objective: %s", objective)
        plan = await self._decompose_objective(objective, payload)
        return plan

    async def _decompose_objective(self, objective: str, payload: dict) -> dict:
        tasks = []
        task_id_base = ctx.task_id[:8]

        task_definitions = [
            ("planning", "Create strategic execution plan", 1),
            ("execution", "Execute planned tasks", 3),
            ("monitoring", "Monitor execution progress", 4),
            ("governance", "Validate compliance and audit", 5),
        ]

        for i, (agent_type, description, priority) in enumerate(task_definitions):
            task = {
                "task_id": f"{task_id_base}-{i}",
                "agent_type": agent_type,
                "description": description,
                "priority": priority,
                "dependencies": [f"{task_id_base}-{j}" for j in range(i)] if i > 0 else [],
                "payload": {
                    "objective": objective,
                    "context": payload,
                    "sub_objective": description,
                },
            }
            tasks.append(task)

        return {
            "objective": objective,
            "workflow_id": ctx.task_id,
            "tasks": tasks,
            "total_tasks": len(tasks),
            "parallel_groups": self._compute_parallel_groups(tasks),
            "estimated_completion": "schedule",
        }

    def _compute_parallel_groups(self, tasks: list[dict]) -> list[list[str]]:
        groups = []
        remaining = list(tasks)
        while remaining:
            group = []
            for t in remaining[:]:
                deps = t.get("dependencies", [])
                if not any(dep in [x["task_id"] for x in remaining] for dep in deps):
                    group.append(t["task_id"])
            for g in group:
                remaining = [r for r in remaining if r["task_id"] != g]
            groups.append(group)
        return groups
