import asyncio
import json
import logging
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from aiokafka import AIOKafkaConsumer, AIOKafkaProducer
from kernel.config import settings

logger = logging.getLogger(__name__)


class DomainEvent:
    def __init__(self, event_type: str, aggregate_id: str, data: dict, metadata: Optional[dict] = None):
        self.event_type = event_type
        self.aggregate_id = aggregate_id
        self.data = data
        self.metadata = metadata or {}
        self.timestamp = datetime.now(timezone.utc).isoformat()


class EventStore:
    def __init__(self):
        self._producer: Optional[AIOKafkaProducer] = None
        self._consumers: list[AIOKafkaConsumer] = []
        self.projections: dict[str, Any] = {}
        self.event_handlers: dict[str, list[Callable]] = {}

    async def start(self):
        self._producer = AIOKafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode(),
        )
        await self._producer.start()
        logger.info("EventStore started")

    async def stop(self):
        if self._producer:
            await self._producer.stop()
        for c in self._consumers:
            await c.stop()

    async def append(self, event: DomainEvent):
        key = f"{event.aggregate_id}:{event.event_type}"
        value = {
            "event_type": event.event_type,
            "aggregate_id": event.aggregate_id,
            "data": event.data,
            "metadata": event.metadata,
            "timestamp": event.timestamp,
        }
        await self._producer.send("event.store", key=key.encode(), value=value)
        logger.debug("Event appended: %s for %s", event.event_type, event.aggregate_id)

    def on(self, event_type: str, handler: Callable):
        if event_type not in self.event_handlers:
            self.event_handlers[event_type] = []
        self.event_handlers[event_type].append(handler)

    async def replay(self, aggregate_id: str, from_beginning: bool = False):
        consumer = AIOKafkaConsumer(
            "event.store",
            bootstrap_servers=settings.kafka_bootstrap_servers,
            group_id=f"replay.{aggregate_id}",
            auto_offset_reset="earliest" if from_beginning else "latest",
            value_deserializer=lambda v: json.loads(v.decode()),
        )
        await consumer.start()
        self._consumers.append(consumer)

        async for msg in consumer:
            if msg.value.get("aggregate_id") == aggregate_id:
                event_type = msg.value["event_type"]
                handlers = self.event_handlers.get(event_type, [])
                for handler in handlers:
                    await handler(msg.value)
            # Break after catch-up for replay scenarios
            break

        await consumer.stop()
