import logging
from typing import Any, Optional

import redis.asyncio as aioredis
from qdrant_client import QdrantClient
from qdrant_client.http.models import Distance, VectorParams
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy import text

from kernel.config import settings

logger = logging.getLogger(__name__)


class MemoryTier:
    EPHEMERAL = "ephemeral"
    WORKING = "working"
    LONG_TERM = "long_term"


class MemoryManager:
    def __init__(self):
        self.tiers: dict[str, Any] = {}
        self._redis: Optional[aioredis.Redis] = None
        self._qdrant: Optional[QdrantClient] = None
        self._db_engine = None

    async def initialize(self):
        self._redis = aioredis.from_url(settings.redis_url, decode_responses=True)
        self._qdrant = QdrantClient(url=settings.qdrant_url)
        self._db_engine = create_async_engine(settings.database_url, echo=False)

        self.tiers = {
            MemoryTier.EPHEMERAL: EphemeralMemory(self._redis),
            MemoryTier.WORKING: WorkingMemory(self._db_engine),
            MemoryTier.LONG_TERM: LongTermMemory(self._qdrant),
        }

        await self.tiers[MemoryTier.LONG_TERM].initialize()
        await self._init_db()
        logger.info("MemoryManager: all tiers initialized")

    async def _init_db(self):
        async with self._db_engine.begin() as conn:
            await conn.execute(text("""
                CREATE TABLE IF NOT EXISTS agent_memory (
                    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                    agent_id TEXT NOT NULL,
                    session_id TEXT NOT NULL,
                    key TEXT NOT NULL,
                    value JSONB NOT NULL,
                    created_at TIMESTAMPTZ DEFAULT NOW(),
                    expires_at TIMESTAMPTZ,
                    ttl_seconds INTEGER DEFAULT 3600
                )
            """))
            await conn.execute(text("""
                CREATE INDEX IF NOT EXISTS idx_agent_memory_lookup
                ON agent_memory(agent_id, session_id, key)
            """))

    async def store(self, tier: str, agent_id: str, key: str, value: Any, **kwargs):
        store = self.tiers.get(tier)
        if store:
            await store.store(agent_id, key, value, **kwargs)

    async def retrieve(self, tier: str, agent_id: str, key: str) -> Optional[Any]:
        store = self.tiers.get(tier)
        if store:
            return await store.retrieve(agent_id, key)
        return None

    async def search_semantic(self, query_vector: list[float], limit: int = 5) -> list[dict]:
        store = self.tiers.get(MemoryTier.LONG_TERM)
        if store:
            return await store.search(query_vector, limit)
        return []

    async def clear_ephemeral(self, agent_id: str):
        store = self.tiers.get(MemoryTier.EPHEMERAL)
        if store:
            await store.clear(agent_id)

    async def get_usage(self) -> dict:
        return {
            MemoryTier.EPHEMERAL: await self.tiers[MemoryTier.EPHEMERAL].count() if MemoryTier.EPHEMERAL in self.tiers else 0,
            MemoryTier.WORKING: 0,
            MemoryTier.LONG_TERM: self._qdrant.get_collection("agent_memory").points_count if self._qdrant else 0,
        }

    async def close(self):
        if self._redis:
            await self._redis.close()
        if self._db_engine:
            await self._db_engine.dispose()


class EphemeralMemory:
    def __init__(self, redis: aioredis.Redis):
        self.redis = redis
        self.ttl = 3600

    async def store(self, agent_id: str, key: str, value: Any, **kwargs):
        ttl = kwargs.get("ttl", self.ttl)
        await self.redis.setex(f"mem:ephemeral:{agent_id}:{key}", ttl, str(value))

    async def retrieve(self, agent_id: str, key: str) -> Optional[str]:
        return await self.redis.get(f"mem:ephemeral:{agent_id}:{key}")

    async def clear(self, agent_id: str):
        keys = await self.redis.keys(f"mem:ephemeral:{agent_id}:*")
        if keys:
            await self.redis.delete(*keys)

    async def count(self) -> int:
        return len(await self.redis.keys("mem:ephemeral:*"))


class WorkingMemory:
    def __init__(self, engine):
        self.engine = engine

    async def store(self, agent_id: str, key: str, value: Any, **kwargs):
        session_id = kwargs.get("session_id", "default")
        ttl = kwargs.get("ttl", 3600)
        async with AsyncSession(self.engine) as session:
            await session.execute(
                text("""
                    INSERT INTO agent_memory (agent_id, session_id, key, value, ttl_seconds, expires_at)
                    VALUES (:agent_id, :session_id, :key, :value::jsonb, :ttl, NOW() + interval '1 second' * :ttl)
                    ON CONFLICT (agent_id, session_id, key) DO UPDATE
                    SET value = :value, ttl_seconds = :ttl, expires_at = NOW() + interval '1 second' * :ttl
                """),
                {"agent_id": agent_id, "session_id": session_id, "key": key,
                 "value": str(value) if not isinstance(value, str) else value, "ttl": ttl},
            )
            await session.commit()

    async def retrieve(self, agent_id: str, key: str) -> Optional[dict]:
        async with AsyncSession(self.engine) as session:
            result = await session.execute(
                text("""
                    SELECT value FROM agent_memory
                    WHERE agent_id = :agent_id AND key = :key
                    AND (expires_at IS NULL OR expires_at > NOW())
                """),
                {"agent_id": agent_id, "key": key},
            )
            row = result.fetchone()
            return row[0] if row else None


class LongTermMemory:
    def __init__(self, qdrant: QdrantClient):
        self.qdrant = qdrant
        self.collection = "agent_memory"
        self.dimension = 1536

    async def initialize(self):
        collections = self.qdrant.get_collections().collections
        if not any(c.name == self.collection for c in collections):
            self.qdrant.create_collection(
                collection_name=self.collection,
                vectors_config=VectorParams(size=self.dimension, distance=Distance.COSINE),
            )
            logger.info("Created Qdrant collection: %s", self.collection)

    async def store(self, agent_id: str, key: str, value: Any, **kwargs):
        vector = kwargs.get("vector")
        if vector:
            self.qdrant.upsert(
                collection_name=self.collection,
                points=[{
                    "id": hash(f"{agent_id}:{key}") % (2**63),
                    "vector": vector,
                    "payload": {"agent_id": agent_id, "key": key, "value": str(value)},
                }],
            )

    async def retrieve(self, agent_id: str, key: str) -> Optional[dict]:
        result = self.qdrant.scroll(
            collection_name=self.collection,
            filter={"must": [
                {"key": "agent_id", "match": {"value": agent_id}},
                {"key": "key", "match": {"value": key}},
            ]},
            limit=1,
        )
        points = result[0]
        return points[0].payload if points else None

    async def search(self, vector: list[float], limit: int = 5) -> list[dict]:
        results = self.qdrant.search(
            collection_name=self.collection,
            query_vector=vector,
            limit=limit,
        )
        return [{"id": r.id, "score": r.score, "payload": r.payload} for r in results]
