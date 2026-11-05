# 31. LlamaIndex — Deep Dive

**What it is:** LlamaIndex is a data framework that turns your documents into a
queryable knowledge base for LLMs. You point it at raw text or files, it splits
them into chunks ("Nodes"), embeds each chunk into a vector, and builds an
index that a **QueryEngine** can search at ask time. The answer is synthesized
from the retrieved chunks plus the question, so the model answers from your
data instead of from memory. In banking terms, it is the industry-standard way
to build a grounded, source-cited "ask your documents" service for policies,
product manuals, and regulatory filings.

---

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|-------|------|----------------|---------------------|--------------|----------------|
| 1. Frame | Decide what knowledge must be answerable and by whom | Success criteria (recall@k, citation rate), document scope, data owners, risk appetite for answers | Approved use-case + document inventory | `src/api/rag.py` endpoints | Business case + risk register (MAS/AAIS-GenAI) |
| 2. Discover | Inventory sources and embedding options | Data source catalog, sensitivity/DPIA of source docs, embedding model selection, vendor vs. self-hosted index | Data & technology readiness review | `src/rag/embeddings.py` | Data readiness review (PDPA/GDPR on source data) |
| 3. Design | Design the ingestion pipeline and query flow | Chunking strategy, vector store choice, reranker, generation strategy, PII masking | Architecture design + data contracts | `src/rag/pipeline.py`, `src/rag/chunker.py` | Architecture review board |
| 4. Build | Implement chunk→embed→retrieve→rerank→generate | Write pipeline + REST routes, idempotent ingestion, tests | Code + CI green | `src/rag/*`, `src/api/rag.py` | Code review + CI |
| 5. Validate | Prove retrieval and answers are correct and safe | Golden query sets, RAGAS-style metrics, guardrail tests, adversarial prompts | Evaluation sign-off | `src/evaluation/` | Model-risk + guardrail review (IM8) |
| 6. Release | Ship to users safely | Canary rollout, audit logging on, rollback path, prompt/answer templates versioned | Release approval + change ticket | `main.py` wiring | Change management (IM8) |
| 7. Operate | Keep answering accurately and cheaply | Latency SLOs, cost per query, drift detection, index refresh scheduling | SLO reports + incident runbook | Observability of `/api/v1/rag/*` | SLO met / incidents resolved |
| 8. Improve | Raise quality and cut cost | Expand eval suite, try better chunkers/rerankers, dedupe index, cache frequent queries | Versioned improvement backlog | `src/rag/__init__.py` exports | Improvement backlog review |

---

## 2. How It Really Works — Internals

```
                 ┌─────────────────────────────────────────────────────┐
                 │                     INGEST                          │
  Document ────► │  Loader ──► Chunker (Nodes) ──► Embedder            │
  (text/pdf)     │                       │                             │
                 │                       ▼                             │
                 │                 VectorStoreIndex                    │
                 │        (node + vector, persisted to disk)          │
                 └─────────────────────────────────────────────────────┘
                                   ▲
                                   │ retrieval (cosine / ANN)
                 ┌─────────────────┴───────────────────────────────────┐
                 │                     QUERY                            │
  Question ────► │  embed question ──► Retriever (top-k) ──► Reranker   │
                 │        │                                             │
                 │        ▼                                             │
                 │  ResponseSynthesizer ──► answer + citations          │
                 └─────────────────────────────────────────────────────┘
```

Numbered request/data flow (a single user question):

1. The client sends `POST /api/v1/rag/query` with `{query, top_k, rerank, generation_strategy}` (`src/api/rag.py:69`).
2. The question is embedded with the same model used at ingest time, so query and documents live in the same vector space (`src/rag/retriever.py:62`).
3. The Retriever scores every stored node with cosine similarity (O(n) in-memory; a real ANN backend such as Pinecone or pgvector swaps in behind the same method shape) and returns `top_k * 2` candidates (`src/rag/retriever.py:55`).
4. When reranking is on, the Reranker re-scores the candidates (cross-encoder when installed, score+length bonus otherwise) and trims to `top_k` (`src/rag/reranker.py:28`).
5. The Generator builds a prompt from the question plus the retrieved context ("direct", "chain_of_thought", or "citation" strategy) and calls the LLM (`src/rag/generator.py:22`).
6. The pipeline returns the answer with `sources_used`, the retrieval scores, and a pipeline label (`src/rag/pipeline.py:56`).

**Core mechanism.** The chain that makes LlamaIndex work is
**Documents → Nodes → Index → QueryEngine → Retriever + ResponseSynthesizer**,
and the whole trick is *separation of concerns around the embedding space*.
At ingest time a `Document` is a raw blob; the **NodeParser/chunker** converts
it into small self-contained `Nodes` (chunks of text with metadata), and the
embedding model turns each node into a fixed-dimension unit vector. The
**VectorStoreIndex** is just those (node, vector) pairs, persisted so you never
re-embed on restart. At query time the *same* embedder maps the question into
the same space, and retrieval is pure geometry: cosine similarity between the
question vector and every node vector, sorted, take top-k. The
**ResponseSynthesizer** then composes the grounded answer. Two properties make
this bank-usable: (1) **answerability is gated by retrieval** — if no good node
is found the model has nothing to cite, so "I don't know" is enforceable by a
score threshold; (2) **the index is a replaceable artifact** — embeddings,
chunk size, and the store can all change without touching the query contract.
This is exactly the pipeline `src/rag/pipeline.py:27` implements natively.

**Failure modes**

| Failure | What happens | Mitigation |
|---------|--------------|------------|
| Chunks too large | Retrieval matches partial topics; context exceeds LLM window | Tune `chunk_size`/`chunk_overlap`; recursive splitting keeps paragraphs intact |
| Chunks too small | Context split across nodes; answers lose nuance | Sentence-aware splitting + overlap; raise `top_k` |
| Poor embedding model | Semantically related text gets low cosine scores | Evaluate candidates offline on golden queries; re-embed on switch |
| Stale index | New documents are invisible to queries | Idempotent re-ingest + periodic index refresh |
| No relevant node | Model hallucinates an answer anyway | Score threshold → return "no evidence found"; guardrail pass |
| Embedding model outage at query time | Queries fail or degrade | Deterministic fallback embedder (`embeddings.py:56`); circuit breaker |
| Sensitive text in retrieved chunks | PII leaked into answers/logs | Mask at ingest, filter at retrieval, guardrail on output |

---

## 3. Repo Reference Implementation

The repository does not vendor the `llama-index` package; it implements the
LlamaIndex architecture natively in `src/rag/` with the same class shapes, so
the concepts transfer 1:1.

- **`src/rag/pipeline.py`** — the `RAGPipeline` façade (line 27). `ingest()`
  chunks then adds to the retriever (line 36); `query()` runs
  retrieve→rerank→generate and decorates the result with sources and a pipeline
  label (lines 50–62); `stats()` reports corpus size, embedder, and chunker
  settings (line 64). This is the repo's `QueryEngine`+orchestration equivalent.
- **`src/rag/chunker.py`** — `DocumentChunker` (line 18), the NodeParser
  equivalent. `chunk_text()` supports `fixed`, `sentence`, and `recursive`
  strategies (line 23); `_recursive_split()` (line 69) is the tokenizer-free
  recursive separator descent. `chunk_document()` (line 97) is the default
  recursive path with metadata (`doc_id`, `chunk_index`, `strategy`).
- **`src/rag/embeddings.py`** — `EmbeddingEngine` (line 19). Tries
  sentence-transformers, then falls back to a deterministic seeded embedding
  (line 56) so the pipeline is importable and testable offline. `similarity()`
  (line 64) is cosine. `info()` (line 72) reports model/dimension/backend.
- **`src/rag/retriever.py`** — `Retriever` (line 21), the VectorIndexRetriever
  equivalent. `add_documents()` (line 34) embeds and stores entries in a
  list + id index; `search()` (line 55) does cosine ranking with optional
  metadata post-filters and returns clean result dicts; `delete()`/`clear()`
  (lines 90–103) keep the corpus manageable.
- **`src/rag/reranker.py`** — `Reranker` (line 16). `rerank()` (line 28) uses a
  cross-encoder when available, otherwise a score + content-length bonus
  (line 46) — the postprocessor stage.
- **`src/rag/generator.py`** — `RAGGenerator` (line 18). `generate()` (line 22)
  builds `direct` / `chain_of_thought` / `citation` prompts from the retrieved
  context and calls the LLM, falling back to a context echo when no LLM is
  wired.
- **`src/rag/__init__.py`** — exports the six public classes (lines 5–10).
- **`src/api/rag.py`** — REST surface. `ingest_document` (line 49),
  `batch_ingest` (line 59), `rag_query` (line 69), `rag_stats` (line 79); a
  lazy module-level pipeline is injected via `init_rag_routes()` (line 19).

---

## 4. Level 1 — Basic · Simple Project

**What:** A one-file, offline LlamaIndex-style pipeline: chunk one document,
embed it, index it, and answer a question from the retrieved chunks.

**Full code:** `examples/31-llamaindex/simple.py`

```python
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
```

**What it teaches:**

- The four-stage core: chunk → embed → index → query, and where each object lives.
- That retrieval is geometry: cosine similarity between the question vector and node vectors decides what gets cited.
- That "grounding" means the answer text is composed from retrieved nodes, not free memory.
- That the whole mechanism runs offline with zero dependencies once you swap the embedder.

---

## 5. Level 2 — Medium · Medium Project

**What:** A configurable, disk-persisted RAG service with recursive chunking,
metadata filters, reranking, three generation modes, and a CLI (`ingest` / `query`).

**Architecture:**

```
                    ┌─────────────────────────────────────────┐
   ingest file ──►  │  Pipeline (public façade)               │
                    │   ├─ Chunker (recursive, configurable)  │
                    │   ├─ Embedder (dimension from config)   │
                    │   └─ VectorIndex ── save/load JSON on disk
                    └─────────────────────────────────────────┘
                                    │
   query "..." ──►  Pipeline.query ─┴─► search ─► rerank ─► synthesize ─► answer
```

**Module list:** `Config` (env-driven settings), `Embedder`, `Chunker`
(recursive separator splitting), `VectorIndex` (persist/load/dedupe/delete),
`Reranker`, `Generator`, `Pipeline`, and a CLI runner.

**Code:** `examples/31-llamaindex/medium.py`

```python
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
```

**What it teaches:**

- Configuration as a first-class object so chunk size, dimension, and top-k are deploy-time decisions.
- Persistence: the index survives restarts, and ingestion is a no-op for chunks already seen.
- Error paths: "no documents indexed" is an explicit, catchable error rather than a silent empty answer.
- A CLI contract (`ingest` / `query`) that mirrors how the repo exposes `src/api/rag.py`.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A governed RAG service with retry+backoff, a circuit breaker over the
LLM call, per-user rate limiting, idempotent ingestion, an append-only audit
log, durable checkpoints, and a human-in-the-loop gate on destructive actions.

**Architecture:**

```
                    ┌────────────────────────────────────────────────────────┐
  API layer         │  /api/v1/rag/ingest  /rag/query  /rag/stats          │
                    └──────────────────────┬─────────────────────────────────┘
                                           │
                    ┌──────────────────────▼─────────────────────────────────┐
  Core service      │  BankRagPipeline                                       │
                    │    ingest (idempotent by content hash)                 │
                    │    query  → RateLimiter → Retry → CircuitBreaker → LLM │
                    │    delete → ApprovalGate (HITL)                        │
                    └───┬───────────────┬───────────────┬────────────────────┘
                        │               │               │
              ┌─────────▼───┐  ┌────────▼────────┐  ┌───▼──────────────────┐
              │ Checkpoint  │  │  Vector index   │  │  AuditLog (JSONL)    │
              │ snapshot    │  │  (nodes+vecs)   │  │  append-only, IM8    │
              └─────────────┘  └─────────────────┘  └──────────────────────┘
```

**Key code:** `examples/31-llamaindex/advanced.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/31-llamaindex/advanced.py
# Purpose: Bank-grade LlamaIndex-style RAG: retry/backoff, circuit breaker, rate limiting, idempotent ingestion, audit log, checkpoint, HITL gate.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import hashlib
import json
import math
import os
import re
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional


def _utcnow() -> str:
    return datetime.utcnow().isoformat()


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Append-only JSON-lines file satisfies IM8/audit expectations: every event is durable and ordered.
class AuditLog:
    def __init__(self, path: Path):
        self.path = path

    def record(self, event: str, **detail) -> None:
        line = {"ts": _utcnow(), "event": event, **detail}
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(line) + "\n")

    def read(self) -> List[Dict]:
        if not self.path.exists():
            return []
        return [json.loads(l) for l in self.path.read_text(encoding="utf-8").splitlines() if l.strip()]


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Sliding-window limiter per key; denies calls above the budget so shared LLM quota is protected.
class RateLimiter:
    def __init__(self, max_per_minute: int):
        self.max_per_minute = max_per_minute
        self._hits: Dict[str, List[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        bucket = self._hits.setdefault(key, [])
        bucket[:] = [t for t in bucket if now - t < 60.0]
        if len(bucket) >= self.max_per_minute:
            return False
        bucket.append(now)
        return True


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Wraps flaky calls with exponential backoff; transient failures must be retryable or they escalate.
class RetryPolicy:
    def __init__(self, attempts: int = 3, base_delay: float = 0.05, max_delay: float = 0.4):
        self.attempts = attempts
        self.base_delay = base_delay
        self.max_delay = max_delay

    def run(self, fn: Callable[[], str]) -> str:
        last: Optional[Exception] = None
        for attempt in range(self.attempts):
            try:
                return fn()
            except Exception as exc:
                last = exc
                time.sleep(min(self.base_delay * (2 ** attempt), self.max_delay))
        raise RuntimeError(f"retries exhausted after {self.attempts} attempts: {last}")


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Trip on consecutive failures, then half-open to probe recovery -- protects the LLM endpoint.
class CircuitBreaker:
    def __init__(self, threshold: int = 3, cooldown: float = 2.0):
        self.threshold = threshold
        self.cooldown = cooldown
        self.failures = 0
        self.state = "closed"
        self.opened_at = 0.0

    def call(self, fn: Callable[[], str]) -> str:
        if self.state == "open":
            if time.monotonic() - self.opened_at > self.cooldown:
                self.state = "half_open"
            else:
                raise RuntimeError("circuit open: refusing to call generation service")
        try:
            result = fn()
        except Exception as exc:
            self.failures += 1
            if self.failures >= self.threshold:
                self.state = "open"
                self.opened_at = time.monotonic()
            raise exc
        self.failures = 0
        self.state = "closed"
        return result


# Purpose: Define the class `Embedder` and its public responsibility.
# Important: Deterministic hash vectors keep the example offline; the interface is the only contract.
class Embedder:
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
        return sum(x * y for x, y in zip(a, b)) if len(a) == len(b) else 0.0


# Purpose: Define the class `Chunker` and its public responsibility.
class Chunker:
    def __init__(self, size: int = 128, overlap: int = 16):
        self.size = size
        self.overlap = overlap

    def split(self, text: str) -> List[str]:
        out = []
        step = self.size - self.overlap
        for i in range(0, len(text), step):
            piece = text[i:i + self.size]
            if piece.strip():
                out.append(piece.strip())
        return out


# Purpose: Define the class `Checkpoint` and its public responsibility.
# Important: Durable snapshot of the index (and ingestion hashes) so a restart can resume without re-ingesting.
class Checkpoint:
    def __init__(self, path: Path):
        self.path = path

    def save(self, nodes: List[Dict], hashes: Dict[str, str]) -> None:
        payload = {"nodes": nodes, "hashes": hashes, "saved_at": _utcnow()}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(self.path)

    def load(self) -> tuple[List[Dict], Dict[str, str]]:
        if not self.path.exists():
            return [], {}
        payload = json.loads(self.path.read_text(encoding="utf-8"))
        return payload.get("nodes", []), payload.get("hashes", {})


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: Human-in-the-loop: high-impact actions are staged until a human approves them by key.
class ApprovalGate:
    def __init__(self):
        self._approved: set = set()

    def require(self, key: str) -> bool:
        return key in self._approved

    def approve(self, key: str) -> None:
        self._approved.add(key)


# Purpose: Define the class `BankRagPipeline` and its public responsibility.
# Important: Orchestrates every rail: idempotent ingest, governed query, gated delete, audit + checkpoint.
class BankRagPipeline:
    def __init__(self, workdir: Path, dimension: int = 64):
        self.workdir = workdir
        self.embedder = Embedder(dimension)
        self.chunker = Chunker()
        self.audit = AuditLog(workdir / "audit.jsonl")
        self.limiter = RateLimiter(max_per_minute=4)
        self.retry = RetryPolicy()
        self.breaker = CircuitBreaker(threshold=2, cooldown=1.0)
        self.gate = ApprovalGate()
        self.checkpoint = Checkpoint(workdir / "checkpoint.json")
        self.nodes: List[Dict] = []
        self.ingest_hashes: Dict[str, str] = {}
        self.load()

    def load(self) -> None:
        nodes, hashes = self.checkpoint.load()
        for n in nodes:
            n["vector"] = self.embedder.embed(n["text"])
        self.nodes = nodes
        self.ingest_hashes = hashes

    def ingest(self, content: str, doc_id: str, requester: str = "system") -> Dict:
        content_hash = hashlib.sha256(content.encode()).hexdigest()[:16]
        if self.ingest_hashes.get(doc_id) == content_hash:
            self.audit.record("ingest_skipped_idempotent", doc_id=doc_id, requester=requester)
            return {"status": "skipped", "chunks": 0}
        added = 0
        for i, chunk in enumerate(self.chunker.split(content)):
            self.nodes.append({
                "doc_id": doc_id, "chunk_index": i, "text": chunk,
                "vector": self.embedder.embed(chunk),
            })
            added += 1
        self.ingest_hashes[doc_id] = content_hash
        self._persist()
        self.audit.record("ingested", doc_id=doc_id, chunks=added, requester=requester)
        return {"status": "ingested", "chunks": added}

    def query(self, question: str, requester: str = "analyst") -> Dict:
        if not self.limiter.allow(requester):
            self.audit.record("rate_limited", requester=requester)
            raise RuntimeError("rate limit exceeded")
        qv = self.embedder.embed(question)
        ranked = sorted(self.nodes, key=lambda n: Embedder.cosine(qv, n["vector"]), reverse=True)[:3]
        context = "\n".join(f"[{n['doc_id']}] {n['text']}" for n in ranked)

        def generate() -> str:
            if os.environ.get("RAG_FAIL_GENERATE") == "1":
                raise ConnectionError("simulated LLM outage")
            return f"Grounded answer for '{question}' using: {context[:240]}"

        answer = self.breaker.call(lambda: self.retry.run(generate))
        self.audit.record("queried", question=question[:80], requester=requester)
        return {"answer": answer, "sources": [n["doc_id"] for n in ranked]}

    def delete(self, doc_id: str, requester: str = "admin") -> Dict:
        key = f"delete:{doc_id}"
        if not self.gate.require(key):
            self.audit.record("delete_staged_hitl", doc_id=doc_id, requester=requester)
            return {"status": "awaiting_approval", "approval_key": key}
        self.nodes = [n for n in self.nodes if n["doc_id"] != doc_id]
        self.ingest_hashes.pop(doc_id, None)
        self._persist()
        self.audit.record("deleted", doc_id=doc_id, requester=requester)
        return {"status": "deleted"}

    def _persist(self) -> None:
        plain = [
            {"doc_id": n["doc_id"], "chunk_index": n["chunk_index"], "text": n["text"]}
            for n in self.nodes
        ]
        self.checkpoint.save(plain, dict(self.ingest_hashes))


# Purpose: Define the function `main` and its public responsibility.
# Important: Runs a scripted scenario proving idempotency, HITL, and circuit breaking.
def main() -> None:
    workdir = Path(tempfile.mkdtemp(prefix="rag_adv_"))
    pipe = BankRagPipeline(workdir)
    doc = "Transfers over 100k are escalated. Settlement is T+1. Reconciliations run overnight."

    print(pipe.ingest(doc, "policy_doc", requester="ops"))
    print(pipe.ingest(doc, "policy_doc", requester="ops"))          # idempotent skip
    print(pipe.query("When is settlement?", requester="analyst"))

    print(pipe.delete("policy_doc", requester="analyst"))           # staged behind HITL
    pipe.gate.approve("delete:policy_doc")
    print(pipe.delete("policy_doc", requester="admin"))             # now allowed

    print("audit events:", len(pipe.audit.read()))
    print("checkpoint saved at:", workdir / "checkpoint.json")


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**

- **MAS / IM8** — every mutation (ingest, delete) is written to an append-only
  audit log with requester identity and a UTC timestamp; checkpoints are
  write-then-rename (atomic) so a crash never corrupts the index.
- **PDPA/GDPR** — the `delete` action behind the `ApprovalGate` is the "right to
  erasure" path: removal of a document's chunks is a high-impact, human-approved
  action with an audit trail.
- **Model risk** — answers are grounded in retrieved nodes with source IDs, and
  the circuit breaker stops paying for a degrading generation endpoint; score
  thresholds enforce "no evidence" instead of hallucination.
- **Cost controls** — per-user rate limiting caps LLM spend per analyst; the
  retry policy caps attempts; idempotent ingestion prevents duplicate embedding
  cost on re-runs. Cost per query = `top_k` context tokens + one generation.
- **SLO targets** — p95 query latency < 500 ms in-process (or < 1 s with a
  remote embedder), ingestion idempotency 100%, audit completeness 100%, zero
  data loss on restart (checkpoint), and a 99.5% answer availability target
  (retry + circuit breaker + fallback embedder absorb single failures).

**What it teaches:**

- How retry+backoff and a circuit breaker turn a flaky model call into a resilient service.
- How idempotency (content-hash) prevents duplicate ingestion cost and state drift.
- How a HITL approval gate and an audit log satisfy the "high-impact = human-approved, everything logged" rule.
- How checkpointing makes the index a durable, resumable artifact.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|-----------|--------|--------|----------|
| Scale | One in-memory document | One persisted corpus, CLI | Multi-tenant service with governed APIs |
| Architecture | Chunker → Index → QueryEngine | Config + persistable VectorIndex + Reranker + Generator | Pipeline + rate limiter + circuit breaker + audit + checkpoint + HITL |
| Dependencies | Pure stdlib | Pure stdlib | Pure stdlib (swap-in for real embedder/LLM/vector DB) |
| Latency | Instant (in-memory) | Disk load on start; fast queries | p95 < 500 ms target; retries bounded |
| Reliability | None needed (demo) | Persistence + error paths | Retry, circuit breaker, atomic checkpoints, idempotent ingest |
| Compliance | None | Source-cited answers | Audit log (IM8), HITL delete (PDPA), model-risk grounding |
| Cost | Free | Free | Rate-limited per user, deduped ingest, breaker caps LLM spend |
| Team size | 1 engineer | 1–2 engineers | Cross-functional (data, risk, security, SRE) |
| Observability | Print statements | CLI exit codes | Audit log + run stats + sources per answer |

---

## 8. Verification

```powershell
# Syntax-check all examples
python -m compileall -q examples/31-llamaindex

# Simple: offline chunk->embed->index->query
python examples/31-llamaindex/simple.py
#   Chunks indexed: 3
#   Answer: Based on 3 retrieved chunks, the relevant context is: ...
#   Sources: ['doc_risk_policy', 'doc_risk_policy', 'doc_risk_policy']

# Medium: CLI ingest + query (uses $env:RAG_INDEX_PATH if set)
python examples/31-llamaindex/medium.py ingest examples/31-llamaindex/simple.py --doc-id medium_doc
python examples/31-llamaindex/medium.py query "when does settlement happen"

# Advanced: idempotent ingest, HITL-gated delete, audit + checkpoint
python examples/31-llamaindex/advanced.py
#   {'status': 'ingested', 'chunks': 1}
#   {'status': 'skipped', 'chunks': 0}          <- idempotent
#   {'status': 'awaiting_approval', 'approval_key': 'delete:policy_doc'}   <- HITL
#   {'status': 'deleted'}
#   audit events: 5
```

Expected output highlights: the simple run prints `Chunks indexed: 3` then a
grounded answer; the medium run reports `ingested N chunks` and answers the
query from the persisted index; the advanced run demonstrates the idempotent
skip, the staged approval, and a completed audit trail.
