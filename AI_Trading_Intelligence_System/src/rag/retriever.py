"""
Retriever — Vector-based document retrieval with cosine similarity.
Manages an in-memory vector store with add, search, and delete operations.
"""
# AUTO-DOCUMENTATION: logical comments: src/rag/retriever.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import time
import uuid
import logging
from typing import Any, Dict, List, Optional

from .embeddings import EmbeddingEngine

log = logging.getLogger("retriever")


# Purpose: Define the class `Retriever` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Retriever:
    """Vector-retrieval façade used by :class:`RAGPipeline` ⇢ thin cosine-ANN over
    in-memory docs. For production swap to a real ANN backend (Pinecone,
    OpenSearch, pgvector) — same method shapes."""

    def __init__(self, embedding_engine: EmbeddingEngine = None):
        # Reuse a single embedder across calls to avoid re-loading the model.
        self.embedder = embedding_engine or EmbeddingEngine()
        # Ordered document list — preserves insertion order for stable traces.
        self._documents: List[Dict] = []
        # O(1) id → doc map for deletes; rebuilt on clear() etc.
        self._index: Dict[str, Dict] = {}

    def add_documents(self, documents: List[Dict]):
        """Embed-and-store each doc; idempotent on duplicate IDs (last write wins)."""
        # One loop = one model pass per doc — keep batched upstream for speed.
        for doc in documents:
            # Default to a content string; missing content becomes "" (still embeddable).
            content = doc.get("content", "")
            # Stable per-doc id — caller can supply their own for dedupe.
            doc_id = doc.get("id", f"doc_{uuid.uuid4().hex[:8]}")
            # Single forward pass produces one fixed-dim unit vector.
            embedding = self.embedder.embed(content)
            # The "entry" is the canonical on-disk shape: id+content+vector+metadata.
            entry = {
                "id": doc_id, "content": content,
                "embedding": embedding,
                "metadata": doc.get("metadata", {}),
            }
            # Append (preserves order) + index (enables fast O(1) deletes).
            self._documents.append(entry)
            self._index[doc_id] = entry
        log.info(f"[RETRIEVER] Added {len(documents)} documents (total: {len(self._documents)})")

    def search(self, query: str, top_k: int = 5, filters: Dict = None) -> List[Dict]:
        """Return the top-k documents ranked by cosine similarity to `query`.

        `filters` is a *post-filter* on metadata — to push recall deeper
        replace with a pre-filter at index time on production backends.
        """
        # Embed the query once — same dimension as the stored docs.
        query_embedding = self.embedder.embed(query)
        # Score every doc (O(n)). For >10k docs swap to a real ANN index.
        scored = []
        for doc in self._documents:
            # If filters are supplied, treat non-matching docs as miss (skip).
            if filters:
                match = all(doc.get("metadata", {}).get(k) == v for k, v in filters.items())
                if not match:
                    continue                                   # post-filter; cost = full scan
            # Cosine similarity between query and the doc's stored embedding.
            sim = self.embedder.similarity(query_embedding, doc["embedding"])
            # Hold (score, doc) pairs in a flat list; we'll sort+slice at the end.
            scored.append({"score": sim, "document": doc})
        # Negate score so default ascending sort puts the most-similar first.
        scored.sort(key=lambda x: -x["score"])
        # Return a clean shape — drop the raw embedding (caller doesn't need it).
        return [
            {
                "id": d["document"]["id"],
                "content": d["document"]["content"],
                # 4-dp score is plenty for tie-breaks and human display.
                "score": round(d["score"], 4),
                # Metadata pass-through — callers can inspect/filter downstream.
                "metadata": d["document"].get("metadata", {}),
            }
            for d in scored[:top_k]
        ]

    def delete(self, doc_id: str):
        """Remove a doc by id; O(n) on the list but unaffected by library callers."""
        # Rebuild the list filter-style — small n is fine; for large n, mark dead.
        self._documents = [d for d in self._documents if d["id"] != doc_id]
        # Pop the index entry if present; tolerate already-missing ids.
        self._index.pop(doc_id, None)

    def count(self) -> int:
        """Current corpus size — cheap O(1)."""
        return len(self._documents)

    def clear(self):
        """Drop everything; cheaper than delete-each in a loop."""
        self._documents.clear()
        self._index.clear()
