# AUTO-DOCUMENTATION: logical comments: examples/30-embeddings/simple.py
# Purpose: Demonstrate the core embeddings mechanism — text is tokenized into
#          character n-grams, hashed into a fixed-size dense vector (feature
#          hashing), normalized, and compared with cosine similarity.
#          Pure Python stdlib; no third-party imports.
# Execution guide: imports first, hashing/tokenizer declarations, then main()
#          builds a tiny corpus and retrieves nearest neighbours by similarity.
from __future__ import annotations

import hashlib
import math
from typing import Dict, List


# Purpose: Define the class `HashingEmbedder` and its public responsibility.
# Important: Mirrors real embedding models: deterministic token->dense-vector
#            mapping and L2 normalisation so cosine similarity is a pure dot
#            product. Feature hashing keeps dimensionality fixed regardless of
#            vocabulary size — the same trick production hashing vectorizers use.
class HashingEmbedder:
    def __init__(self, dimension: int = 32, ngram: int = 3):
        self.dimension = dimension
        self.ngram = ngram

    def embed(self, text: str) -> List[float]:
        text = text.lower()
        vec = [0.0] * self.dimension
        for ngram in self._ngrams(text):
            digest = hashlib.md5(ngram.encode()).digest()
            bucket = int.from_bytes(digest[:4], "little") % self.dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[bucket] += sign
        return self._normalize(vec)

    def _ngrams(self, text: str) -> List[str]:
        padded = "_" + text + "_"
        return [padded[i : i + self.ngram] for i in range(max(len(padded) - self.ngram + 1, 0))]

    def _normalize(self, vec: List[float]) -> List[float]:
        norm = math.sqrt(sum(x * x for x in vec))
        if norm == 0:
            return vec
        return [x / norm for x in vec]

    def similarity(self, a: List[float], b: List[float]) -> float:
        return sum(x * y for x, y in zip(a, b))


# Purpose: Define the function `top_k_neighbours` and its public responsibility.
# Important: Ranking by similarity score with stable ties on the original order.
def top_k_neighbours(query: str, corpus: Dict[str, str], embedder: HashingEmbedder, k: int) -> List[Dict[str, float]]:
    q_vec = embedder.embed(query)
    scored = [(doc_id, embedder.similarity(q_vec, embedder.embed(text))) for doc_id, text in corpus.items()]
    scored.sort(key=lambda item: (-item[1], item[0]))
    return [{"id": doc_id, "score": round(score, 4)} for doc_id, score in scored[:k]]


def main() -> None:
    embedder = HashingEmbedder()
    corpus = {
        "equities": "stocks shares equity market",
        "bonds": "fixed income government debt bond yield",
        "fx": "currency exchange rate forex foreign money",
        "rates": "interest rate monetary policy central bank",
    }
    for doc_id, text in corpus.items():
        vec = embedder.embed(text)
        print(f"{doc_id:8s} dim={len(vec)} norm={math.sqrt(sum(x*x for x in vec)):.2f}")

    print("nearest to 'bonds' in corpus:", top_k_neighbours("bonds", corpus, embedder, k=2))
    print("self-similarity check:", round(embedder.similarity(embedder.embed("bonds"), embedder.embed("bonds")), 4))


if __name__ == "__main__":
    main()
