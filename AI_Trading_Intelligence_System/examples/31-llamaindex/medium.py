# AUTO-DOCUMENTATION: logical comments: examples/31-llamaindex/medium.py
# Purpose: A realistic LlamaIndex-style product slice: configurable chunking, a disk-persisted vector index, reranking, and generation.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import argparse
import hashlib
import json
import math
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional


# Purpose: Define the class `Config` and its public responsibility.
# Important: All knobs read from environment variables so the same code runs in dev and prod without edits.
@dataclass
class Config:
    index_path: str = field(default_factory=lambda: os.environ.get("RAG_INDEX_PATH", "rag_index.json"))
    dimension: int = int(os.environ.get("RAG_DIMENSION", "64"))
    chunk_size: int = int(os.environ.get("RAG_CHUNK_SIZE", "128"))
    chunk_overlap: int = int(os.environ.get("RAG_CHUNK_OVERLAP", "16"))
    top_k: int = int(os.environ.get("RAG_TOP_K", "3"))


# Purpose: Define the class `Embedder` and its public responsibility.
# Important: Hash-vector embedding is offline and deterministic; swap for a real model by replacing embed() only.
class Embedder:
    def __init__(self, dimension: int):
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
        return sum(x * y for x, y in zip(a, b)) if len(a) == len(b) else 0.0


# Purpose: Define the class `Chunker` and its public responsibility.
# Important: Recursive splitting keeps paragraphs together when they fit; overlap limits context loss.
class Chunker:
    def __init__(self, size: int, overlap: int):
        self.size = size
        self.overlap = overlap

    def split(self, text: str) -> List[str]:
        separators = ["\n\n", "\n", ". ", " "]
        return self._recursive(text, separators)

    def _recursive(self, text: str, seps: List[str]) -> List[str]:
        if len(text) <= self.size:
            return [text.strip()] if text.strip() else []
        sep = seps[0] if seps else " "
        rest = seps[1:]
        out: List[str] = []
        current = ""
        for part in text.split(sep):
            candidate = (current + sep + part) if current else part
            if len(candidate) > self.size:
                if current.strip():
                    out.append(current.strip())
                current = part
            else:
                current = candidate
        if current.strip():
            out.append(current.strip())
        if any(len(piece) > self.size for piece in out) and rest:
            expanded: List[str] = []
            for piece in out:
                expanded.extend(self._recursive(piece, rest))
            return expanded
        return out


# Purpose: Define the class `VectorIndex` and its public responsibility.
# Important: Owns the Nodes and persists them; load() makes ingestion durable across restarts.
class VectorIndex:
    def __init__(self, path: str, embedder: Embedder):
        self.path = path
        self.embedder = embedder
        self.nodes: List[Dict] = []
        self._seen: set = set()
        self.load()

    def insert(self, text: str, doc_id: str, chunk_index: int, metadata: Optional[Dict] = None) -> bool:
        key = f"{doc_id}:{chunk_index}"
        if key in self._seen:
            return False
        node = {
            "doc_id": doc_id,
            "chunk_index": chunk_index,
            "text": text,
            "metadata": metadata or {},
            "vector": self.embedder.embed(text),
        }
        self.nodes.append(node)
        self._seen.add(key)
        return True

    def search(self, question: str, top_k: int, filters: Optional[Dict] = None) -> List[Dict]:
        qv = self.embedder.embed(question)
        scored = []
        for n in self.nodes:
            meta = n["metadata"]
            if filters and not all(meta.get(k) == v for k, v in filters.items()):
                continue
            scored.append((Embedder.cosine(qv, n["vector"]), n))
        scored.sort(key=lambda pair: -pair[0])
        return [
            {"doc_id": n["doc_id"], "text": n["text"], "score": round(s, 4), "metadata": n["metadata"]}
            for s, n in scored[:top_k]
        ]

    def delete(self, doc_id: str) -> int:
        kept = [n for n in self.nodes if n["doc_id"] != doc_id]
        removed = len(self.nodes) - len(kept)
        self.nodes = kept
        self._seen = {f"{n['doc_id']}:{n['chunk_index']}" for n in kept}
        self.save()
        return removed

    def count(self) -> int:
        return len(self.nodes)

    def save(self) -> None:
        payload = [
            {k: n[k] for k in ("doc_id", "chunk_index", "text", "metadata")} for n in self.nodes
        ]
        Path(self.path).write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self) -> None:
        try:
            payload = json.loads(Path(self.path).read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        self.nodes = [{**n, "vector": self.embedder.embed(n["text"])} for n in payload]
        self._seen = {f"{n['doc_id']}:{n['chunk_index']}" for n in self.nodes}


# Purpose: Define the class `Reranker` and its public responsibility.
# Important: Small re-score pass that prefers longer, more complete chunks (poor-man's cross-encoder).
class Reranker:
    @staticmethod
    def rerank(question: str, hits: List[Dict], top_k: int) -> List[Dict]:
        for h in hits:
            h["rerank_score"] = h["score"] + min(len(h["text"]) / 1000.0, 0.1)
        hits.sort(key=lambda h: -h["rerank_score"])
        return hits[:top_k]


# Purpose: Define the class `Generator` and its public responsibility.
# Important: ResponseSynthesizer with a citation-style template; deterministic when no LLM is configured.
class Generator:
    def synthesize(self, question: str, hits: List[Dict]) -> Dict:
        context = "\n\n".join(f"[{i + 1}] {h['text']}" for i, h in enumerate(hits))
        answer = (
            f"Grounded answer for: {question}\n"
            f"Using {len(hits)} retrieved passages:\n{context}"
        )
        return {"answer": answer, "sources": [h["doc_id"] for h in hits]}


# Purpose: Define the class `Pipeline` and its public responsibility.
# Important: Public facade mirroring RAGPipeline.ingest/query; hides index + rerank + generate wiring.
class Pipeline:
    def __init__(self, config: Optional[Config] = None):
        self.config = config or Config()
        self.embedder = Embedder(self.config.dimension)
        self.chunker = Chunker(self.config.chunk_size, self.config.chunk_overlap)
        self.index = VectorIndex(self.config.index_path, self.embedder)
        self.reranker = Reranker()
        self.generator = Generator()

    def ingest(self, content: str, doc_id: str, metadata: Optional[Dict] = None) -> int:
        inserted = 0
        for i, chunk in enumerate(self.chunker.split(content)):
            if self.index.insert(chunk, doc_id, i, metadata):
                inserted += 1
        self.index.save()
        return inserted

    def query(self, question: str, top_k: Optional[int] = None) -> Dict:
        k = top_k or self.config.top_k
        hits = self.index.search(question, k * 2)
        if not hits:
            raise ValueError("no documents indexed; run 'ingest' first")
        hits = self.reranker.rerank(question, hits, k)
        return {**self.generator.synthesize(question, hits), "timestamp": datetime.now().isoformat()}


# Purpose: Define the function `_run_cli` and its public responsibility.
# Important: CLI entry point: `ingest` reads a file, `query` answers a question.
def _run_cli(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="LlamaIndex-style RAG pipeline (stdlib)")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest_p = sub.add_parser("ingest")
    ingest_p.add_argument("file", type=str, help="path to the document to ingest")
    ingest_p.add_argument("--doc-id", default="doc", help="stable identifier for the document")

    query_p = sub.add_parser("query")
    query_p.add_argument("question", type=str, help="question to answer")

    args = parser.parse_args(argv)
    pipeline = Pipeline()

    try:
        if args.command == "ingest":
            content = Path(args.file).read_text(encoding="utf-8")
            n = pipeline.ingest(content, args.doc_id)
            print(f"ingested {n} chunks from '{args.file}' (index now {pipeline.index.count()} nodes)")
            return 0
        result = pipeline.query(args.question)
        print(result["answer"])
        print("sources:", ", ".join(result["sources"]))
        return 0
    except (ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(_run_cli())
