import asyncio
import logging
import time
import uuid
from collections import OrderedDict
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional

from kernel.message_bus import Message, MessageBus
from kernel.config import settings

logger = logging.getLogger(__name__)


class AgentStatus(Enum):
    IDLE = "idle"
    RUNNING = "running"
    BLOCKED = "blocked"
    FAILED = "failed"
    TERMINATED = "terminated"


class TaskStatus(Enum):
    PENDING = "pending"
    ASSIGNED = "assigned"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    RETRYING = "retrying"
    CANCELLED = "cancelled"


class AgentTask:
    def __init__(
        self,
        task_id: str,
        objective: str,
        assigned_agent: str,
        priority: int = 3,
        payload: Optional[dict] = None,
        dependencies: Optional[list[str]] = None,
    ):
        self.id = task_id or str(uuid.uuid4())
        self.objective = objective
        self.assigned_agent = assigned_agent
        self.priority = priority
        self.payload = payload or {}
        self.dependencies = dependencies or []
        self.status = TaskStatus.PENDING
        self.retries = 0
        self.max_retries = settings.max_agent_retries
        self.created_at = datetime.now(timezone.utc).isoformat()
        self.started_at: Optional[str] = None
        self.completed_at: Optional[str] = None
        self.result: Optional[dict] = None
        self.error: Optional[str] = None
        self.trace_id: Optional[str] = None
        self.token_usage: int = 0


class AgentInstance:
    def __init__(self, agent_id: str, agent_type: str):
        self.id = agent_id
        self.type = agent_type
        self.status = AgentStatus.IDLE
        self.current_task: Optional[AgentTask] = None
        self.task_history: list[str] = []
        self.spawned_at = datetime.now(timezone.utc).isoformat()
        self.last_heartbeat = time.time()
        self.total_tasks_completed = 0
        self.total_tokens_used = 0
        self.consecutive_failures = 0


class AgentScheduler:
    def __init__(self, message_bus: MessageBus):
        self.bus = message_bus
        self.active_agents: dict[str, AgentInstance] = {}
        self.task_queue: list[AgentTask] = []
        self.completed_tasks: dict[str, AgentTask] = {}
        self.failed_tasks: dict[str, AgentTask] = {}
        self._heartbeat_task: Optional[asyncio.Task] = None
        self._scheduler_task: Optional[asyncio.Task] = None

    async def start(self):
        self._heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        self._scheduler_task = asyncio.create_task(self._scheduling_loop())
        logger.info("AgentScheduler started")

    async def shutdown_all(self):
        for agent_id in list(self.active_agents.keys()):
            await self.terminate_agent(agent_id)
        if self._heartbeat_task:
            self._heartbeat_task.cancel()
        if self._scheduler_task:
            self._scheduler_task.cancel()
        logger.info("AgentScheduler: all agents terminated")

    async def spawn_agent(self, agent_type: str) -> AgentInstance:
        agent_id = f"{agent_type}-{uuid.uuid4().hex[:8]}"
        instance = AgentInstance(agent_id, agent_type)
        self.active_agents[agent_id] = instance
        await self.bus.publish(
            "agent.lifecycle",
            Message("kernel", agent_id, "AGENT_SPAWNED", {
                "agent_id": agent_id, "agent_type": agent_type
            }),
        )
        logger.info("Spawned agent: %s (%s)", agent_id, agent_type)
        return instance

    async def terminate_agent(self, agent_id: str):
        agent = self.active_agents.get(agent_id)
        if agent:
            agent.status = AgentStatus.TERMINATED
            del self.active_agents[agent_id]
            await self.bus.publish(
                "agent.lifecycle",
                Message("kernel", agent_id, "AGENT_TERMINATED", {"agent_id": agent_id}),
            )
            logger.info("Terminated agent: %s", agent_id)

    async def submit_task(self, task: AgentTask) -> str:
        task.status = TaskStatus.PENDING
        self.task_queue.append(task)
        self.task_queue.sort(key=lambda t: t.priority)
        await self.bus.publish(
            "task.events",
            Message("kernel", "scheduler", "TASK_SUBMITTED", {
                "task_id": task.id, "objective": task.objective,
                "priority": task.priority, "assigned_agent": task.assigned_agent,
            }),
        )
        logger.info("Task submitted: %s (priority: %d)", task.id, task.priority)
        return task.id

    async def _scheduling_loop(self):
        while True:
            try:
                await self._process_queue()
            except Exception as e:
                logger.error("Scheduling loop error: %s", e)
            await asyncio.sleep(2)

    async def _process_queue(self):
        pending = [t for t in self.task_queue if t.status == TaskStatus.PENDING]
        for task in pending:
            if not self._dependencies_met(task):
                continue
            agent = self._select_agent(task.assigned_agent)
            if not agent:
                continue
            await self._assign_task(agent, task)

    def _dependencies_met(self, task: AgentTask) -> bool:
        return all(dep in self.completed_tasks for dep in task.dependencies)

    def _select_agent(self, agent_type: str) -> Optional[AgentInstance]:
        candidates = [
            a for a in self.active_agents.values()
            if a.type == agent_type and a.status == AgentStatus.IDLE
            and len(a.task_history) < settings.max_concurrent_tasks_per_agent
        ]
        if not candidates:
            return None
        candidates.sort(key=lambda a: (a.consecutive_failures, a.total_tasks_completed))
        return candidates[0]

    async def _assign_task(self, agent: AgentInstance, task: AgentTask):
        task.status = TaskStatus.ASSIGNED
        task.started_at = datetime.now(timezone.utc).isoformat()
        agent.status = AgentStatus.RUNNING
        agent.current_task = task
        agent.task_history.append(task.id)

        await self.bus.publish(
            f"agent.{agent.id}",
            Message("scheduler", agent.id, "TASK_ASSIGNED", {
                "task_id": task.id, "objective": task.objective,
                "payload": task.payload, "trace_id": task.trace_id,
            }),
        )

        asyncio.create_task(self._track_execution(agent, task))

    async def _track_execution(self, agent: AgentInstance, task: AgentTask):
        try:
            async def handle_completion(msg: Message):
                if msg.type == "TASK_COMPLETED":
                    task.status = TaskStatus.COMPLETED
                    task.result = msg.payload.get("result")
                    task.token_usage = msg.payload.get("token_usage", 0)
                    task.completed_at = datetime.now(timezone.utc).isoformat()
                    agent.status = AgentStatus.IDLE
                    agent.total_tasks_completed += 1
                    agent.total_tokens_used += task.token_usage
                    agent.consecutive_failures = 0
                    self.completed_tasks[task.id] = task
                    self.task_queue = [t for t in self.task_queue if t.id != task.id]
                    logger.info("Task %s completed by %s", task.id, agent.id)

                elif msg.type == "TASK_FAILED":
                    task.status = TaskStatus.FAILED
                    task.error = msg.payload.get("error")
                    agent.consecutive_failures += 1
                    if task.retries < task.max_retries:
                        task.retries += 1
                        task.status = TaskStatus.PENDING
                        self.task_queue.append(task)
                        logger.warning("Task %s failed, retrying (%d/%d)", task.id, task.retries, task.max_retries)
                    else:
                        agent.status = AgentStatus.IDLE
                        self.failed_tasks[task.id] = task
                        logger.error("Task %s failed after %d retries", task.id, task.max_retries)

            await self.bus.subscribe(f"reply.{task.id}", f"scheduler.{task.id}", handle_completion)
            await asyncio.sleep(settings.task_timeout_seconds)

            if task.status == TaskStatus.ASSIGNED:
                task.status = TaskStatus.FAILED
                task.error = "Timeout"
                self.failed_tasks[task.id] = task
                agent.status = AgentStatus.IDLE
                logger.warning("Task %s timed out", task.id)

        except Exception as e:
            logger.error("Error tracking task %s: %s", task.id, e)

    async def _heartbeat_loop(self):
        while True:
            now = time.time()
            for agent_id, agent in list(self.active_agents.items()):
                if now - agent.last_heartbeat > settings.agent_heartbeat_interval * 3:
                    logger.warning("Agent %s missed heartbeat, terminating", agent_id)
                    await self.terminate_agent(agent_id)
            await asyncio.sleep(settings.agent_heartbeat_interval)

    def queue_size(self) -> int:
        return len(self.task_queue)

    async def heartbeat(self, agent_id: str):
        agent = self.active_agents.get(agent_id)
        if agent:
            agent.last_heartbeat = time.time()
