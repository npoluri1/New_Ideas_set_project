# AUTO-DOCUMENTATION: logical comments: examples/09-rag/simple.py
# Purpose: Minimal RAG loop demonstrating the core mechanism end-to-end:
#          chunk -> embed -> retrieve -> generate with a template LLM that
#          answers only from the retrieved context (grounded generation).
# Execution guide: imports first, then chunker/embedder/store/generator, then
#                  the main() pipeline that ties them together.

import hashlib
import math
import random
import re


# Purpose: Split a document into overlapping character chunks.
# Important: overlap keeps a sentence that straddles a boundary retrievable.
def chunk_text(text: str, size: int = 60, overlap: int = 15) -> list:
    chunks = []
    step = size - overlap
    for i in range(0, max(len(text), 1), step):
        piece = text[i:i + size].strip()
        if piece:
            chunks.append(piece)
    return chunks


# Purpose: Deterministic hash embedder for semantic-ish retrieval without deps.
class HashEmbedder:
    def embed(self, text: str, dimension: int = 8) -> list:
        seed = int(hashlib.md5(text.encode("utf-8")).hexdigest()[:8], 16)
        rng = random.Random(seed)
        vec = [rng.gauss(0, 1) for _ in range(dimension)]
        for tok in text.lower().split():
            h = int(hashlib.md5(tok.encode("utf-8")).hexdigest()[:8], 16)
            vec[h % dimension] += 0.25  # shared tokens pull vectors closer
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / norm for x in vec]

    def similarity(self, a: list, b: list) -> float:
        return sum(x * y for x, y in zip(a, b))


# Purpose: Brute-force store: insert chunk vectors, retrieve by top-k cosine.
class SimpleStore:
    def __init__(self, embedder: HashEmbedder):
        self.embedder = embedder
        self._chunks = []

    def add(self, doc_id: str, chunks: list) -> None:
        for i, text in enumerate(chunks):
            self._chunks.append({
                "id": f"{doc_id}:{i}", "text": text,
                "vector": self.embedder.embed(text),
            })

    def search(self, query: str, top_k: int = 2) -> list:
        q = self.embedder.embed(query)
        scored = [(self.embedder.similarity(q, c["vector"]), c) for c in self._chunks]
        scored.sort(key=lambda t: -t[0])
        return [{"id": c["id"], "text": c["text"], "score": round(s, 4)}
                for s, c in scored[:top_k]]


# Purpose: A template "LLM" that answers by quoting the retrieved context.
# Important: This stands in for a real generative model while keeping the
#            grounding contract visible: the answer never exceeds context.
class TemplateLLM:
    def generate(self, query: str, context: list) -> str:
        for chunk in context:
            sentence = re.split(r"(?<=[.!?])\s+", chunk["text"])
            for clause in sentence:
                if any(w in clause.lower() for w in query.lower().split()):
                    return f"Per source [{chunk['id']}]: {clause}"
        return f"Insufficient context to answer: {query}"


# Purpose: Entry point — ingest a corpus, ask a question, print grounded answer.
def main() -> None:
    corpus = {
        "kb1": "The bank sets interest rates. Capital reserves buffer losses.",
        "kb2": "Machine learning models forecast market volatility.",
    }
    store = SimpleStore(HashEmbedder())
    for doc_id, text in corpus.items():
        store.add(doc_id, chunk_text(text))

    query = "Who sets interest rates?"
    top = store.search(query, top_k=2)
    answer = TemplateLLM().generate(query, top)
    print("retrieved:", [t["id"] for t in top])
    print("answer:", answer)


if __name__ == "__main__":
    main()
