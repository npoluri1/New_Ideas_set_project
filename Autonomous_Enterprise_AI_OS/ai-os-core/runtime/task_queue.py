import asyncio
import logging
import time
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class QueuePriority(Enum):
    CRITICAL = 0
    HIGH = 1
    MEDIUM = 2
    LOW = 3


class TaskStatus(Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


@dataclass
class QueueTask:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str = ""
    priority: QueuePriority = QueuePriority.MEDIUM
    payload: dict = field(default_factory=dict)
    handler: Optional[Callable] = None
    status: TaskStatus = TaskStatus.QUEUED
    retries: int = 0
    max_retries: int = 3
    created_at: float = field(default_factory=time.time)
    started_at: Optional[float] = None
    completed_at: Optional[float] = None
    result: Any = None
    error: Optional[str] = None


class TaskQueue:
    def __init__(self, max_concurrent: int = 10):
        self.queues: dict[QueuePriority, asyncio.Queue] = {
            p: asyncio.Queue() for p in QueuePriority
        }
        self.active: dict[str, QueueTask] = {}
        self.completed: dict[str, QueueTask] = {}
        self.failed: dict[str, QueueTask] = {}
        self.max_concurrent = max_concurrent
        self._semaphore = asyncio.Semaphore(max_concurrent)
        self._worker_task: Optional[asyncio.Task] = None

    async def start(self):
        self._worker_task = asyncio.create_task(self._worker_loop())
        logger.info("TaskQueue started (max_concurrent=%d)", self.max_concurrent)

    async def stop(self):
        if self._worker_task:
            self._worker_task.cancel()
        logger.info("TaskQueue stopped")

    async def enqueue(self, task: QueueTask):
        await self.queues[task.priority].put(task)
        logger.debug("Enqueued task: %s (priority: %s)", task.name, task.priority.name)

    async def _worker_loop(self):
        while True:
            for priority in [QueuePriority.CRITICAL, QueuePriority.HIGH, QueuePriority.MEDIUM, QueuePriority.LOW]:
                for _ in range(self.max_concurrent):
                    if len(self.active) >= self.max_concurrent:
                        break
                    try:
                        task = self.queues[priority].get_nowait()
                        asyncio.create_task(self._execute(task))
                    except asyncio.QueueEmpty:
                        break
            await asyncio.sleep(0.1)

    async def _execute(self, task: QueueTask):
        async with self._semaphore:
            task.status = TaskStatus.RUNNING
            task.started_at = time.time()
            self.active[task.id] = task

            try:
                if task.handler:
                    result = await task.handler(task.payload)
                else:
                    result = await self._default_handler(task)
                task.result = result
                task.status = TaskStatus.COMPLETED
                task.completed_at = time.time()
                self.completed[task.id] = task
                logger.info("Task completed: %s (%.2fs)", task.name, task.completed_at - task.started_at)
            except Exception as e:
                if task.retries < task.max_retries:
                    task.retries += 1
                    task.status = TaskStatus.QUEUED
                    await self.enqueue(task)
                    logger.warning("Task %s failed, retrying (%d/%d): %s", task.name, task.retries, task.max_retries, e)
                else:
                    task.status = TaskStatus.FAILED
                    task.error = str(e)
                    task.completed_at = time.time()
                    self.failed[task.id] = task
                    logger.error("Task %s failed after %d retries: %s", task.name, task.max_retries, e)
            finally:
                self.active.pop(task.id, None)

    async def _default_handler(self, task: QueueTask) -> dict:
        await asyncio.sleep(0.1)
        return {"task_id": task.id, "status": "executed", "payload": task.payload}

    def status(self) -> dict:
        return {
            "active": len(self.active),
            "queued": sum(q.qsize() for q in self.queues.values()),
            "completed": len(self.completed),
            "failed": len(self.failed),
            "max_concurrent": self.max_concurrent,
        }
