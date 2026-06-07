import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Optional, Protocol, AsyncIterator

logger = logging.getLogger(__name__)


class VectorStoreError(Exception):
    pass


class EmbeddingFunction(Protocol):
    def __call__(self, texts: list[str]) -> list[list[float]]: ...


class AsyncEmbeddingFunction(Protocol):
    async def __call__(self, texts: list[str]) -> list[list[float]]: ...


@dataclass
class SearchResult:
    id: str
    score: float
    vector: Optional[list[float]] = None
    payload: dict[str, Any] = field(default_factory=dict)


@dataclass
class VectorStoreConfig:
    embedding_dim: int = 768
    embedding_fn: Optional[EmbeddingFunction] = None
    async_embedding_fn: Optional[AsyncEmbeddingFunction] = None
    batch_size: int = 64
    max_retries: int = 3
    retry_delay: float = 1.0
    timeout: float = 30.0


class VectorStore(ABC):

    def __init__(self, config: VectorStoreConfig):
        self.config = config
        self._log = logging.getLogger(f"{__name__}.{type(self).__name__}")

    @abstractmethod
    async def add(
        self,
        collection: str,
        vectors: list[list[float]],
        ids: Optional[list[str]] = None,
        payloads: Optional[list[dict[str, Any]]] = None,
    ) -> list[str]: ...

    async def add_texts(
        self,
        collection: str,
        texts: list[str],
        ids: Optional[list[str]] = None,
        payloads: Optional[list[dict[str, Any]]] = None,
    ) -> list[str]:
        if self.config.embedding_fn is None:
            raise VectorStoreError("embedding_fn not configured")
        vectors = self.config.embedding_fn(texts)
        return await self.add(collection, vectors, ids, payloads)

    @abstractmethod
    async def search(
        self,
        collection: str,
        query_vector: list[float],
        top_k: int = 10,
        filter: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]: ...

    async def search_text(
        self,
        collection: str,
        query: str,
        top_k: int = 10,
        filter: Optional[dict[str, Any]] = None,
    ) -> list[SearchResult]:
        if self.config.embedding_fn is None:
            raise VectorStoreError("embedding_fn not configured")
        vectors = self.config.embedding_fn([query])
        return await self.search(collection, vectors[0], top_k, filter)

    @abstractmethod
    async def delete(
        self,
        collection: str,
        ids: Optional[list[str]] = None,
        filter: Optional[dict[str, Any]] = None,
    ) -> None: ...

    @abstractmethod
    async def list_collections(self) -> list[str]: ...

    @abstractmethod
    async def create_collection(
        self, name: str, **kwargs: Any
    ) -> None: ...

    @abstractmethod
    async def delete_collection(self, name: str) -> None: ...

    @abstractmethod
    async def count(self, collection: str) -> int: ...

    async def add_batch(
        self,
        collection: str,
        vectors: list[list[float]],
        ids: Optional[list[str]] = None,
        payloads: Optional[list[dict[str, Any]]] = None,
    ) -> list[str]:
        all_ids: list[str] = []
        bs = self.config.batch_size
        for i in range(0, len(vectors), bs):
            batch_v = vectors[i : i + bs]
            batch_ids = ids[i : i + bs] if ids else None
            batch_p = payloads[i : i + bs] if payloads else None
            result = await self.add(collection, batch_v, batch_ids, batch_p)
            all_ids.extend(result)
        return all_ids

    async def add_texts_batch(
        self,
        collection: str,
        texts: list[str],
        ids: Optional[list[str]] = None,
        payloads: Optional[list[dict[str, Any]]] = None,
    ) -> list[str]:
        if self.config.embedding_fn is None:
            raise VectorStoreError("embedding_fn not configured")
        all_ids: list[str] = []
        bs = self.config.batch_size
        for i in range(0, len(texts), bs):
            batch_t = texts[i : i + bs]
            vectors = self.config.embedding_fn(batch_t)
            batch_ids = ids[i : i + bs] if ids else None
            batch_p = payloads[i : i + bs] if payloads else None
            result = await self.add(collection, vectors, batch_ids, batch_p)
            all_ids.extend(result)
        return all_ids

    async def search_batch(
        self,
        collection: str,
        query_vectors: list[list[float]],
        top_k: int = 10,
        filter: Optional[dict[str, Any]] = None,
    ) -> list[list[SearchResult]]:
        results: list[list[SearchResult]] = []
        for qv in query_vectors:
            results.append(await self.search(collection, qv, top_k, filter))
        return results

    async def __aenter__(self) -> "VectorStore":
        return self

    async def __aexit__(self, *args: Any) -> None:
        await self.close()

    async def close(self) -> None:
        pass
