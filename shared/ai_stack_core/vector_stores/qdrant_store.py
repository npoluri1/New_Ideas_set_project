import asyncio
import logging
import uuid
from typing import Any, Optional

from .base import VectorStore, VectorStoreConfig, VectorStoreError, SearchResult

logger = logging.getLogger(__name__)

try:
    from qdrant_client import QdrantClient as SyncQdrantClient
    from qdrant_client.http import models as qdrant_models
    from qdrant_client.http.exceptions import UnexpectedResponse

    HAS_QDRANT = True
except ImportError:
    HAS_QDRANT = False

try:
    from qdrant_client import AsyncQdrantClient

    HAS_ASYNC_QDRANT = True
except ImportError:
    HAS_ASYNC_QDRANT = False


class QdrantStore(VectorStore):

    def __init__(
        self,
        config: VectorStoreConfig,
        url: str = "http://localhost:6333",
        api_key: Optional[str] = None,
        grpc_port: int = 6334,
        prefer_grpc: bool = False,
        timeout: float = 30.0,
        https: bool = False,
    ):
        super().__init__(config)
        self._url = url
        self._api_key = api_key
        self._grpc_port = grpc_port
        self._prefer_grpc = prefer_grpc
        self._https = https
        self._timeout = timeout
        self._sync_client: Optional[SyncQdrantClient] = None
        self._async_client: Optional[Any] = None
        self._rate_limit_semaphore: Optional[asyncio.Semaphore] = None
        self._lock = asyncio.Lock()

        if not HAS_QDRANT:
            raise VectorStoreError(
                "qdrant-client not installed. pip install qdrant-client"
            )

    @property
    def _client(self) -> SyncQdrantClient:
        if self._sync_client is None:
            self._sync_client = SyncQdrantClient(
                url=self._url,
                api_key=self._api_key,
                grpc_port=self._grpc_port,
                prefer_grpc=self._prefer_grpc,
                https=self._https,
                timeout=self._timeout,
            )
        return self._sync_client

    @property
    def _async(self) -> Any:
        if self._async_client is None and HAS_ASYNC_QDRANT:
            self._async_client = AsyncQdrantClient(
                url=self._url,
                api_key=self._api_key,
                grpc_port=self._grpc_port,
                prefer_grpc=self._prefer_grpc,
                https=self._https,
                timeout=self._timeout,
            )
        return self._async_client

    async def _ensure_rate_limiter(self) -> None:
        if self._rate_limit_semaphore is None:
            async with self._lock:
                if self._rate_limit_semaphore is None:
                    self._rate_limit_semaphore = asyncio.Semaphore(50)

    async def _execute_async(self, method: str, *args: Any, **kwargs: Any):
        await self._ensure_rate_limiter()
        if self._async is None:
            return await self._execute_sync(method, *args, **kwargs)

        async with self._rate_limit_semaphore:  # type: ignore
            last_error: Optional[Exception] = None
            for attempt in range(1, self.config.max_retries + 1):
                try:
                    fn = getattr(self._async, method, None)
                    if fn is None:
                        raise VectorStoreError(
                            f"Method '{method}' not found on async client"
                        )
                    return await fn(*args, **kwargs)
                except Exception as e:
                    last_error = e
                    if attempt < self.config.max_retries:
                        wait = self.config.retry_delay * (2 ** (attempt - 1))
                        self._log.warning(
                            "%s attempt %d/%d failed, retrying in %.1fs: %s",
                            method,
                            attempt,
                            self.config.max_retries,
                            wait,
                            e,
                        )
                        await asyncio.sleep(wait)
            raise VectorStoreError(
                f"{method} failed after {self.config.max_retries} attempts: {last_error}"
            )

    def _execute_sync(self, method: str, *args: Any, **kwargs: Any):
        fn = getattr(self._client, method, None)
        if fn is None:
            raise VectorStoreError(
                f"Method '{method}' not found on sync client"
            )
        return fn(*args, **kwargs)

    async def create_collection(
        self,
        name: str,
        vectors_config: Optional[dict[str, Any]] = None,
        hnsw_config: Optional[dict[str, Any]] = None,
        quantization_config: Optional[dict[str, Any]] = None,
        optimizers_config: Optional[dict[str, Any]] = None,
        wal_config: Optional[dict[str, Any]] = None,
        on_disk_payload: bool = True,
        replication_factor: int = 1,
        **kwargs: Any,
    ) -> None:
        if vectors_config is None:
            vectors_config = {
                "size": self.config.embedding_dim,
                "distance": qdrant_models.Distance.COSINE,
            }

        if isinstance(vectors_config, dict) and "distance" in vectors_config:
            dist_val = vectors_config["distance"]
            if isinstance(dist_val, str):
                vectors_config["distance"] = getattr(
                    qdrant_models.Distance, dist_val.upper()
                )

        hnsw = None
        if hnsw_config:
            hnsw = qdrant_models.HnswConfigDiff(**hnsw_config)
        else:
            hnsw = qdrant_models.HnswConfigDiff(
                m=16,
                ef_construct=200,
                full_scan_threshold=10000,
            )

        quant = None
        if quantization_config:
            quant_type = quantization_config.get("type", "scalar")
            if quant_type == "scalar":
                quant = qdrant_models.ScalarQuantization(
                    scalar=qdrant_models.ScalarQuantizationConfig(
                        type=qdrant_models.QuantizationType.SCALAR,
                        quantile=quantization_config.get("quantile", 0.99),
                        always_ram=quantization_config.get("always_ram", True),
                    )
                )
            elif quant_type == "product":
                quant = qdrant_models.ProductQuantization(
                    product=qdrant_models.ProductQuantizationConfig(
                        compression=qdrant_models.CompressionRatio(
                            quantization_config.get("compression", "x16")
                        ),
                        always_ram=quantization_config.get("always_ram", True),
                    )
                )
            elif quant_type == "binary":
                quant = qdrant_models.BinaryQuantization(
                    binary=qdrant_models.BinaryQuantizationConfig(
                        always_ram=quantization_config.get("always_ram", True),
                    )
                )

        opts = None
        if optimizers_config:
            opts = qdrant_models.OptimizersConfigDiff(**optimizers_config)

        wal = None
        if wal_config:
            wal = qdrant_models.WalConfigDiff(**wal_config)

        collection_exists = False
        try:
            existing = await self._execute_async("get_collection", name)
            collection_exists = True
        except Exception:
            pass

        if collection_exists:
            self._log.info("Collection '%s' already exists", name)
            return

        vectors_setup: Any
        if isinstance(vectors_config, dict):
            vectors_setup = qdrant_models.VectorParams(**vectors_config)
        else:
            vectors_setup = vectors_config

        await self._execute_async(
            "create_collection",
            collection_name=name,
            vectors_config=vectors_setup,
            hnsw_config=hnsw,
            quantization_config=quant,
            optimizers_config=opts,
            wal_config=wal,
            on_disk_payload=on_disk_payload,
            replication_factor=replication_factor,
        )
        self._log.info("Created collection '%s'", name)

    async def _ensure_collection_exists(self, name: str) -> None:
        try:
            await self._execute_async("get_collection", name)
        except Exception:
            await self.create_collection(name)

    async def add(
        self,
        collection: str,
        vectors: list[list[float]],
        ids: Optional[list[str]] = None,
        payloads: Optional[list[dict[str, Any]]] = None,
    ) -> list[str]:
        resolved_ids = [
            ids[i] if ids and i < len(ids) else str(uuid.uuid4())
            for i in range(len(vectors))
        ]
        points: list[qdrant_models.PointStruct] = []
        for i, vec in enumerate(vectors):
            points.append(
                qdrant_models.PointStruct(
                    id=resolved_ids[i],
                    vector=vec.tolist() if hasattr(vec, "tolist") else list(vec),
                    payload=payloads[i] if payloads and i < len(payloads) else {},
                )
            )

        bs = self.config.batch_size
        for i in range(0, len(points), bs):
            batch = points[i : i + bs]
            await self._execute_async(
                "upsert",
                collection_name=collection,
                points=batch,
                wait=True,
            )

        self._log.debug("Added %d vectors to '%s'", len(vectors), collection)
        return resolved_ids

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int = 10,
        filter: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        qdrant_filter = None
        if filter:
            qdrant_filter = self._build_filter(filter)

        result = await self._execute_async(
            "search",
            collection_name=collection,
            query_vector=query_vector,
            limit=top_k,
            query_filter=qdrant_filter,
            with_payload=True,
            with_vectors=True,
        )

        results_list: list[SearchResult] = []
        for scored in result:
            vector = None
            if hasattr(scored, "vector") and scored.vector:
                vector = (
                    scored.vector.tolist()
                    if hasattr(scored.vector, "tolist")
                    else list(scored.vector)
                )
            payload = dict(scored.payload) if scored.payload else {}
            results_list.append(
                SearchResult(
                    id=str(scored.id),
                    score=scored.score,
                    vector=vector,
                    payload=payload,
                )
            )
        return results_list

    def _build_filter(
        self, filter: dict[str, Any]
    ) -> qdrant_models.Filter:
        must_conditions: list[qdrant_models.FieldCondition] = []
        for key, value in filter.items():
            if isinstance(value, dict):
                for op, val in value.items():
                    if op == "$gt":
                        must_conditions.append(
                            qdrant_models.FieldCondition(
                                key=key,
                                range=qdrant_models.Range(gt=val),
                            )
                        )
                    elif op == "$gte":
                        must_conditions.append(
                            qdrant_models.FieldCondition(
                                key=key,
                                range=qdrant_models.Range(gte=val),
                            )
                        )
                    elif op == "$lt":
                        must_conditions.append(
                            qdrant_models.FieldCondition(
                                key=key,
                                range=qdrant_models.Range(lt=val),
                            )
                        )
                    elif op == "$lte":
                        must_conditions.append(
                            qdrant_models.FieldCondition(
                                key=key,
                                range=qdrant_models.Range(lte=val),
                            )
                        )
                    elif op == "$ne":
                        must_conditions.append(
                            qdrant_models.FieldCondition(
                                key=key,
                                match=qdrant_models.MatchExcept(
                                    except_=[val]
                                ),
                            )
                        )
                    elif op == "$in":
                        must_conditions.append(
                            qdrant_models.FieldCondition(
                                key=key,
                                match=qdrant_models.MatchAny(any=val),
                            )
                        )
                    elif op == "$nin":
                        must_conditions.append(
                            qdrant_models.FieldCondition(
                                key=key,
                                match=qdrant_models.MatchExcept(
                                    except_=val
                                ),
                            )
                        )
            else:
                must_conditions.append(
                    qdrant_models.FieldCondition(
                        key=key,
                        match=qdrant_models.MatchValue(value=value),
                    )
                )
        return qdrant_models.Filter(must=must_conditions)

    async def delete(
        self,
        collection: str,
        ids: Optional[list[str]] = None,
        filter: Optional[dict[str, Any]] = None,
    ) -> None:
        if ids:
            qdrant_filter = None
            if filter:
                qdrant_filter = self._build_filter(filter)
            await self._execute_async(
                "delete",
                collection_name=collection,
                points_selector=qdrant_models.FilterSelector(
                    filter=qdrant_filter or qdrant_models.Filter()
                )
                if qdrant_filter
                else qdrant_models.PointIdsList(
                    points=[str(i) for i in ids]
                ),
            )
        elif filter:
            await self._execute_async(
                "delete",
                collection_name=collection,
                points_selector=qdrant_models.FilterSelector(
                    filter=self._build_filter(filter)
                ),
            )
        else:
            raise VectorStoreError("Must specify ids or filter for delete")

    async def list_collections(self) -> list[str]:
        result = await self._execute_async("get_collections")
        if hasattr(result, "collections"):
            return [c.name for c in result.collections]
        return []

    async def count(self, collection: str) -> int:
        result = await self._execute_async("count", collection_name=collection)
        return result.count if hasattr(result, "count") else 0

    async def delete_collection(self, name: str) -> None:
        try:
            await self._execute_async("delete_collection", name)
            self._log.info("Deleted collection '%s'", name)
        except Exception as e:
            raise VectorStoreError(
                f"Failed to delete collection '{name}': {e}"
            )

    async def create_payload_index(
        self,
        collection: str,
        field_name: str,
        field_schema: Optional[str] = None,
        field_type: Optional[str] = None,
    ) -> None:
        schema = field_schema or field_type or "keyword"
        await self._execute_async(
            "create_payload_index",
            collection_name=collection,
            field_name=field_name,
            field_schema=schema,
        )
        self._log.info(
            "Created payload index on '%s.%s'", collection, field_name
        )

    async def close(self) -> None:
        if self._async_client:
            await self._async_client.close()
            self._async_client = None
        if self._sync_client:
            self._sync_client.close()
            self._sync_client = None
        self._log.debug("Qdrant store closed")
