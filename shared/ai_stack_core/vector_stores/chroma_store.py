import asyncio
import logging
import uuid
from typing import Any, Optional

from .base import VectorStore, VectorStoreConfig, VectorStoreError, SearchResult

logger = logging.getLogger(__name__)

try:
    import chromadb
    from chromadb.config import Settings as ChromaSettings
    from chromadb.api.types import EmbeddingFunction as ChromaEmbeddingFn

    HAS_CHROMA = True
except ImportError:
    HAS_CHROMA = False

try:
    import httpx

    HAS_HTTPX = True
except ImportError:
    HAS_HTTPX = False


class _ChromaEmbeddingAdapter(ChromaEmbeddingFn):
    def __init__(self, fn):
        self._fn = fn

    def __call__(self, texts: list[str]) -> list[list[float]]:
        return self._fn(texts)


class ChromaStore(VectorStore):

    def __init__(
        self,
        config: VectorStoreConfig,
        persist_directory: str = "./data/chroma",
        http_host: Optional[str] = None,
        http_port: int = 8000,
        collection_metadata: Optional[dict[str, Any]] = None,
    ):
        super().__init__(config)
        self._persist_directory = persist_directory
        self._http_host = http_host
        self._http_port = http_port
        self._collection_metadata = collection_metadata or {
            "hnsw:space": "cosine"
        }
        self._client: Optional[chromadb.ClientAPI] = None
        self._collections: dict[str, Any] = {}
        self._lock = asyncio.Lock()

        if not HAS_CHROMA:
            raise VectorStoreError(
                "chromadb not installed. pip install chromadb"
            )

        self._init_client()

    def _init_client(self) -> None:
        if self._http_host:
            self._client = chromadb.HttpClient(
                host=self._http_host,
                port=self._http_port,
                settings=ChromaSettings(anonymized_telemetry=False),
            )
        else:
            self._client = chromadb.PersistentClient(
                path=self._persist_directory,
                settings=ChromaSettings(anonymized_telemetry=False),
            )

    async def _get_collection(self, name: str, create: bool = True) -> Any:
        if name in self._collections and self._collections[name] is not None:
            return self._collections[name]

        if self._client is None:
            raise VectorStoreError("Chroma client not initialized")

        embedding_fn = None
        if self.config.embedding_fn is not None:
            embedding_fn = _ChromaEmbeddingAdapter(self.config.embedding_fn)

        try:
            collection = self._client.get_collection(
                name=name, embedding_function=embedding_fn
            )
        except Exception:
            if not create:
                raise VectorStoreError(f"Collection '{name}' not found")
            collection = self._client.create_collection(
                name=name,
                embedding_function=embedding_fn,
                metadata=self._collection_metadata,
            )

        self._collections[name] = collection
        return collection

    async def create_collection(
        self,
        name: str,
        metadata: Optional[dict[str, Any]] = None,
        **kwargs: Any,
    ) -> None:
        if self._client is None:
            raise VectorStoreError("Chroma client not initialized")

        meta = metadata or self._collection_metadata
        embedding_fn = None
        if self.config.embedding_fn is not None:
            embedding_fn = _ChromaEmbeddingAdapter(self.config.embedding_fn)

        try:
            self._client.get_collection(name=name)
            self._log.info("Collection '%s' already exists", name)
        except Exception:
            self._client.create_collection(
                name=name,
                embedding_function=embedding_fn,
                metadata=meta,
            )
            self._log.info("Created collection '%s'", name)

        self._collections[name] = self._client.get_collection(
            name=name, embedding_function=embedding_fn
        )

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
        metadatas = (
            [p or {} for p in payloads]
            if payloads
            else [{} for _ in vectors]
        )

        col = await self._get_collection(collection)
        for attempt in range(self.config.max_retries):
            try:
                col.add(
                    embeddings=vectors,
                    ids=resolved_ids,
                    metadatas=metadatas,
                )
                return resolved_ids
            except Exception as e:
                if attempt == self.config.max_retries - 1:
                    raise VectorStoreError(
                        f"Chroma add failed after {self.config.max_retries} "
                        f"attempts: {e}"
                    )
                await asyncio.sleep(self.config.retry_delay * (attempt + 1))
        return resolved_ids

    async def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int = 10,
        filter: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        col = await self._get_collection(collection, create=False)
        where = None
        if filter:
            where = self._build_where_filter(filter)

        for attempt in range(self.config.max_retries):
            try:
                result = col.query(
                    query_embeddings=[query_vector],
                    n_results=top_k,
                    where=where,
                    include=["metadatas", "distances", "embeddings"],
                )
                break
            except Exception as e:
                if attempt == self.config.max_retries - 1:
                    raise VectorStoreError(
                        f"Chroma search failed: {e}"
                    )
                await asyncio.sleep(self.config.retry_delay * (attempt + 1))
        else:
            return []

        results_list: list[SearchResult] = []
        if result and result["ids"] and result["ids"][0]:
            for i, doc_id in enumerate(result["ids"][0]):
                score = (
                    result["distances"][0][i]
                    if result.get("distances")
                    else 0.0
                )
                payload = (
                    result["metadatas"][0][i]
                    if result.get("metadatas")
                    else {}
                )
                vector = (
                    result["embeddings"][0][i].tolist()
                    if result.get("embeddings") and result["embeddings"][0]
                    else None
                )
                results_list.append(
                    SearchResult(
                        id=doc_id,
                        score=1.0 - score,
                        vector=vector,
                        payload=payload,
                    )
                )
        return results_list

    def _build_where_filter(self, filter: dict[str, Any]) -> dict[str, Any]:
        where: dict[str, Any] = {}
        for key, value in filter.items():
            if isinstance(value, dict):
                chroma_op: dict[str, Any] = {}
                for op, val in value.items():
                    if op == "$gt":
                        chroma_op["$gt"] = val
                    elif op == "$gte":
                        chroma_op["$gte"] = val
                    elif op == "$lt":
                        chroma_op["$lt"] = val
                    elif op == "$lte":
                        chroma_op["$lte"] = val
                    elif op == "$ne":
                        chroma_op["$ne"] = val
                    elif op == "$in":
                        chroma_op["$in"] = val
                    elif op == "$nin":
                        chroma_op["$nin"] = val
                where[key] = chroma_op
            else:
                where[key] = str(value)
        return where

    async def delete(
        self,
        collection: str,
        ids: Optional[list[str]] = None,
        filter: Optional[dict[str, Any]] = None,
    ) -> None:
        col = await self._get_collection(collection, create=False)
        where = self._build_where_filter(filter) if filter else None

        if ids:
            if where:
                col.delete(ids=ids, where=where)
            else:
                col.delete(ids=ids)
        elif where:
            col.delete(where=where)
        else:
            raise VectorStoreError(
                "Must specify ids or filter for delete"
            )

    async def list_collections(self) -> list[str]:
        if self._client is None:
            raise VectorStoreError("Chroma client not initialized")
        collections = self._client.list_collections()
        return [c.name for c in collections]

    async def count(self, collection: str) -> int:
        col = await self._get_collection(collection, create=False)
        return col.count()

    async def delete_collection(self, name: str) -> None:
        if self._client is None:
            raise VectorStoreError("Chroma client not initialized")
        try:
            self._client.delete_collection(name=name)
        except Exception as e:
            raise VectorStoreError(
                f"Failed to delete collection '{name}': {e}"
            )
        self._collections.pop(name, None)
        self._log.info("Deleted collection '%s'", name)

    async def close(self) -> None:
        self._collections.clear()
        if self._client and not self._http_host:
            self._client = None
        self._log.debug("Chroma store closed")
