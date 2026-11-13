import asyncio
import json
import logging
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Callable, Optional

import aiokafka
from aiokafka import AIOKafkaConsumer, AIOKafkaProducer

from kernel.config import settings

logger = logging.getLogger(__name__)


class Message:
    def __init__(
        self,
        source: str,
        target: str,
        msg_type: str,
        payload: dict,
        trace_id: Optional[str] = None,
        correlation_id: Optional[str] = None,
    ):
        self.id = str(uuid.uuid4())
        self.source = source
        self.target = target
        self.type = msg_type
        self.payload = payload
        self.trace_id = trace_id or str(uuid.uuid4())
        self.correlation_id = correlation_id or self.id
        self.timestamp = datetime.now(timezone.utc).isoformat()
        self.ttl_seconds = 300

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "source": self.source,
            "target": self.target,
            "type": self.type,
            "payload": self.payload,
            "trace_id": self.trace_id,
            "correlation_id": self.correlation_id,
            "timestamp": self.timestamp,
            "ttl_seconds": self.ttl_seconds,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Message":
        msg = cls(
            source=data["source"],
            target=data["target"],
            msg_type=data["type"],
            payload=data["payload"],
            trace_id=data.get("trace_id"),
            correlation_id=data.get("correlation_id"),
        )
        msg.id = data.get("id", msg.id)
        msg.timestamp = data.get("timestamp", msg.timestamp)
        return msg


class MessageBus:
    def __init__(self):
        self.topics: dict[str, list[Callable]] = defaultdict(list)
        self._producer: Optional[AIOKafkaProducer] = None
        self._consumers: list[AIOKafkaConsumer] = []
        self._in_memory_queues: dict[str, asyncio.Queue] = defaultdict(asyncio.Queue)
        self.metrics = {"published": 0, "processed": 0, "failed": 0, "dlq": 0}
        self.dlq: list[Message] = []

    async def start(self):
        self._producer = AIOKafkaProducer(
            bootstrap_servers=settings.kafka_bootstrap_servers,
            value_serializer=lambda v: json.dumps(v).encode(),
            key_serializer=lambda k: str(k).encode(),
        )
        await self._producer.start()
        logger.info("MessageBus: Kafka producer started")

    async def stop(self):
        if self._producer:
            await self._producer.stop()
        for consumer in self._consumers:
            await consumer.stop()
        logger.info("MessageBus: stopped")

    async def publish(self, topic: str, message: Message):
        self.metrics["published"] += 1
        try:
            await self._producer.send_and_wait(
                topic,
                key=message.correlation_id,
                value=message.to_dict(),
            )
            await self._in_memory_queues[topic].put(message)
            logger.debug("Published to %s: %s/%s", topic, message.type, message.id)
        except Exception as e:
            self.metrics["failed"] += 1
            logger.error("Failed to publish to %s: %s", topic, e)
            await self._route_to_dlq(message, str(e))

    async def subscribe(self, topic: str, group_id: str, handler: Callable):
        consumer = AIOKafkaConsumer(
            topic,
            bootstrap_servers=settings.kafka_bootstrap_servers,
            group_id=group_id,
            value_deserializer=lambda v: json.loads(v.decode()),
            key_deserializer=lambda k: k.decode() if k else None,
            enable_auto_commit=True,
            auto_offset_reset="earliest",
        )
        await consumer.start()
        self._consumers.append(consumer)
        asyncio.create_task(self._consume_loop(consumer, handler, topic))
        logger.info("Subscribed to %s (group: %s)", topic, group_id)

    async def _consume_loop(self, consumer: AIOKafkaConsumer, handler: Callable, topic: str):
        try:
            async for msg in consumer:
                message = Message.from_dict(msg.value)
                try:
                    await handler(message)
                    self.metrics["processed"] += 1
                except Exception as e:
                    self.metrics["failed"] += 1
                    logger.error("Handler failed for %s: %s", message.id, e)
                    await self._route_to_dlq(message, str(e))
        except Exception as e:
            logger.error("Consumer loop error on %s: %s", topic, e)

    async def request(self, target: str, msg_type: str, payload: dict, timeout: int = 30) -> Optional[dict]:
        message = Message(source="kernel", target=target, msg_type=msg_type, payload=payload)
        response_queue: asyncio.Queue[Message] = asyncio.Queue()
        reply_topic = f"reply.{message.correlation_id}"

        async def handle_reply(reply: Message):
            await response_queue.put(reply)

        await self.subscribe(reply_topic, f"kernel.{message.correlation_id}", handle_reply)
        await self.publish(f"agent.{target}", message)

        try:
            response = await asyncio.wait_for(response_queue.get(), timeout=timeout)
            return response.payload
        except asyncio.TimeoutError:
            logger.warning("Request to %s timed out after %ss", target, timeout)
            return None

    async def _route_to_dlq(self, message: Message, reason: str):
        self.metrics["dlq"] += 1
        message.payload["_dlq_reason"] = reason
        self.dlq.append(message)
        dlq_topic = "dlq.events"
        try:
            dlq_msg = Message(
                source="kernel",
                target="dlq",
                msg_type="dlq_event",
                payload={"original": message.to_dict(), "reason": reason},
            )
            await self._producer.send(dlq_topic, key=dlq_msg.id.encode(), value=json.dumps(dlq_msg.to_dict()).encode())
            logger.warning("Message %s routed to DLQ: %s", message.id, reason)
        except Exception as e:
            logger.error("Failed to route to DLQ: %s", e)
