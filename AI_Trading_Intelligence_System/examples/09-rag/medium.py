# AUTO-DOCUMENTATION: logical comments: examples/09-rag/medium.py
# Purpose: Realistic RAG product slice: recursive chunking, hash embeddings,
#          persistent vector store, retrieve with metadata filtering, a
#          reranker that blends lexical and vector signals, and a generator
#          with direct and citation strategies — all configurable.
# Execution guide: config first, then chunker/embedder/store/reranker/generator
#                  classes, then RAGPipeline, then main().

import hashlib
import json
import math
import os
import random
from dataclasses import dataclass


# Purpose: Central configuration surfaced to the pipeline constructor.
@dataclass
class RAGConfig:
    chunk_size: int = 90
    chunk_overlap: int = 20
    dimension: int = 12
    top_k: int = 3
    store_path: str = "rag_store.json"
    min_relevance: float = 0.05


# Purpose: Splits text recursively on natural separators down to paragraph,
#          sentence, then whitespace — mirrors production recursive chunkers.
class RecursiveChunker:
    SEPARATORS = ["\n\n", "\n", ". ", " "]

    def __init__(self, size: int, overlap: int):
        self.size = size
        self.overlap = overlap

    def chunk(self, text: str, doc_id: str) -> list:
        pieces = self._split(text, self.SEPARATORS)
        return [
            {"id": f"{doc_id}:{i}", "content": p, "doc_id": doc_id}
            for i, p in enumerate(pieces)
        ]

    def _split(self, text: str, seps: list) -> list:
        if len(text) <= self.size:
            return [text.strip()] if text.strip() else []
        sep = seps[0]
        rest = seps[1:]
        parts = text.split(sep)
        chunks, current = [], ""
        for part in parts:
            candidate = current + sep + part if current else part
            if len(candidate) > self.size:
                if current:
                    # Oversized piece degrades to the next separator level.
                    if len(current) > self.size and rest:
                        chunks.extend(self._split(current, rest))
                    else:
                        chunks.append(current.strip())
                current = part
            else:
                current = candidate
        if current:
            chunks.append(current.strip())
        return chunks


# Purpose: Deterministic token-aware embedder (stand-in for a real model).
class HashEmbedder:
    def __init__(self, dimension: int):
        self.dimension = dimension

    def embed(self, text: str) -> list:
        seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:16], 16)
        rng = random.Random(seed)
        vec = [rng.gauss(0, 1) for _ in range(self.dimension)]
        for tok in text.lower().split():
            h = int(hashlib.sha256(tok.encode("utf-8")).hexdigest()[:16], 16)
            vec[h % self.dimension] += 0.2
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / norm for x in vec]


# Purpose: Persistent vector store with JSON checkpointing.
class VectorStore:
    def __init__(self, config: RAGConfig, embedder: HashEmbedder):
        self.config = config
        self.embedder = embedder
        self._chunks = []
        self._load()

    def add(self, chunks: list) -> int:
        for c in chunks:
            c["vector"] = self.embedder.embed(c["content"])
            self._chunks.append(c)
        self._persist()
        return len(chunks)

    def delete(self, doc_id: str) -> int:
        before = len(self._chunks)
        self._chunks = [c for c in self._chunks if c.get("doc_id") != doc_id]
        if len(self._chunks) != before:
            self._persist()
        return before - len(self._chunks)

    def retrieve(self, query: str, top_k: int, doc_id: str = None) -> list:
        q = self.embedder.embed(query)
        scored = []
        for c in self._chunks:
            if doc_id and c.get("doc_id") != doc_id:
                continue  # filter before scoring saves work
            score = sum(x * y for x, y in zip(q, c["vector"]))
            if score >= self.config.min_relevance:
                scored.append({"score": score, **c})
        scored.sort(key=lambda c: -c["score"])
        return scored[:top_k]

    def _persist(self) -> None:
        payload = [{"id": c["id"], "content": c["content"], "doc_id": c.get("doc_id", ""),
                    "vector": c["vector"]} for c in self._chunks]
        with open(self.config.store_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh)

    def _load(self) -> None:
        try:
            with open(self.config.store_path, "r", encoding="utf-8") as fh:
                self._chunks = json.load(fh)
        except (FileNotFoundError, json.JSONDecodeError):
            self._chunks = []


# Purpose: Second-pass reranker adding a lexical bonus on top of vector score.
# Important: vector recall + lexical precision is the standard hybrid blend.
class HybridReranker:
    def rerank(self, query: str, docs: list, top_k: int) -> list:
        query_terms = set(query.lower().split())
        for d in docs:
            overlap = len(query_terms & set(d["content"].lower().split()))
            d["rerank_score"] = d["score"] + 0.02 * overlap
        docs.sort(key=lambda d: -d["rerank_score"])
        return docs[:top_k]


# Purpose: Answer generator with a strategy switch (direct vs citation).
# Important: citations are structural — each claim is tied to a source id.
class Generator:
    def generate(self, query: str, docs: list, strategy: str = "citation") -> str:
        if strategy == "direct":
            return " ".join(d["content"] for d in docs)
        if strategy == "citation":
            return "\n".join(f"[{d['id']}] {d['content']}" for d in docs)
        raise ValueError(f"unknown strategy: {strategy}")


# Purpose: The RAG pipeline composing chunk -> embed -> retrieve -> rerank ->
#          generate; persists the knowledge base and tolerates empty stores.
class RAGPipeline:
    def __init__(self, config: RAGConfig = None):
        self.config = config or RAGConfig()
        self.chunker = RecursiveChunker(self.config.chunk_size, self.config.chunk_overlap)
        self.embedder = HashEmbedder(self.config.dimension)
        self.store = VectorStore(self.config, self.embedder)
        self.reranker = HybridReranker()
        self.generator = Generator()

    def ingest(self, text: str, doc_id: str) -> int:
        return self.store.add(self.chunker.chunk(text, doc_id))

    def query(self, question: str, strategy: str = "citation") -> dict:
        top = self.store.retrieve(question, self.config.top_k * 2)
        if not top:
            return {"answer": "No relevant context found.", "sources": []}
        reranked = self.reranker.rerank(question, top, self.config.top_k)
        return {
            "answer": self.generator.generate(question, reranked, strategy),
            "sources": [d["id"] for d in reranked],
        }


# Purpose: Entry point — ingest a knowledge base, query it with reranking.
def main() -> None:
    pipeline = RAGPipeline()
    kb = {
        "kb1": "Central banks target inflation. They adjust policy rates quarterly.",
        "kb2": "Derivatives pricing depends on volatility and time to expiry.",
        "kb3": "Liquidity risk arises when assets cannot be sold quickly.",
    }
    for doc_id, text in kb.items():
        pipeline.ingest(text, doc_id)
    result = pipeline.query("How do banks target inflation?")
    print(result["answer"])
    print("sources:", result["sources"])


if __name__ == "__main__":
    main()
