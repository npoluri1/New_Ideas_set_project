# AUTO-DOCUMENTATION: logical comments: examples/13-vectordb/medium.py
# Purpose: Realistic product slice of a VectorDB: configuration, a reusable
#          collection that persists to disk, idempotent upserts, filtering,
#          and a brute-force ANN search layer with pluggable embedder.
# Execution guide: imports/config first, then classes, main() wires them.

import hashlib
import json
import math
import os
import random
import time
from dataclasses import dataclass


# Purpose: Immutable store configuration read once at startup.
@dataclass(frozen=True)
class StoreConfig:
    dimension: int = 16
    top_k: int = 3
    persistence_path: str = "vectordb_collection.json"
    max_documents: int = 10_000


# Purpose: Hash-based deterministic embedder (stand-in for a real model).
# Important: dimensionality must match the persisted vectors; changing it
#            corrupts cosine comparisons, so the check below refuses it.
class HashEmbedder:
    def __init__(self, dimension: int):
        self.dimension = dimension

    # Purpose: Map text to a normalized pseudo-random unit vector.
    def embed(self, text: str) -> list:
        seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:16], 16)
        rng = random.Random(seed)
        vec = [rng.gauss(0, 1) for _ in range(self.dimension)]
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / norm for x in vec]


# Purpose: One persistent vector collection with add/search/delete/clear.
# Important: Every mutation immediately checkpoints to disk so a crash never
#            loses acknowledged writes (write-through semantics).
class VectorCollection:
    def __init__(self, config: StoreConfig, embedder: HashEmbedder):
        self.config = config
        self.embedder = embedder
        self._docs = []  # order preserved for stable ties
        self._load()  # restore any previously persisted state

    # Purpose: Insert or overwrite a document; duplicate id is idempotent.
    def upsert(self, doc_id: str, text: str, metadata: dict = None) -> None:
        if len(self._docs) >= self.config.max_documents and not any(
            d["id"] == doc_id for d in self._docs
        ):
            raise ValueError("collection at capacity")
        vector = self.embedder.embed(text)
        entry = {"id": doc_id, "text": text, "metadata": metadata or {}, "vector": vector}
        for i, d in enumerate(self._docs):
            if d["id"] == doc_id:
                self._docs[i] = entry  # replace in place keeps order
                break
        else:
            self._docs.append(entry)
        self._persist()

    # Purpose: Brute-force cosine ANN search with optional metadata filtering.
    def search(self, query: str, top_k: int = None, filters: dict = None) -> list:
        q = self.embedder.embed(query)
        k = top_k or self.config.top_k
        scored = []
        for d in self._docs:
            if filters and not all(d["metadata"].get(key) == val for key, val in filters.items()):
                continue  # post-filter; prod backends pre-filter at index time
            score = sum(x * y for x, y in zip(q, d["vector"]))
            scored.append((score, d))
        scored.sort(key=lambda t: -t[0])
        return [
            {"id": d["id"], "text": d["text"], "score": round(s, 4), "metadata": d["metadata"]}
            for s, d in scored[:k]
        ]

    # Purpose: Remove a document by id; missing ids are silently tolerated.
    def delete(self, doc_id: str) -> bool:
        before = len(self._docs)
        self._docs = [d for d in self._docs if d["id"] != doc_id]
        if len(self._docs) != before:
            self._persist()
            return True
        return False

    # Purpose: Drop the whole collection and persist the empty state.
    def clear(self) -> None:
        self._docs.clear()
        self._persist()

    def count(self) -> int:
        return len(self._docs)

    # Purpose: Write-through checkpoint: vectors persisted as-is, id order kept.
    # Important: Windows briefly locks freshly written files (AV scans), so the
    #            atomic rename retries a few times instead of crashing a writer.
    def _persist(self) -> None:
        payload = {"dimension": self.config.dimension, "docs": self._docs}
        tmp = self.config.persistence_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=1)
        for attempt in range(5):
            try:
                os.replace(tmp, self.config.persistence_path)
                return
            except PermissionError:
                time.sleep(0.02 * (attempt + 1))

    # Purpose: Restore state from disk, guarding against schema drift.
    def _load(self) -> None:
        try:
            with open(self.config.persistence_path, "r", encoding="utf-8") as fh:
                payload = json.load(fh)
        except FileNotFoundError:
            return
        if payload.get("dimension") != self.config.dimension:
            raise ValueError("persisted vectors have a different dimension")
        self._docs = payload.get("docs", [])


# Purpose: Entry point — persists, restarts, and answers a filtered query.
def main() -> None:
    config = StoreConfig()
    store = VectorCollection(config, HashEmbedder(config.dimension))
    store.upsert("q1", "GDP growth drives equity valuations", {"region": "US"})
    store.upsert("q2", "GDP data released quarterly", {"region": "US"})
    store.upsert("e1", "European bond yields rise", {"region": "EU"})

    # Simulate a service restart: same file, brand-new object instance.
    restarted = VectorCollection(config, HashEmbedder(config.dimension))
    print("restored_docs:", restarted.count())
    print("region_filtered:", restarted.search("gross domestic product", filters={"region": "US"}))


if __name__ == "__main__":
    t0 = time.time()
    main()
    print("elapsed_ms:", round((time.time() - t0) * 1000, 2))
