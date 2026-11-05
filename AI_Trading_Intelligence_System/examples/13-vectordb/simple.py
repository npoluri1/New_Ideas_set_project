# AUTO-DOCUMENTATION: logical comments: examples/13-vectordb/simple.py
# Purpose: Minimal cosine-ANN vector store demonstrating the core VectorDB
#          mechanism: embed text into unit vectors, insert into a list, then
#          answer queries by brute-force cosine similarity with top-k ranking.
# Execution guide: imports first, then classes, then the main() entry point.

import hashlib
import math
import random


# Purpose: Deterministic hash-based embedder so every run reproduces the same
#          vectors without any ML dependencies.
# Important: Dimension is fixed at construction; changing it invalidates stored
#            vectors (mirrors "model lock" in production vector stores).
class TinyEmbedder:
    def __init__(self, dimension: int = 8):
        self.dimension = dimension

    # Purpose: Map any text to a fixed-dimension, roughly normalized vector.
    # Important: seed by token hash so similar token sets land near each other.
    def embed(self, text: str) -> list:
        tokens = text.lower().split()
        seed = int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16)
        rng = random.Random(seed)
        vec = [rng.gauss(0, 1) for _ in range(self.dimension)]
        for tok in tokens:  # common tokens push the vector toward each other
            h = int(hashlib.md5(tok.encode("utf-8")).hexdigest()[:8], 16)
            idx = h % self.dimension
            vec[idx] += 0.25
        norm = math.sqrt(sum(x * x for x in vec))
        return [x / norm for x in vec]

    # Purpose: Cosine similarity of two unit vectors.
    # Important: normalized inputs -> plain dot product is enough.
    def similarity(self, a: list, b: list) -> float:
        return sum(x * y for x, y in zip(a, b))


# Purpose: A brute-force ANN store: insert vectors, scan everything on search.
# Important: O(n) per query is fine at toy scale; real stores use HNSW/IPQ.
class CosineANN:
    def __init__(self, embedder: TinyEmbedder):
        self.embedder = embedder
        self._docs = []  # each entry: {id, text, vector}

    # Purpose: Insert or overwrite a document by id (last write wins).
    def insert(self, doc_id: str, text: str) -> None:
        vector = self.embedder.embed(text)
        for entry in self._docs:
            if entry["id"] == doc_id:
                entry.update(text=text, vector=vector)
                return
        self._docs.append({"id": doc_id, "text": text, "vector": vector})

    # Purpose: Return the top-k closest documents ranked by cosine similarity.
    def search(self, query: str, top_k: int = 2) -> list:
        q = self.embedder.embed(query)
        scored = [(self.embedder.similarity(q, d["vector"]), d) for d in self._docs]
        scored.sort(key=lambda t: -t[0])
        return [
            {"id": d["id"], "text": d["text"], "score": round(s, 4)}
            for s, d in scored[:top_k]
        ]


# Purpose: Entry point — inserts a small corpus and answers a query.
def main() -> None:
    store = CosineANN(TinyEmbedder(dimension=8))
    store.insert("d1", "Monetary policy affects bond prices")
    store.insert("d2", "Central banks set interest rates")
    store.insert("d3", "Equities carry market risk")
    for hit in store.search("interest rate policy", top_k=2):
        print(hit)


if __name__ == "__main__":
    main()
