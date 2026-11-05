# AUTO-DOCUMENTATION: logical comments: examples/31-llamaindex/simple.py
# Purpose: Demonstrate the LlamaIndex core mechanism -- Documents -> Nodes -> VectorStoreIndex -> QueryEngine -- in pure stdlib.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import hashlib
import math
import re
from typing import Dict, List


# Purpose: Define the class `TokenEmbedder` and its public responsibility.
# Important: Deterministic hashed token vectors stand in for a real embedding model, so the example runs offline.
class TokenEmbedder:
    def __init__(self, dimension: int = 64):
        self.dimension = dimension

    def embed(self, text: str) -> List[float]:
        vec = [0.0] * self.dimension
        for token in re.findall(r"[a-z0-9']+", text.lower()):
            idx = int(hashlib.md5(token.encode()).hexdigest()[:8], 16) % self.dimension
            vec[idx] += 1.0
        norm = math.sqrt(sum(x * x for x in vec))
        return [x / norm for x in vec] if norm else vec

    @staticmethod
    def cosine(a: List[float], b: List[float]) -> float:
        if len(a) != len(b):
            return 0.0
        return sum(x * y for x, y in zip(a, b))


# Purpose: Define the class `Chunker` and its public responsibility.
# Important: Mirrors LlamaIndex's SentenceSplitter; overlap preserves context across chunk boundaries.
class Chunker:
    def __init__(self, size: int = 96, overlap: int = 16):
        self.size = size
        self.overlap = overlap

    def split(self, text: str) -> List[str]:
        chunks = []
        step = self.size - self.overlap
        for i in range(0, len(text), step):
            piece = text[i:i + self.size]
            if piece.strip():
                chunks.append(piece.strip())
        return chunks


# Purpose: Define the class `VectorIndex` and its public responsibility.
# Important: The in-memory store of Nodes (chunks) plus their vectors -- LlamaIndex's VectorStoreIndex.
class VectorIndex:
    def __init__(self, embedder: TokenEmbedder):
        self.embedder = embedder
        self.nodes: List[Dict] = []

    def insert(self, text: str, doc_id: str, chunk_index: int) -> None:
        node = {
            "doc_id": doc_id,
            "chunk_index": chunk_index,
            "text": text,
            "vector": self.embedder.embed(text),
        }
        self.nodes.append(node)

    def query(self, question: str, top_k: int = 3) -> List[Dict]:
        qv = self.embedder.embed(question)
        scored = sorted(
            (TokenEmbedder.cosine(qv, n["vector"]), n) for n in self.nodes
        )
        return [
            {"doc_id": n["doc_id"], "text": n["text"], "score": round(s, 4)}
            for s, n in scored[-top_k:][::-1]
        ]


# Purpose: Define the class `QueryEngine` and its public responsibility.
# Important: ResponseSynthesizer: stitches retrieved Nodes into a grounded answer.
class QueryEngine:
    def __init__(self, index: VectorIndex):
        self.index = index

    def ask(self, question: str, top_k: int = 3) -> Dict:
        hits = self.index.query(question, top_k)
        context = "\n\n".join(f"[{h['doc_id']}] {h['text']}" for h in hits)
        return {
            "answer": f"Based on {len(hits)} retrieved chunks, the relevant context is:\n{context}",
            "sources": [h["doc_id"] for h in hits],
            "scores": [h["score"] for h in hits],
        }


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point: ingest one document, then run a query end to end.
def main() -> None:
    document = (
        "The bank values risk controls above speed. Every large transfer is checked "
        "against fraud models before release. Settlement happens T+1 through the clearing "
        "house, and reconciliations run overnight."
    )
    embedder = TokenEmbedder()
    chunker = Chunker()
    index = VectorIndex(embedder)

    for i, chunk in enumerate(chunker.split(document)):
        index.insert(chunk, doc_id="doc_risk_policy", chunk_index=i)

    engine = QueryEngine(index)
    result = engine.ask("When does settlement happen?")
    print("Chunks indexed:", len(index.nodes))
    print("Answer:", result["answer"])
    print("Sources:", result["sources"])


if __name__ == "__main__":
    main()
