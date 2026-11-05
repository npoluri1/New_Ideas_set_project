# AUTO-DOCUMENTATION: logical comments: examples/30-embeddings/medium.py
# Purpose: A realistic embeddings product slice — a configurable embedding
#          engine plus a persistent vector index that ingests documents, embeds
#          them, and answers top-k similarity queries with cosine scoring.
#          Pure Python stdlib; state persists to disk as JSON.
# Execution guide: imports first, EmbeddingEngine + VectorIndex declarations,
#          then the RetrievalService that wires ingest -> embed -> persist ->
#          search; main() runs the demo.
from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("vector_index")


# Purpose: Define the class `EmbeddingEngine` and its public responsibility.
# Important: Deterministic hashing embedder with configurable dimension and
#            n-gram width; TF-weighting (count of each n-gram bucket) preserves
#            frequency information that pure one-hot hashing would discard.
class EmbeddingEngine:
    def __init__(self, dimension: int = 64, ngram: int = 3):
        self.dimension = dimension
        self.ngram = ngram

    def embed(self, text: str) -> List[float]:
        vec = [0.0] * self.dimension
        text = text.lower()
        padded = "_" + text + "_"
        for i in range(max(len(padded) - self.ngram + 1, 0)):
            token = padded[i : i + self.ngram]
            digest = hashlib.md5(token.encode()).digest()
            bucket = int.from_bytes(digest[:4], "little") % self.dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[bucket] += sign
        return self._l2_normalize(vec)

    def _l2_normalize(self, vec: List[float]) -> List[float]:
        norm = math.sqrt(sum(x * x for x in vec))
        return [x / norm for x in vec] if norm else vec

    def similarity(self, a: List[float], b: List[float]) -> float:
        if len(a) != len(b):
            return 0.0
        return sum(x * y for x, y in zip(a, b))


# Purpose: Define the function `atomic_write_json` and its public responsibility.
# Important: Temp-file write + rename; retried because Windows AV/indexer locks
#            can briefly pin the target file, and a half-written index must
#            never be served.
def atomic_write_json(path: str, data: Any) -> None:
    tmp = path + ".tmp"
    for attempt in range(5):
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
            os.replace(tmp, path)
            return
        except OSError:
            if attempt == 4:
                raise
            time.sleep(0.02 * (2 ** attempt))


# Purpose: Define the class `VectorIndex` and its public responsibility.
# Important: Owns the in-memory store AND its JSON persistence. Saving on every
#            write is the simple, crash-consistent default for this scale;
#            bank-grade deployments would use a real ANN index (see advanced).
class VectorIndex:
    def __init__(self, engine: EmbeddingEngine, store_path: str = "./data/embed_medium/index.json"):
        self.engine = engine
        self.store_path = store_path
        Path(store_path).parent.mkdir(parents=True, exist_ok=True)
        self._docs: Dict[str, Dict[str, Any]] = self._load()

    def _load(self) -> Dict[str, Dict[str, Any]]:
        if Path(self.store_path).exists():
            try:
                with open(self.store_path, "r", encoding="utf-8") as fh:
                    return json.load(fh)
            except (OSError, json.JSONDecodeError) as exc:
                log.error("index unreadable, starting empty: %s", exc)
        return {}

    def upsert(self, doc_id: str, text: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        # Idempotent: re-ingesting the same id replaces, never duplicates.
        self._docs[doc_id] = {
            "text": text,
            "vector": self.engine.embed(text),
            "metadata": metadata or {},
            "updated_at": time.time(),
        }
        self._persist()

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        q_vec = self.engine.embed(query)
        scored = []
        for doc_id, doc in self._docs.items():
            score = self.engine.similarity(q_vec, doc["vector"])
            scored.append({"id": doc_id, "score": round(score, 4),
                           "metadata": doc["metadata"], "preview": doc["text"][:80]})
        scored.sort(key=lambda item: -item["score"])
        return scored[:top_k]

    def count(self) -> int:
        return len(self._docs)

    def _persist(self) -> None:
        atomic_write_json(self.store_path, self._docs)


# Purpose: Define the class `RetrievalService` and its public responsibility.
# Important: Application-level facade: validates inputs, delegates to the index,
#            and reports latency + index size for observability.
class RetrievalService:
    def __init__(self, index: VectorIndex):
        self.index = index

    def ingest(self, doc_id: str, text: str, metadata: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        if not doc_id or not text.strip():
            raise ValueError("doc_id and non-empty text are required")
        start = time.time()
        self.index.upsert(doc_id, text, metadata)
        return {"ingested": doc_id, "index_size": self.index.count(),
                "latency_ms": round((time.time() - start) * 1000, 2)}

    def query(self, question: str, top_k: int = 5) -> Dict[str, Any]:
        if not question.strip():
            raise ValueError("query cannot be empty")
        results = self.index.search(question, top_k)
        return {"question": question, "results": results, "index_size": self.index.count()}


def main() -> None:
    index = VectorIndex(EmbeddingEngine(dimension=64, ngram=3))
    service = RetrievalService(index)

    service.ingest("doc_rates", "The central bank kept the benchmark interest rate unchanged at 2.5 percent.", {"region": "sg"})
    service.ingest("doc_bonds", "Government bond yields rose sharply after the inflation data release.", {"region": "sg"})
    service.ingest("doc_fx", "The Singapore dollar traded higher against the US dollar on export demand.", {"region": "sg"})

    result = service.query("what happened to bond yields?", top_k=2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
