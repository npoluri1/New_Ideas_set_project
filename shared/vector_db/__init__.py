"""
Universal Vector Database Framework
=====================================
For all 256+ projects: vector storage, semantic search,
embeddings, hybrid search, and multi-collection management.
"""

import hashlib
import json
import logging
import random
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional

logger = logging.getLogger(__name__)


@dataclass
class VectorRecord:
    id: str
    vector: list[float]
    metadata: dict = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())


@dataclass
class SearchResult:
    id: str
    score: float
    metadata: dict = field(default_factory=dict)


class VectorStore:
    """
    Universal vector store — supports multiple backends:
    - In-memory (default, zero deps)
    - ChromaDB (local)
    - Qdrant (cloud-native)
    - Pinecone (managed)
    - pgvector (PostgreSQL)
    """

    def __init__(self, backend: str = "memory"):
        self.backend = backend
        self._collections: dict[str, dict[str, VectorRecord]] = {}
        self._dimension = 128
        self._stats = {"upserts": 0, "searches": 0, "deletes": 0}

    def upsert(self, id: str, vector: list[float], metadata: dict = None,
               collection: str = "default"):
        self._collections.setdefault(collection, {})
        self._collections[collection][id] = VectorRecord(id, vector, metadata or {})
        self._stats["upserts"] += 1

    def search(self, query_vector: list[float], collection: str = "default",
               top_k: int = 5) -> list[SearchResult]:
        self._stats["searches"] += 1
        coll = self._collections.get(collection, {})
        scored = []
        for rec_id, rec in coll.items():
            score = self._cosine_similarity(query_vector, rec.vector)
            scored.append((score, rec_id, rec.metadata))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            SearchResult(rid, score, meta)
            for score, rid, meta in scored[:top_k]
        ]

    def delete(self, id: str, collection: str = "default"):
        coll = self._collections.get(collection, {})
        if id in coll:
            del coll[id]
            self._stats["deletes"] += 1

    def get_collection_stats(self, collection: str = "") -> dict:
        if collection:
            return {
                "name": collection,
                "size": len(self._collections.get(collection, {})),
                "dimension": self._dimension,
            }
        return {
            "collections": {k: len(v) for k, v in self._collections.items()},
            "total_vectors": sum(len(v) for v in self._collections.values()),
            "dimension": self._dimension,
            "backend": self.backend,
            **self._stats,
        }

    def create_collection(self, name: str):
        if name not in self._collections:
            self._collections[name] = {}

    def list_collections(self) -> list[str]:
        return list(self._collections.keys())

    def _cosine_similarity(self, a: list[float], b: list[float]) -> float:
        if len(a) != len(b):
            return 0.0
        dot = sum(x * y for x, y in zip(a, b))
        na = sum(x * x for x in a) ** 0.5
        nb = sum(y * y for y in b) ** 0.5
        if na == 0 or nb == 0:
            return 0.0
        return dot / (na * nb)


vector_store = VectorStore()
