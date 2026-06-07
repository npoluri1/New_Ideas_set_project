import json
import logging
import asyncio
from typing import Any, Callable, Dict, List, Optional, Set, Union
from dataclasses import dataclass
from enum import Enum
from functools import wraps
from uuid import uuid4
from datetime import datetime
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    from aiokafka import AIOKafkaProducer, AIOKafkaConsumer
    from aiokafka.errors import KafkaError, KafkaTimeoutError
    _async_kafka_available = True
except ImportError:
    _async_kafka_available = False
    AIOKafkaProducer = None
    AIOKafkaConsumer = None

try:
    from kafka import KafkaProducer, KafkaConsumer, KafkaAdminClient
    from kafka.admin import NewTopic, ConfigResource, ConfigResourceType
    from kafka.errors import KafkaError as SyncKafkaError
    _kafka_available = True
except ImportError:
    _kafka_available = False
    KafkaProducer = None
    KafkaConsumer = None
    KafkaAdminClient = None
    NewTopic = None

try:
    from confluent_kafka.avro import AvroProducer, AvroConsumer
    from confluent_kafka.avro.cached_schema_registry_client import CachedSchemaRegistryClient
    from confluent_kafka import SerializingProducer, DeserializingConsumer
    from confluent_kafka.schema_registry import SchemaRegistryClient
    from confluent_kafka.schema_registry.avro import AvroSerializer, AvroDeserializer
    from confluent_kafka.schema_registry.json_schema import JSONSerializer, JSONDeserializer
    _confluent_available = True
except ImportError:
    _confluent_available = False


class SerializationFormat(str, Enum):
    JSON = "json"
    AVRO = "avro"
    PROTOBUF = "protobuf"
    RAW = "raw"


class ConsumerOffsetReset(str, Enum):
    EARLIEST = "earliest"
    LATEST = "latest"
    NONE = "none"


@dataclass
class KafkaConfig:
    bootstrap_servers: str = "localhost:9092"
    client_id: str = "ai-stack"
    schema_registry_url: Optional[str] = None
    group_id: str = "ai-stack-group"
    enable_auto_commit: bool = True
    auto_commit_interval_ms: int = 5000
    max_poll_records: int = 500
    session_timeout_ms: int = 30000
    heartbeat_interval_ms: int = 3000
    max_request_size: int = 1048576
    compression_type: str = "gzip"
    acks: str = "all"
    retries: int = 3
    security_protocol: str = "PLAINTEXT"
    sasl_mechanism: Optional[str] = None
    sasl_plain_username: Optional[str] = None
    sasl_plain_password: Optional[str] = None


class DLQHandler:
    def __init__(self, producer: "KafkaStream", dlq_topic: str = "dlq"):
        self.producer = producer
        self.dlq_topic = dlq_topic

    async def send_to_dlq(self, topic: str, key: Optional[str], value: Any, error: Exception, headers: Optional[Dict[str, str]] = None):
        dlq_message = {
            "original_topic": topic,
            "original_key": key,
            "original_value": value if isinstance(value, (str, bytes)) else json.dumps(value, default=str),
            "error": str(error),
            "error_type": type(error).__name__,
            "timestamp": datetime.utcnow().isoformat(),
        }
        dlq_headers = {
            "dlq-origin-topic": topic,
            "dlq-error-type": type(error).__name__,
            "dlq-timestamp": dlq_message["timestamp"],
            **(headers or {}),
        }
        await self.producer.send_async(self.dlq_topic, key=key, value=dlq_message, headers=dlq_headers)
        logger.warning(f"Message sent to DLQ [{self.dlq_topic}]: topic={topic} error={error}")


class KafkaStream:
    def __init__(self, config: Optional[KafkaConfig] = None):
        self.config = config or KafkaConfig()
        self._producer: Any = None
        self._async_producer: Any = None
        self._admin_client: Any = None
        self._consumers: Dict[str, Any] = {}
        self._schema_registry_client: Any = None
        self._dlq: Optional[DLQHandler] = None
        self._running = False

    @property
    def dlq(self) -> DLQHandler:
        if self._dlq is None:
            self._dlq = DLQHandler(self)
        return self._dlq

    def _sync_producer_config(self) -> Dict[str, Any]:
        cfg = {
            "bootstrap_servers": self.config.bootstrap_servers,
            "client_id": self.config.client_id,
            "acks": self.config.acks,
            "retries": self.config.retries,
            "max_request_size": self.config.max_request_size,
            "compression_type": self.config.compression_type,
        }
        if self.config.security_protocol != "PLAINTEXT":
            cfg["security_protocol"] = self.config.security_protocol
            if self.config.sasl_mechanism:
                cfg["sasl_mechanism"] = self.config.sasl_mechanism
                cfg["sasl_plain_username"] = self.config.sasl_plain_username
                cfg["sasl_plain_password"] = self.config.sasl_plain_password
        return cfg

    def _async_producer_config(self) -> Dict[str, Any]:
        cfg = {
            "bootstrap_servers": self.config.bootstrap_servers,
            "client_id": self.config.client_id,
            "acks": self.config.acks,
            "compression_type": self.config.compression_type,
            "max_request_size": self.config.max_request_size,
        }
        return cfg

    @property
    def producer(self):
        if self._producer is None:
            if not _kafka_available:
                raise RuntimeError("kafka-python not installed. Run: pip install kafka-python")
            self._producer = KafkaProducer(**self._sync_producer_config(), value_serializer=lambda v: json.dumps(v).encode("utf-8"))
        return self._producer

    @property
    def async_producer(self):
        if self._async_producer is None:
            if not _async_kafka_available:
                raise RuntimeError("aiokafka not installed. Run: pip install aiokafka")
            self._async_producer = AIOKafkaProducer(**self._async_producer_config())
        return self._async_producer

    @property
    def admin_client(self):
        if self._admin_client is None:
            if not _kafka_available:
                raise RuntimeError("kafka-python not installed")
            self._admin_client = KafkaAdminClient(**self._sync_producer_config())
        return self._admin_client

    @property
    def schema_registry(self):
        if self._schema_registry_client is None and self.config.schema_registry_url:
            if _confluent_available:
                self._schema_registry_client = SchemaRegistryClient({"url": self.config.schema_registry_url})
            else:
                raise RuntimeError("confluent-kafka not installed for schema registry")
        return self._schema_registry_client

    def send(self, topic: str, value: Any, key: Optional[Any] = None, partition: Optional[int] = None, headers: Optional[Dict[str, str]] = None) -> Any:
        future = self.producer.send(topic, value=value, key=key, partition=partition, headers=[(k, v.encode()) for k, v in (headers or {}).items()])
        result = future.get(timeout=10)
        logger.debug(f"Sent to {topic}: offset={result.offset}")
        return result

    async def send_async(self, topic: str, value: Any, key: Optional[Any] = None, partition: Optional[int] = None, headers: Optional[Dict[str, str]] = None):
        await self.async_producer.start()
        try:
            record = await self.async_producer.send(
                topic=topic, value=value, key=key, partition=partition,
                headers=[(k, v.encode()) for k, v in (headers or {}).items()],
            )
            result = await record
            logger.debug(f"Async sent to {topic}: offset={result.offset}")
            return result
        finally:
            await self.async_producer.stop()

    def send_batch(self, topic: str, messages: List[Dict[str, Any]]) -> List[Any]:
        results = []
        for msg in messages:
            result = self.send(topic, value=msg.get("value"), key=msg.get("key"))
            results.append(result)
        return results

    async def send_batch_async(self, topic: str, messages: List[Dict[str, Any]]):
        await self.async_producer.start()
        try:
            tasks = []
            for msg in messages:
                task = self.async_producer.send(topic, value=msg.get("value"), key=msg.get("key"))
                tasks.append(task)
            return await asyncio.gather(*tasks)
        finally:
            await self.async_producer.stop()

    def create_consumer(self, group_id: Optional[str] = None, auto_commit: Optional[bool] = None, offset_reset: ConsumerOffsetReset = ConsumerOffsetReset.LATEST, value_deserializer: Optional[Callable] = None) -> KafkaConsumer:
        if not _kafka_available:
            raise RuntimeError("kafka-python not installed")
        cfg = self._sync_producer_config()
        cfg["group_id"] = group_id or self.config.group_id
        cfg["enable_auto_commit"] = auto_commit if auto_commit is not None else self.config.enable_auto_commit
        cfg["auto_commit_interval_ms"] = self.config.auto_commit_interval_ms
        cfg["max_poll_records"] = self.config.max_poll_records
        cfg["session_timeout_ms"] = self.config.session_timeout_ms
        cfg["heartbeat_interval_ms"] = self.config.heartbeat_interval_ms
        cfg["auto_offset_reset"] = offset_reset.value
        cfg["value_deserializer"] = value_deserializer or (lambda v: json.loads(v.decode("utf-8")) if v else None)
        cfg.pop("acks", None)
        cfg.pop("retries", None)
        return KafkaConsumer(**cfg)

    def consume(self, topic: str, group_id: Optional[str] = None, timeout_ms: int = 1000, max_records: Optional[int] = None, auto_commit: bool = True) -> List[Any]:
        consumer = self.create_consumer(group_id=group_id, auto_commit=auto_commit)
        consumer.subscribe([topic])
        records = consumer.poll(timeout_ms=timeout_ms, max_records=max_records)
        messages = []
        for tp, batch in records.items():
            for msg in batch:
                messages.append({
                    "topic": msg.topic,
                    "partition": msg.partition,
                    "offset": msg.offset,
                    "key": msg.key,
                    "value": msg.value,
                    "timestamp": msg.timestamp,
                    "headers": {k: v.decode() if v else None for k, v in (msg.headers or [])},
                })
        if not auto_commit:
            consumer.commit()
        consumer.close()
        return messages

    def consume_continuous(self, topic: str, group_id: Optional[str] = None, auto_commit: bool = True, batch_handler: Optional[Callable] = None):
        consumer = self.create_consumer(group_id=group_id, auto_commit=auto_commit)
        consumer.subscribe([topic])
        try:
            for msg in consumer:
                record = {
                    "topic": msg.topic,
                    "partition": msg.partition,
                    "offset": msg.offset,
                    "key": msg.key,
                    "value": msg.value,
                    "timestamp": msg.timestamp,
                }
                try:
                    if batch_handler:
                        batch_handler([record])
                    else:
                        logger.info(f"Consumed: {record}")
                    if not auto_commit:
                        consumer.commit()
                except Exception as e:
                    logger.error(f"Error processing record: {e}")
                    self.dlq.send(topic, key=msg.key, value=msg.value, error=e)
        except KeyboardInterrupt:
            pass
        finally:
            consumer.close()

    async def consume_async(self, topic: str, group_id: Optional[str] = None, auto_commit: bool = True, offset_reset: ConsumerOffsetReset = ConsumerOffsetReset.LATEST, handler: Optional[Callable] = None):
        if not _async_kafka_available:
            raise RuntimeError("aiokafka not installed")
        consumer = AIOKafkaConsumer(
            topic,
            bootstrap_servers=self.config.bootstrap_servers,
            group_id=group_id or self.config.group_id,
            enable_auto_commit=auto_commit,
            auto_offset_reset=offset_reset.value,
            session_timeout_ms=self.config.session_timeout_ms,
            heartbeat_interval_ms=self.config.heartbeat_interval_ms,
            max_poll_records=self.config.max_poll_records,
            value_deserializer=lambda v: json.loads(v.decode("utf-8")) if v else None,
        )
        await consumer.start()
        self._running = True
        try:
            async for msg in consumer:
                record = {
                    "topic": msg.topic,
                    "partition": msg.partition,
                    "offset": msg.offset,
                    "key": msg.key,
                    "value": msg.value,
                    "timestamp": msg.timestamp,
                }
                try:
                    if handler:
                        await handler(record) if asyncio.iscoroutinefunction(handler) else handler(record)
                except Exception as e:
                    logger.error(f"Async consumer error: {e}")
                    await self.dlq.send_to_dlq(topic, key=msg.key, value=msg.value, error=e)
        finally:
            await consumer.stop()

    def commit(self, consumer: KafkaConsumer, offsets: Optional[Dict[Any, Any]] = None):
        if offsets:
            consumer.commit(offsets=offsets)
        else:
            consumer.commit()

    def commit_async_method(self, consumer: KafkaConsumer):
        consumer.commit_async()

    def seek(self, consumer: KafkaConsumer, partition: Any, offset: int):
        consumer.seek(partition, offset)

    def seek_to_beginning(self, consumer: KafkaConsumer, *partitions):
        consumer.seek_to_beginning(*partitions)

    def seek_to_end(self, consumer: KafkaConsumer, *partitions):
        consumer.seek_to_end(*partitions)

    def position(self, consumer: KafkaConsumer, partition: Any) -> int:
        return consumer.position(partition)

    def topics(self) -> Set[str]:
        return self.producer.list_topics()

    def create_topic(self, name: str, num_partitions: int = 3, replication_factor: int = 1, configs: Optional[Dict[str, str]] = None):
        topic = NewTopic(name=name, num_partitions=num_partitions, replication_factor=replication_factor, topic_configs=configs or {})
        self.admin_client.create_topics([topic])
        logger.info(f"Topic created: {name} ({num_partitions} partitions)")

    def delete_topic(self, name: str):
        self.admin_client.delete_topics([name])
        logger.info(f"Topic deleted: {name}")

    def describe_topic(self, name: str) -> Dict[str, Any]:
        from kafka.admin import ConfigResource, ConfigResourceType
        configs = self.admin_client.describe_configs([ConfigResource(ConfigResourceType.TOPIC, name)])
        metadata = self.admin_client.describe_topics([name])
        return {"configs": str(configs), "metadata": str(metadata)}

    def list_consumer_groups(self) -> List[Any]:
        return self.admin_client.list_consumer_groups()

    def describe_consumer_group(self, group_id: str) -> Any:
        return self.admin_client.describe_consumer_groups([group_id])

    def register_schema(self, subject: str, schema: Dict[str, Any], schema_type: str = "AVRO"):
        if not _confluent_available:
            raise RuntimeError("confluent-kafka not installed")
        client = self.schema_registry
        if schema_type.upper() == "AVRO":
            from confluent_kafka.schema_registry.avro import AvroSerializer
            return client.register_schema(subject, schema)
        elif schema_type.upper() == "JSON":
            return client.register_schema(subject, schema, schema_type="JSON")
        else:
            return client.register_schema(subject, schema)

    def avro_serializer(self, schema_str: str) -> Optional[AvroSerializer]:
        if not _confluent_available:
            return None
        return AvroSerializer(self.schema_registry, schema_str)

    def avro_deserializer(self, schema_str: str) -> Optional[AvroDeserializer]:
        if not _confluent_available:
            return None
        return AvroDeserializer(self.schema_registry, schema_str)

    def json_serializer(self, schema_str: str) -> Optional[JSONSerializer]:
        if not _confluent_available:
            return None
        return JSONSerializer(self.schema_registry, schema_str)

    def json_deserializer(self, schema_str: str) -> Optional[JSONDeserializer]:
        if not _confluent_available:
            return None
        return JSONDeserializer(schema_str, self.schema_registry)

    def send_avro(self, topic: str, value: Dict[str, Any], schema_str: str, key: Optional[Any] = None):
        if not _confluent_available:
            raise RuntimeError("confluent-kafka not installed")
        serializer = self.avro_serializer(schema_str)
        producer = SerializingProducer({
            "bootstrap.servers": self.config.bootstrap_servers,
            "acks": self.config.acks,
            "value.serializer": serializer,
        })
        producer.produce(topic=topic, value=value, key=key)
        producer.flush()

    def send_json_schema(self, topic: str, value: Dict[str, Any], schema_str: str, key: Optional[Any] = None):
        if not _confluent_available:
            raise RuntimeError("confluent-kafka not installed")
        serializer = self.json_serializer(schema_str)
        producer = SerializingProducer({
            "bootstrap.servers": self.config.bootstrap_servers,
            "acks": self.config.acks,
            "value.serializer": serializer,
        })
        producer.produce(topic=topic, value=value, key=key)
        producer.flush()

    def exactly_once_producer(self, topic: str, value: Any, key: Optional[Any] = None, transactional_id: Optional[str] = None):
        if not _kafka_available:
            raise RuntimeError("kafka-python not installed")
        tid = transactional_id or f"{self.config.client_id}-{uuid4().hex}"
        producer = KafkaProducer(
            **self._sync_producer_config(),
            transactional_id=tid,
            value_serializer=lambda v: json.dumps(v).encode("utf-8"),
        )
        producer.init_transactions()
        producer.begin_transaction()
        try:
            future = producer.send(topic, value=value, key=key)
            future.get(timeout=10)
            producer.commit_transaction()
            logger.debug(f"Exactly-once send to {topic}: tx={tid}")
        except Exception:
            producer.abort_transaction()
            raise
        finally:
            producer.close()

    @staticmethod
    def stream_topology_builder() -> "StreamTopology":
        return StreamTopology()


class StreamNode:
    def __init__(self, name: str, processor: Callable):
        self.name = name
        self.processor = processor
        self._branches: List["StreamNode"] = []

    def branch(self, name: str, processor: Callable) -> "StreamNode":
        node = StreamNode(name, processor)
        self._branches.append(node)
        return node

    def process(self, record: Dict[str, Any]) -> List[Dict[str, Any]]:
        results = []
        try:
            output = self.processor(record)
            if output is not None:
                if isinstance(output, list):
                    results.extend(output)
                else:
                    results.append(output)
        except Exception as e:
            logger.error(f"StreamNode [{self.name}] error: {e}")
            raise
        for branch in self._branches:
            for r in results:
                branch.process(r)
        return results


class StreamTopology:
    def __init__(self):
        self._sources: List[StreamNode] = []

    def add_source(self, name: str, processor: Callable) -> StreamNode:
        node = StreamNode(name, processor)
        self._sources.append(node)
        return node

    def process_record(self, record: Dict[str, Any]) -> List[Dict[str, Any]]:
        all_results = []
        for source in self._sources:
            all_results.extend(source.process(record))
        return all_results

    def run(self, topic: str, kafka_stream: "KafkaStream", group_id: Optional[str] = None):
        consumer = kafka_stream.create_consumer(group_id=group_id)
        consumer.subscribe([topic])
        try:
            for msg in consumer:
                record = {"topic": msg.topic, "partition": msg.partition, "offset": msg.offset, "key": msg.key, "value": msg.value, "timestamp": msg.timestamp}
                self.process_record(record)
        finally:
            consumer.close()
