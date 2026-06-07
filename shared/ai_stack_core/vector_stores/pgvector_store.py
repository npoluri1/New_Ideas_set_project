import asyncio
import logging
import uuid
from typing import Any, Optional

from .base import VectorStore, VectorStoreConfig, VectorStoreError, SearchResult

logger = logging.getLogger(__name__)

try:
    from sqlalchemy.ext.asyncio import (
        AsyncEngine,
        AsyncSession,
        async_sessionmaker,
        create_async_engine,
    )
    from sqlalchemy import text, select, delete, ColumnElement
    from sqlalchemy.pool import QueuePool

    HAS_SQLALCHEMY = True
except ImportError:
    HAS_SQLALCHEMY = False

try:
    from pgvector.sqlalchemy import Vector as PGVectorType

    HAS_PGVECTOR = True
except ImportError:
    HAS_PGVECTOR = False


class PGVectorStore(VectorStore):

    def __init__(
        self,
        config: VectorStoreConfig,
        connection_string: str,
        pool_size: int = 10,
        max_overflow: int = 20,
        echo: bool = False,
    ):
        super().__init__(config)
        self._connection_string = connection_string
        self._pool_size = pool_size
        self._max_overflow = max_overflow
        self._echo = echo
        self._engine: Optional[AsyncEngine] = None
        self._session_factory: Optional[async_sessionmaker[AsyncSession]] = None
        self._lock = asyncio.Lock()

        if not HAS_SQLALCHEMY:
            raise VectorStoreError(
                "sqlalchemy[asyncio] not installed. pip install sqlalchemy[asyncio] asyncpg"
            )
        if not HAS_PGVECTOR:
            raise VectorStoreError(
                "pgvector not installed. pip install pgvector"
            )

    async def _get_engine(self) -> AsyncEngine:
        if self._engine is None:
            self._engine = create_async_engine(
                self._connection_string,
                pool_size=self._pool_size,
                max_overflow=self._max_overflow,
                pool_pre_ping=True,
                poolclass=QueuePool,
                echo=self._echo,
                connect_args={
                    "statement_cache_size": 0,
                    "prepared_statement_cache_size": 0,
                },
            )
            self._session_factory = async_sessionmaker(
                self._engine, class_=AsyncSession, expire_on_commit=False
            )
        return self._engine

    async def _get_session(self) -> AsyncSession:
        engine = await self._get_engine()
        return self._session_factory()  # type: ignore

    async def _execute_with_retry(self, operation: str, *args: Any, **kwargs: Any):
        last_error: Optional[Exception] = None
        for attempt in range(1, self.config.max_retries + 1):
            try:
                session = await self._get_session()
                async with session:
                    result = await session.execute(*args, **kwargs)
                    await session.commit()
                    return result
            except Exception as e:
                last_error = e
                self._log.warning(
                    "%s attempt %d/%d failed: %s",
                    operation,
                    attempt,
                    self.config.max_retries,
                    e,
                )
                if attempt < self.config.max_retries:
                    await asyncio.sleep(self.config.retry_delay * attempt)
        raise VectorStoreError(
            f"{operation} failed after {self.config.max_retries} attempts: {last_error}"
        )

    async def create_collection(
        self,
        name: str,
        dimension: Optional[int] = None,
        index_type: str = "hnsw",
        index_options: Optional[dict[str, Any]] = None,
    ) -> None:
        dim = dimension or self.config.embedding_dim
        opts = index_options or {}

        async with self._lock:
            engine = await self._get_engine()
            async with engine.begin() as conn:
                await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
                await conn.execute(
                    text(
                        f"""
                    CREATE TABLE IF NOT EXISTS "{name}" (
                        id UUID PRIMARY KEY,
                        vector vector({dim}),
                        payload JSONB DEFAULT '{{}}'::jsonb,
                        created_at TIMESTAMPTZ DEFAULT NOW()
                    )
                    """
                    )
                )

                idx_name = f"idx_{name}_vector"
                if index_type == "hnsw":
                    m = opts.get("m", 16)
                    ef_construction = opts.get("ef_construction", 200)
                    distance = opts.get("distance", "vector_cosine_ops")
                    await conn.execute(
                        text(
                            f"""
                        CREATE INDEX IF NOT EXISTS "{idx_name}"
                        ON "{name}" USING hnsw (vector {distance})
                        WITH (m = {m}, ef_construction = {ef_construction})
                        """
                        )
                    )
                elif index_type == "ivfflat":
                    lists = opts.get("lists", 100)
                    distance = opts.get("distance", "vector_cosine_ops")
                    await conn.execute(
                        text(
                            f"""
                        CREATE INDEX IF NOT EXISTS "{idx_name}"
                        ON "{name}" USING ivfflat (vector {distance})
                        WITH (lists = {lists})
                        """
                        )
                    )

                await conn.execute(
                    text(
                        f"""
                    CREATE INDEX IF NOT EXISTS "{idx_name}_payload"
                    ON "{name}" USING gin (payload)
                    """
                    )
                )

        self._log.info("Created collection '%s' (dim=%d, index=%s)", name, dim, index_type)

    async def add(
        self,
        collection: str,
        vectors: list[list[float]],
        ids: Optional[list[str]] = None,
        payloads: Optional[list[dict[str, Any]]] = None,
    ) -> list[str]:
        resolved_ids: list[str] = []
        dim = self.config.embedding_dim

        for i in range(len(vectors)):
            vid = ids[i] if ids and i < len(ids) else str(uuid.uuid4())
            resolved_ids.append(vid)

        for i, v in enumerate(vectors):
            if len(v) != dim:
                raise VectorStoreError(
                    f"Vector at index {i} has dimension {len(v)}, expected {dim}"
                )

        placeholders: list[str] = []
        params: dict[str, Any] = {}
        for i in range(len(vectors)):
            key = f"id_{i}"
            placeholders.append(
                f"(:{key}_id, :{key}_vec, :{key}_payload::jsonb)"
            )
            params[f"{key}_id"] = resolved_ids[i]
            params[f"{key}_vec"] = str(vectors[i])
            params[f"{key}_payload"] = (
                payloads[i] if payloads and i < len(payloads) else {}
            )

        sql = f"""
            INSERT INTO "{collection}" (id, vector, payload)
            VALUES {', '.join(placeholders)}
            ON CONFLICT (id) DO UPDATE SET
                vector = EXCLUDED.vector,
                payload = EXCLUDED.payload
        """

        await self._execute_with_retry("add", text(sql), params)
        self._log.debug("Added %d vectors to '%s'", len(vectors), collection)
        return resolved_ids

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int = 10,
        filter: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        distance_op = "<=>"
        order = "ASC"

        if filter:
            where_clauses: list[str] = []
            filter_params: dict[str, Any] = {}
            for j, (key, value) in enumerate(filter.items()):
                pk = f"filt_{j}"
                if isinstance(value, dict):
                    for op, val in value.items():
                        if op == "$gt":
                            where_clauses.append(
                                f"CAST(payload->>'{key}' AS NUMERIC) > :{pk}_gt"
                            )
                            filter_params[f"{pk}_gt"] = val
                        elif op == "$gte":
                            where_clauses.append(
                                f"CAST(payload->>'{key}' AS NUMERIC) >= :{pk}_gte"
                            )
                            filter_params[f"{pk}_gte"] = val
                        elif op == "$lt":
                            where_clauses.append(
                                f"CAST(payload->>'{key}' AS NUMERIC) < :{pk}_lt"
                            )
                            filter_params[f"{pk}_lt"] = val
                        elif op == "$lte":
                            where_clauses.append(
                                f"CAST(payload->>'{key}' AS NUMERIC) <= :{pk}_lte"
                            )
                            filter_params[f"{pk}_lte"] = val
                        elif op == "$ne":
                            where_clauses.append(
                                f"payload->>'{key}' != :{pk}_ne"
                            )
                            filter_params[f"{pk}_ne"] = val
                        elif op == "$in":
                            where_clauses.append(
                                f"payload->>'{key}' = ANY(:{pk}_in)"
                            )
                            filter_params[f"{pk}_in"] = val
                        elif op == "$contains":
                            where_clauses.append(
                                f"payload @> :{pk}_contains::jsonb"
                            )
                            filter_params[f"{pk}_contains"] = (
                                json.dumps(val) if isinstance(val, dict) else val
                            )
                else:
                    where_clauses.append(f"payload->>'{key}' = :{pk}")
                    filter_params[pk] = str(value)

            where_sql = " AND ".join(where_clauses) if where_clauses else "TRUE"
            sql = text(
                f"""
                SELECT id, vector {distance_op} :query_vec AS distance, payload
                FROM "{collection}"
                WHERE {where_sql}
                ORDER BY distance {order}
                LIMIT :limit
            """
            )
            params: dict[str, Any] = {
                "query_vec": str(query_vector),
                "limit": top_k,
            }
            params.update(filter_params)
        else:
            sql = text(
                f"""
                SELECT id, vector {distance_op} :query_vec AS distance, payload
                FROM "{collection}"
                ORDER BY distance {order}
                LIMIT :limit
            """
            )
            params = {"query_vec": str(query_vector), "limit": top_k}

        result = await self._execute_with_retry("search", sql, params)
        rows = result.fetchall() if result else []

        results_list: list[SearchResult] = []
        for row in rows:
            results_list.append(
                SearchResult(
                    id=str(row[0]),
                    score=float(row[1]),
                    payload=dict(row[2]) if row[2] else {},
                )
            )
        return results_list

    async def delete(
        self,
        collection: str,
        ids: Optional[list[str]] = None,
        filter: Optional[dict[str, Any]] = None,
    ) -> None:
        if ids and filter:
            filter_clauses: list[str] = []
            params: dict[str, Any] = {}
            for j, (key, value) in enumerate(filter.items()):
                pk = f"df_{j}"
                filter_clauses.append(f"payload->>'{key}' = :{pk}")
                params[pk] = str(value)
            filter_sql = " AND ".join(filter_clauses)
            sql = text(
                f"""
                DELETE FROM "{collection}"
                WHERE id = ANY(:ids) AND ({filter_sql})
            """
            )
            params["ids"] = [str(i) for i in ids]
        elif ids:
            sql = text(f'DELETE FROM "{collection}" WHERE id = ANY(:ids)')
            params = {"ids": [str(i) for i in ids]}
        elif filter:
            filter_clauses = []
            params = {}
            for j, (key, value) in enumerate(filter.items()):
                pk = f"df_{j}"
                filter_clauses.append(f"payload->>'{key}' = :{pk}")
                params[pk] = str(value)
            filter_sql = " AND ".join(filter_clauses)
            sql = text(f'DELETE FROM "{collection}" WHERE {filter_sql}')
        else:
            raise VectorStoreError("Must specify ids or filter for delete")

        await self._execute_with_retry("delete", sql, params)
        self._log.debug("Deleted from '%s'", collection)

    async def list_collections(self) -> list[str]:
        engine = await self._get_engine()
        async with engine.begin() as conn:
            result = await conn.execute(
                text(
                    """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                AND table_type = 'BASE TABLE'
                AND table_name NOT LIKE 'pg_%'
                AND table_name NOT LIKE 'sql_%'
                ORDER BY table_name
            """
                )
            )
            return [row[0] for row in result.fetchall()]

    async def count(self, collection: str) -> int:
        result = await self._execute_with_retry(
            "count", text(f'SELECT COUNT(*) FROM "{collection}"')
        )
        if result is None:
            return 0
        return result.scalar() or 0

    async def delete_collection(self, name: str) -> None:
        async with self._lock:
            engine = await self._get_engine()
            async with engine.begin() as conn:
                await conn.execute(
                    text(f'DROP TABLE IF EXISTS "{name}" CASCADE')
                )
        self._log.info("Deleted collection '%s'", name)

    async def close(self) -> None:
        if self._engine:
            await self._engine.dispose()
            self._engine = None
            self._session_factory = None
            self._log.debug("Connection pool disposed")


import json
