import asyncio
import logging
import time
import uuid
from typing import Any, Optional

from .base import VectorStore, VectorStoreConfig, VectorStoreError, SearchResult

logger = logging.getLogger(__name__)

try:
    from pinecone import Pinecone as PineconeClient
    from pinecone import ServerlessSpec, PodSpec
    from pinecone.core.client.exceptions import ApiException

    HAS_PINECONE = True
except ImportError:
    HAS_PINECONE = False

try:
    from pinecone.grpc import PineconeGRPC

    HAS_PINECONE_GRPC = True
except ImportError:
    HAS_PINECONE_GRPC = False

try:
    import aiohttp

    HAS_AIOHTTP = True
except ImportError:
    HAS_AIOHTTP = False


class PineconeStore(VectorStore):

    def __init__(
        self,
        config: VectorStoreConfig,
        api_key: str,
        environment: Optional[str] = None,
        use_grpc: bool = False,
        pool_threads: int = 8,
        max_retries_per_request: int = 3,
    ):
        super().__init__(config)
        self._api_key = api_key
        self._environment = environment
        self._use_grpc = use_grpc
        self._pool_threads = pool_threads
        self._max_retries_per_request = max_retries_per_request
        self._client: Optional[Any] = None
        self._index_hosts: dict[str, Any] = {}
        self._rate_limit_semaphore: Optional[asyncio.Semaphore] = None
        self._last_rate_limit_reset: float = time.time()
        self._lock = asyncio.Lock()

        if not HAS_PINECONE:
            raise VectorStoreError(
                "pinecone-client not installed. pip install pinecone-client"
            )

    @property
    def _pc(self) -> Any:
        if self._client is None:
            kwargs: dict[str, Any] = {
                "api_key": self._api_key,
                "pool_threads": self._pool_threads,
            }
            if self._environment:
                kwargs["environment"] = self._environment
            if self._use_grpc and HAS_PINECONE_GRPC:
                self._client = PineconeGRPC(**kwargs)
            else:
                self._client = PineconeClient(**kwargs)
        return self._client

    async def _get_index(self, name: str) -> Any:
        if name not in self._index_hosts:
            try:
                idx = self._pc.Index(name)
                self._index_hosts[name] = idx
            except Exception as e:
                raise VectorStoreError(
                    f"Failed to get index '{name}': {e}"
                )
        return self._index_hosts[name]

    async def _rate_limit(self) -> None:
        if self._rate_limit_semaphore is None:
            async with self._lock:
                if self._rate_limit_semaphore is None:
                    self._rate_limit_semaphore = asyncio.Semaphore(20)

        now = time.time()
        if now - self._last_rate_limit_reset > 1.0:
            self._last_rate_limit_reset = now

        await self._rate_limit_semaphore.acquire()
        asyncio.get_event_loop().call_later(
            0.05, self._rate_limit_semaphore.release
        )

    async def _execute(self, method: str, *args: Any, **kwargs: Any):
        await self._rate_limit()
        last_error: Optional[Exception] = None
        for attempt in range(1, self.config.max_retries + 1):
            try:
                fn = getattr(self._pc, method, None)
                if fn is None:
                    fn = getattr(self._pc.Index, method, None)
                if fn is None:
                    raise VectorStoreError(f"Method '{method}' not found")
                return fn(*args, **kwargs)
            except ApiException as e:
                last_error = e
                if e.status == 429:
                    wait = self.config.retry_delay * (2**attempt)
                    self._log.warning(
                        "Rate limited, retrying in %.1fs", wait
                    )
                    await asyncio.sleep(wait)
                elif e.status >= 500 and attempt < self.config.max_retries:
                    wait = self.config.retry_delay * (2 ** (attempt - 1))
                    self._log.warning(
                        "%s attempt %d/%d failed (HTTP %d), retrying in %.1fs",
                        method,
                        attempt,
                        self.config.max_retries,
                        e.status,
                        wait,
                    )
                    await asyncio.sleep(wait)
                else:
                    raise VectorStoreError(
                        f"Pinecone API error: {e}"
                    )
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

    async def create_collection(
        self,
        name: str,
        dimension: Optional[int] = None,
        metric: str = "cosine",
        spec: str = "serverless",
        cloud: str = "aws",
        region: str = "us-east-1",
        replicas: int = 1,
        pods: int = 1,
        pod_type: str = "p1.x1",
        metadata_config: Optional[dict[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        dim = dimension or self.config.embedding_dim

        existing_indexes = self._pc.list_indexes()
        if existing_indexes and any(
            idx.name == name for idx in existing_indexes
        ):
            self._log.info("Index '%s' already exists", name)
            return

        if spec == "serverless":
            spec_obj = ServerlessSpec(cloud=cloud, region=region)
        else:
            spec_obj = PodSpec(
                environment=region,
                replicas=replicas,
                pods=pods,
                pod_type=pod_type,
                metadata_config=metadata_config,
            )

        try:
            self._pc.create_index(
                name=name,
                dimension=dim,
                metric=metric,
                spec=spec_obj,
                **kwargs,
            )
            self._log.info(
                "Created index '%s' (dim=%d, metric=%s, spec=%s)",
                name,
                dim,
                metric,
                spec,
            )
            self._wait_for_index_ready(name)
        except Exception as e:
            raise VectorStoreError(
                f"Failed to create index '{name}': {e}"
            )

    def _wait_for_index_ready(self, name: str, timeout: float = 120.0) -> None:
        start = time.time()
        while time.time() - start < timeout:
            try:
                desc = self._pc.describe_index(name)
                if desc.status and desc.status.get("ready", False):
                    return
            except Exception:
                pass
            time.sleep(2)
        self._log.warning(
            "Timeout waiting for index '%s' to be ready", name
        )

    async def add(
        self,
        collection: str,
        vectors: list[list[float]],
        ids: Optional[list[str]] = None,
        payloads: Optional[list[dict[str, Any]]] = None,
        namespace: str = "",
    ) -> list[str]:
        resolved_ids = [
            ids[i] if ids and i < len(ids) else str(uuid.uuid4())
            for i in range(len(vectors))
        ]
        index = await self._get_index(collection)

        vectors_to_upsert: list[tuple[str, list[float], dict[str, Any]]] = []
        for i in range(len(vectors)):
            vec = vectors[i].tolist() if hasattr(vectors[i], "tolist") else list(vectors[i])
            payload = payloads[i] if payloads and i < len(payloads) else {}
            vectors_to_upsert.append((resolved_ids[i], vec, payload))

        bs = self.config.batch_size
        for i in range(0, len(vectors_to_upsert), bs):
            batch = vectors_to_upsert[i : i + bs]
            items: list[tuple[str, list[float], dict[str, Any]]] = []
            for item in batch:
                items.append((item[0], item[1], item[2]))

            try:
                index.upsert(
                    vectors=items,
                    namespace=namespace,
                    batch_size=bs,
                    show_progress=False,
                )
            except ApiException as e:
                raise VectorStoreError(
                    f"Pinecone upsert failed: {e}"
                )

        self._log.debug(
            "Added %d vectors to '%s'%s",
            len(vectors),
            collection,
            f" (ns={namespace})" if namespace else "",
        )
        return resolved_ids

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int = 10,
        filter: Optional[dict[str, Any]] = None,
        namespace: str = "",
        include_values: bool = True,
        include_metadata: bool = True,
    ) -> list[SearchResult]:
        index = await self._get_index(collection)

        query_kwargs: dict[str, Any] = {
            "vector": query_vector,
            "top_k": top_k,
            "namespace": namespace,
            "include_values": include_values,
            "include_metadata": include_metadata,
        }
        if filter:
            query_kwargs["filter"] = self._build_filter(filter)

        try:
            result = index.query(**query_kwargs)
        except ApiException as e:
            raise VectorStoreError(
                f"Pinecone query failed: {e}"
            )

        results_list: list[SearchResult] = []
        if result and result.matches:
            for match in result.matches:
                vec = None
                if include_values and hasattr(match, "values") and match.values:
                    vec = match.values.tolist() if hasattr(match.values, "tolist") else list(match.values)

                payload = {}
                if include_metadata and hasattr(match, "metadata") and match.metadata:
                    payload = dict(match.metadata)

                results_list.append(
                    SearchResult(
                        id=match.id,
                        score=match.score,
                        vector=vec,
                        payload=payload,
                    )
                )
        return results_list

    def _build_filter(self, filter: dict[str, Any]) -> dict[str, Any]:
        pinecone_filter: dict[str, Any] = {}
        for key, value in filter.items():
            if isinstance(value, dict):
                for op, val in value.items():
                    if op == "$gt":
                        pinecone_filter[key] = {"$gt": val}
                    elif op == "$gte":
                        pinecone_filter[key] = {"$gte": val}
                    elif op == "$lt":
                        pinecone_filter[key] = {"$lt": val}
                    elif op == "$lte":
                        pinecone_filter[key] = {"$lte": val}
                    elif op == "$ne":
                        pinecone_filter[key] = {"$ne": val}
                    elif op == "$in":
                        pinecone_filter[key] = {"$in": val}
                    elif op == "$nin":
                        pinecone_filter[key] = {"$nin": val}
                    elif op == "$exists":
                        pinecone_filter[key] = {"$exists": val}
            elif isinstance(value, list):
                pinecone_filter[key] = {"$in": value}
            else:
                pinecone_filter[key] = {"$eq": value}
        return pinecone_filter

    async def delete(
        self,
        collection: str,
        ids: Optional[list[str]] = None,
        filter: Optional[dict[str, Any]] = None,
        namespace: str = "",
        delete_all: bool = False,
    ) -> None:
        index = await self._get_index(collection)

        try:
            if delete_all:
                index.delete(delete_all=True, namespace=namespace)
            elif ids and filter:
                pinecone_filter = self._build_filter(filter)
                index.delete(
                    ids=ids,
                    filter=pinecone_filter,
                    namespace=namespace,
                )
            elif ids:
                index.delete(ids=ids, namespace=namespace)
            elif filter:
                pinecone_filter = self._build_filter(filter)
                index.delete(filter=pinecone_filter, namespace=namespace)
            else:
                raise VectorStoreError(
                    "Must specify ids, filter, or delete_all for delete"
                )
        except ApiException as e:
            raise VectorStoreError(
                f"Pinecone delete failed: {e}"
            )

    async def list_collections(self) -> list[str]:
        indexes = self._pc.list_indexes()
        return [idx.name for idx in indexes] if indexes else []

    async def count(self, collection: str) -> int:
        index = await self._get_index(collection)
        try:
            stats = index.describe_index_stats()
            return stats.total_vector_count if stats else 0
        except ApiException:
            return 0

    async def delete_collection(self, name: str) -> None:
        try:
            self._pc.delete_index(name)
            self._index_hosts.pop(name, None)
            self._log.info("Deleted index '%s'", name)
        except ApiException as e:
            raise VectorStoreError(
                f"Failed to delete index '{name}': {e}"
            )

    async def describe_index(self, name: str) -> dict[str, Any]:
        try:
            desc = self._pc.describe_index(name)
            if hasattr(desc, "to_dict"):
                return desc.to_dict()
            return dict(desc)
        except ApiException as e:
            raise VectorStoreError(
                f"Failed to describe index '{name}': {e}"
            )

    async def list_namespaces(self, collection: str) -> list[str]:
        index = await self._get_index(collection)
        try:
            stats = index.describe_index_stats()
            if stats and hasattr(stats, "namespaces"):
                return list(stats.namespaces.keys())
            return []
        except ApiException:
            return []

    async def close(self) -> None:
        self._index_hosts.clear()
        self._log.debug("Pinecone store closed")
