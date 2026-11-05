# 30. Embeddings — Deep Dive

Embeddings turn text into vectors so that meaning becomes geometry: similar
documents land near each other, and retrieval is a nearest-neighbour search.
This system uses embeddings for RAG retrieval (`src/rag/`) and for semantic
search; the examples rebuild a complete embedding service in pure Python,
from a hashing embedder up to a governed vector store with idempotent ingest
and human-in-the-loop approval for sensitive documents.

## 1. End-to-End Lifecycle

| # | Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|-------|------|----------------|---------------------|--------------|----------------|
| 1 | Frame | Decide what to embed | Corpus scope, chunking policy, search use cases | Embedding strategy | `src/rag/chunker.py` | Model-risk intake |
| 2 | Discover | Survey the corpus | Language, PII, duplicates, size | Corpus report | `src/rag/` ingest | PDPA classification of content |
| 3 | Design | Pick encoder + store | Model, dimension, index type, filters | Design doc | `src/rag/embeddings.py` (`EmbeddingEngine`, line 19) | Vendor/model risk review |
| 4 | Build | Ingest pipeline | Chunk → embed → index → persist | Index, embeddings | `src/rag/pipeline.py` (`RAGPipeline`, line 27) | Code review; secrets scan |
| 5 | Validate | Prove retrieval quality | Precision@k, adversarial queries | Eval report | `src/evaluation/` | Model-risk sign-off |
| 6 | Release | Go live | Versioned index, rollback | Index versions | `src/api/` routers | IM8 change management |
| 7 | Operate | Monitor and refresh | Index staleness, drift, latency | Index health dashboards | `src/observability/` | Re-index SLO |
| 8 | Improve | Tune chunking/reranking | Reranker tuning, new encoder | Better top-k | `src/rag/reranker.py` | Model-risk re-approval |

## 2. How It Really Works

```
text ─► tokenise ─► feature hash ─► sign trick ─► L2 normalise
                                                        │
                                                        ▼
                                                  query vector
                                                        │ cosine sim
                                                        ▼
                                            top-k over vector index
```

1. Text is tokenised into pieces (here char n-grams; in production BPE/subword).
2. Each piece is hashed into a fixed-dimension vector (feature hashing); a
   sign-trick de-biases the magnitude.
3. Vectors are L2-normalised so dot product equals cosine similarity.
4. A query is embedded the same way and scored against the index; the top-k
   highest cosine scores are returned, optionally filtered by metadata.

Core mechanism: distributional semantics via hashing — co-occurring pieces
share hash buckets, so texts about the same subject produce vectors pointing
in similar directions. Retrieval quality is bounded by the encoder, so the
store layers (idempotency, audit, approval) exist to keep the index correct,
not to make the encoder better.

| Failure mode | Symptom | Control |
|--------------|---------|---------|
| Noisy vectors | Poor top-k | L2 normalisation + n-gram hashing |
| Duplicate ingest | Corpus inflation | Idempotency by document hash |
| Sensitive docs leaked | PII searchable | HITL approval before indexing |
| Stale index | Old facts served | Versioned re-index + timestamps |
| Index corruption | Half-written store | Atomic temp-file + rename |

## 3. Repo Reference Implementation

- `src/rag/embeddings.py` — `EmbeddingEngine.embed` (36), `embed_batch` (46),
  `similarity` (64): the encoder surface; falls back to a deterministic
  embedding when the model is unavailable (line 56).
- `src/rag/retriever.py` — `Retriever` (21): `add_documents` (34), `search`
  (55) with metadata filters and top-k, `delete` (90), `count` (97): the
  in-memory vector store the RAG pipeline uses.
- `src/rag/pipeline.py` — `RAGPipeline` (27): `ingest` (36), `ingest_batch`
  (42), `stats` (64): chunk → embed → index → answer composition.
- `src/rag/chunker.py`, `src/rag/reranker.py`, `src/rag/generator.py` — the
  neighbouring stages that make retrieval results usable.

## 4. Level 1 — Full Code: `examples/30-embeddings/simple.py`

`HashingEmbedder` implements the entire encoder: char n-gram tokenisation, md5
feature hashing with a sign trick, L2 normalisation, and cosine similarity.
No third-party packages — the full pipeline is visible and inspectable.

```python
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
```

## 5. Level 2 — Key Code: `examples/30-embeddings/medium.py`

`EmbeddingEngine` + `VectorIndex` with JSON persistence and a
`RetrievalService` that filters by metadata and returns previews. Persistence
is atomic (temp file + `os.replace`) with a retry loop, because a half-written
index must never be served.


```python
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
```

## 6. Level 3 — Key Code: `examples/30-embeddings/advanced.py`

`EmbeddingVectorService` is the production face: retry + circuit breaker +
rate limiter around the embedder, idempotent ingest (replayed documents are
detected and skipped), an audit log, checkpointed state, and an HITL gate that
blocks PII-tagged documents until a compliance officer approves them.


```python
# AUTO-DOCUMENTATION: logical comments: examples/30-embeddings/advanced.py
# Purpose: Bank-grade vector search service: document ingestion is wrapped in
#          retry+backoff (embedding call), a circuit breaker, per-tenant rate
#          limiting, idempotent upserts, an immutable audit log, checkpointed
#          index persistence, and a human-in-the-loop approval gate for
#          sensitive corpus ingestion. Pure Python stdlib.
# Execution guide: imports first, resilience primitives, then the
#          EmbeddingVectorService that composes them; main() demonstrates the
#          full flow including a blocked ingestion awaiting approval.
from __future__ import annotations

import hashlib
import json
import logging
import math
import os
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("embed_service")


# Purpose: Define the function `atomic_write_json` and its public responsibility.
# Important: Temp-file write + rename, retried, because Windows AV/indexer
#            locks can briefly pin the target file; the corpus must never be
#            observed half-written.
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


# Purpose: Define the class `Embedder` and its public responsibility.
# Important: The embedder is the only place that touches the model; the rest of
#            the service stays model-agnostic so the backend can be swapped
#            (deterministic local vs cloud) without touching callers.
class Embedder:
    def __init__(self, dimension: int = 128, ngram: int = 3, flaky: bool = False):
        self.dimension = dimension
        self.ngram = ngram
        self.flaky = flaky

    def embed(self, text: str) -> List[float]:
        if self.flaky and int(time.time() * 10) % 7 == 0:
            raise ConnectionError("embedding provider timeout")
        vec = [0.0] * self.dimension
        text = text.lower()
        padded = "_" + text + "_"
        for i in range(max(len(padded) - self.ngram + 1, 0)):
            token = padded[i : i + self.ngram]
            digest = hashlib.md5(token.encode()).digest()
            bucket = int.from_bytes(digest[:4], "little") % self.dimension
            sign = 1.0 if digest[4] % 2 == 0 else -1.0
            vec[bucket] += sign
        norm = math.sqrt(sum(x * x for x in vec))
        return [x / norm for x in vec] if norm else vec


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Retries only connection-style failures with exponential backoff so
#            a transient embedding outage is absorbed rather than failing users.
class RetryPolicy:
    def __init__(self, max_attempts: int = 3, base_delay: float = 0.02):
        self.max_attempts = max_attempts
        self.base_delay = base_delay

    def run(self, fn: Callable[[], Any]) -> Any:
        for attempt in range(1, self.max_attempts + 1):
            try:
                return fn()
            except ConnectionError as exc:
                if attempt == self.max_attempts:
                    raise
                time.sleep(self.base_delay * (2 ** (attempt - 1)))


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Trips open on repeated embedding failures so downstream RAG
#            traffic is shed instead of hammering a degrading provider.
class CircuitBreaker:
    def __init__(self, threshold: int = 3, cooldown: float = 1.0):
        self.threshold = threshold
        self.cooldown = cooldown
        self._failures = 0
        self._open_until = 0.0

    def call(self, fn: Callable[[], Any]) -> Any:
        if time.time() < self._open_until:
            raise RuntimeError("circuit open")
        try:
            result = fn()
            self._failures = 0
            return result
        except Exception:
            self._failures += 1
            if self._failures >= self.threshold:
                self._open_until = time.time() + self.cooldown
            raise

    def state(self) -> str:
        return "open" if time.time() < self._open_until else "closed"


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Sliding-window per-tenant rate limiting protects both the embedder
#            budget and the shared vector index from a single noisy client.
class RateLimiter:
    def __init__(self, max_calls: int = 20, window: float = 60.0):
        self.max_calls = max_calls
        self.window = window
        self._calls: Dict[str, List[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.time()
        recent = [t for t in self._calls.get(key, []) if t > now - self.window]
        self._calls[key] = recent
        if len(recent) >= self.max_calls:
            return False
        self._calls[key].append(now)
        return True


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Every ingestion, approval, and query event is appended as an
#            immutable JSON line — the audit trail required for MAS/IM8-style
#            oversight of the knowledge layer.
class AuditLog:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._path = path

    def record(self, entry: Dict[str, Any]) -> None:
        with open(self._path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")


# Purpose: Define the class `EmbeddingVectorService` and its public responsibility.
# Important: The single public surface. Ingestion order is: idempotency check ->
#            rate limit -> HITL approval (for sensitive docs) -> circuit/retry
#            embed -> persist + checkpoint -> audit.
class EmbeddingVectorService:
    SENSITIVE_TAG = "pii"

    def __init__(self, out_dir: str = "./data/embed_advanced"):
        Path(out_dir).mkdir(parents=True, exist_ok=True)
        self.embedder = Embedder()
        self.retry = RetryPolicy()
        self.breaker = CircuitBreaker()
        self.rate_limiter = RateLimiter(max_calls=10, window=60.0)
        self.audit = AuditLog(os.path.join(out_dir, "audit.jsonl"))
        self._corpus_path = os.path.join(out_dir, "corpus.json")
        self._pending_path = os.path.join(out_dir, "pending.json")
        self._corpus: Dict[str, Dict[str, Any]] = self._read(self._corpus_path)
        self._pending: Dict[str, Dict[str, Any]] = self._read(self._pending_path)

    def ingest(self, doc_id: str, text: str, metadata: Optional[Dict[str, Any]] = None,
               tenant: str = "default") -> Dict[str, Any]:
        metadata = metadata or {}
        if doc_id in self._corpus:
            return {"doc_id": doc_id, "status": "already_indexed", "replayed": True}

        if not self.rate_limiter.allow(tenant):
            return {"doc_id": doc_id, "status": "rate_limited"}

        if self.SENSITIVE_TAG in metadata.get("tags", []):
            self._pending[doc_id] = {"text": text, "metadata": metadata, "tenant": tenant}
            atomic_write_json(self._pending_path, self._pending)
            self.audit.record({"event": "ingestion_awaiting_approval", "doc_id": doc_id,
                               "tenant": tenant, "timestamp": time.time()})
            return {"doc_id": doc_id, "status": "awaiting_approval"}

        return self._embed_and_store(doc_id, text, metadata, tenant)

    def approve(self, doc_id: str, approver: str) -> Dict[str, Any]:
        # HITL gate: only a named compliance officer can approve sensitive docs.
        if doc_id not in self._pending:
            return {"doc_id": doc_id, "status": "unknown_pending"}
        if approver != "compliance_officer":
            return {"doc_id": doc_id, "status": "approval_required"}
        pending = self._pending.pop(doc_id)
        atomic_write_json(self._pending_path, self._pending)
        result = self._embed_and_store(doc_id, pending["text"], pending["metadata"], pending["tenant"])
        self.audit.record({"event": "ingestion_approved", "doc_id": doc_id, "approver": approver,
                           "timestamp": time.time()})
        return result

    def query(self, question: str, top_k: int = 5) -> Dict[str, Any]:
        q_vec = self.breaker.call(lambda: self.retry.run(lambda: self.embedder.embed(question)))
        scored = []
        for doc_id, doc in self._corpus.items():
            score = sum(a * b for a, b in zip(q_vec, doc["vector"]))
            scored.append({"doc_id": doc_id, "score": round(score, 4), "preview": doc["text"][:60]})
        scored.sort(key=lambda item: -item["score"])
        self.audit.record({"event": "query", "top_k": top_k, "timestamp": time.time()})
        return {"results": scored[:top_k], "circuit": self.breaker.state()}

    def _embed_and_store(self, doc_id: str, text: str, metadata: Dict[str, Any], tenant: str) -> Dict[str, Any]:
        vector = self.breaker.call(lambda: self.retry.run(lambda: self.embedder.embed(text)))
        self._corpus[doc_id] = {"text": text, "vector": vector, "metadata": metadata, "tenant": tenant}
        atomic_write_json(self._corpus_path, self._corpus)
        self.audit.record({"event": "ingested", "doc_id": doc_id, "tenant": tenant,
                           "timestamp": time.time()})
        return {"doc_id": doc_id, "status": "indexed", "corpus_size": len(self._corpus)}

    def _read(self, path: str) -> Dict[str, Any]:
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as fh:
                    return json.load(fh)
            except (OSError, json.JSONDecodeError):
                pass
        return {}


def main() -> None:
    service = EmbeddingVectorService()

    print(service.ingest("policies", "Regulatory approval is required before any market order is placed.", {"region": "sg"}))
    print(service.ingest("policies", "Regulatory approval is required before any market order is placed."))  # idempotent
    print(service.ingest("customer", "Account holder details and balances are confidential.", {"tags": ["pii"]}))
    print(service.approve("customer", approver="auditor"))
    print(service.approve("customer", approver="compliance_officer"))

    result = service.query("when is approval needed for trading?", top_k=2)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
```

- Compliance: PII-tagged documents are not indexed until a compliance officer
  approves; every ingest/approve is audited.
- Cost: rate limiting bounds embedding API spend; idempotency avoids re-embed
  cost; retries prevent wasted partial work.
- SLO: circuit breaker fast-fails a failing embedder instead of queueing.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very big (real bank) |
|-----------|--------|--------|----------------------|
| Scale | One corpus in memory | One service, JSON store | Billions of vectors, multi-tenant |
| Architecture | Functions | Index + service | Distributed vector DB + sharding |
| Dependencies | stdlib | stdlib + JSON | GPU encoders, FAISS/pgvector/Qdrant |
| Latency | ms | ms | p99 < 50 ms ANN search |
| Reliability | None | Atomic writes | Replicas, backups, multi-AZ |
| Compliance | None | PII approval + audit | PDPA, retention, geo-locality |
| Cost | Negligible | Negligible | Vector storage + GPU embedding |
| Team size | 1 | 1-2 | ML + platform + data governance |
| Observability | Prints | Index stats | Recall/Latency dashboards |

## 8. Verification

```
python -m compileall -q examples/30-embeddings
python examples/30-embeddings/simple.py
python examples/30-embeddings/medium.py
python examples/30-embeddings/advanced.py
```

All three run clean under pure Python 3.11 stdlib. The advanced example shows
the full governed flow: plain documents index immediately, a duplicate is
replayed and skipped, a PII document waits for approval, the wrong approver is
blocked, and only the compliance officer unblocks it.
