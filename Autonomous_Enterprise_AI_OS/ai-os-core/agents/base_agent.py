import asyncio
import json
import logging
import time
import uuid
from abc import ABC, abstractmethod
from typing import Any, Optional

from kernel.config import settings
from kernel.message_bus import Message, MessageBus

logger = logging.getLogger(__name__)


class AgentContext:
    def __init__(self, agent_id: str, task_id: str, trace_id: str):
        self.agent_id = agent_id
        self.task_id = task_id
        self.trace_id = trace_id
        self.memory: dict[str, Any] = {}
        self.tokens_used: int = 0
        self.started_at: float = time.time()


class BaseAgent(ABC):
    def __init__(self, agent_type: str, bus: MessageBus):
        self.agent_type = agent_type
        self.agent_id = f"{agent_type}-{uuid.uuid4().hex[:8]}"
        self.bus = bus
        self._running = False

    @abstractmethod
    async def execute(self, ctx: AgentContext, objective: str, payload: dict) -> dict:
        ...

    async def handle_message(self, message: Message):
        ctx = AgentContext(
            agent_id=self.agent_id,
            task_id=message.correlation_id,
            trace_id=message.trace_id,
        )
        try:
            if message.type == "TASK_ASSIGNED":
                self._running = True
                payload = message.payload
                result = await self.execute(
                    ctx,
                    objective=payload.get("objective", ""),
                    payload=payload.get("payload", {}),
                )
                await self.bus.publish(
                    f"reply.{message.correlation_id}",
                    Message(
                        source=self.agent_id,
                        target="scheduler",
                        msg_type="TASK_COMPLETED",
                        payload={
                            "task_id": message.correlation_id,
                            "result": result,
                            "token_usage": ctx.tokens_used,
                        },
                        trace_id=message.trace_id,
                        correlation_id=message.correlation_id,
                    ),
                )
                self._running = False
            elif message.type == "HEARTBEAT":
                await self.send_heartbeat()
        except Exception as e:
            logger.error("Agent %s error: %s", self.agent_id, e)
            self._running = False
            await self.bus.publish(
                f"reply.{message.correlation_id}",
                Message(
                    source=self.agent_id,
                    target="scheduler",
                    msg_type="TASK_FAILED",
                    payload={"task_id": message.correlation_id, "error": str(e)},
                    trace_id=message.trace_id,
                    correlation_id=message.correlation_id,
                ),
            )

    async def send_heartbeat(self):
        await self.bus.publish(
            "agent.lifecycle",
            Message(self.agent_id, "kernel", "HEARTBEAT", {
                "agent_id": self.agent_id,
                "running": self._running,
            }),
        )
