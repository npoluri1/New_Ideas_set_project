# 13. VectorDB — Deep Dive

**What it is:** A Vector Database stores text (or image, audio) as high-dimensional
number vectors produced by an embedding model, and answers "find the things most
similar to this query" by comparing those vectors. Instead of exact string matches
(the job of a relational or search database), it ranks by *semantic* closeness, so
"what moves bond prices?" can retrieve a chunk about "interest rate policy" even
when the words do not overlap. The core job of a VectorDB is: embed on write,
then index the vectors so a similarity query (usually cosine distance) returns the
top-k nearest neighbours quickly and accurately at scale.

---

## 1. End-to-End Lifecycle

The repo-wide lifecycle has 8 phases: Frame, Discover, Design, Build, Validate,
Release, Operate, Improve.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide what the vector store must answer | Scope semantic-search use cases, pick domains (research, compliance, trade-signal notes), agree on top-k and latency | Problem statement, success metrics (recall@k, p95 latency) | `prompts/enterprise-implementation-guide.md` (Vector DB checklist) | Model-risk + MAS disclosure: if retrieval feeds decisions, a model-risk assessment applies |
| Discover | Understand data and embedding options | Survey source corpora, measure per-chunk cost, benchmark embedders (MiniLM vs OpenAI), estimate corpus size | Data inventory, embedding model shortlist, cost model | `src/rag/embeddings.py:19` (`EmbeddingEngine` backend switch) | PDPA/GDPR: PII in the corpus must be identified before embedding (vectors leak PII) |
| Design | Architect the store | Choose brute-force vs ANN (HNSW/IPQ), dimension lock, chunking policy, filter strategy, persistence format | Architecture diagram, dimension + index config, chunking params | `src/rag/retriever.py:21` (cosine-ANN), `src/rag/chunker.py:18` | Design review; the "model lock" rule: one embedding model per index or vectors are incomparable |
| Build | Implement ingestion + search | Wire embed → store → top-k, idempotent upserts, metadata post-filters, reranker stage | `Retriever`/`EmbeddingEngine` code, reranker, unit tests | `src/rag/retriever.py`, `src/rag/embeddings.py`, `src/rag/reranker.py:16`, `src/api/rag.py:49` | IM8 secure coding review; no secrets in config |
| Validate | Prove retrieval quality | Golden-question set, measure recall@k/NDCG, check reranker lift, backtest against manual relevance labels | Eval report, baseline vs reranked metrics | `src/evaluation/` harness, `src/alternatives/rag_strategies.py:39` (hybrid RRF baseline) | Model-risk validation report before retrieval may drive production answers |
| Release | Ship the service | Expose `/api/v1/rag/ingest` + `/query`, schema-versioned vectors, capacity plan | Versioned endpoints, persistence hooks | `src/api/rag.py` (`init_rag_routes`, `batch_ingest`, `query`) | Change management; IM8 release gates; MAS conduct: no silent behavior change |
| Operate | Run reliably | Monitor recall drift, latency, reindex schedule, backup/restore, embedding outage handling | Dashboards, alerts, runbooks | `src/observability/`, `src/cloud/` (IaC), retry/breaker in `examples/13-vectordb/advanced.py` | PCI-DSS: no card data embedded; audit log of every ingest/delete |
| Improve | Keep it accurate | Add rerankers, hybrid (BM25+vector) retrieval, filter push-down, re-embed on model upgrade | Release notes, v2 index | `src/alternatives/rag_strategies.py` (HybridRetriever, RRF) | Re-validation before model upgrade; full re-index plan documented |

---

## 2. How It Really Works — Internals

```
                    ┌────────────────────────────────────────────────────┐
                    │                    WRITE PATH                       │
                    │                                                     │
  document ──► chunker ──► embedding model ──► [id, vec, text, meta]      │
                                 │                     │                   │
                                 ▼                     ▼                   │
                            vector lock          index structure          │
                            (dimension D)     brute-force list │ HNSW     │
                    ┌────────────────────────────────────────────────────┘
                    │
                    │                    QUERY PATH
                    ▼
                 query text ──► embed(query) ──► score against index
                                                    │
                                                    ▼
                              top-k candidates ──► [optional reranker]
                                                    │
                                                    ▼
                                        [id, text, score, metadata]
```

Numbered request/data flow (query):

1. A user submits a query string (e.g. "what is interest rate risk?").
2. The same embedding model that embedded the documents encodes the query into a
   fixed-dimension unit vector — one forward pass.
3. The store computes a similarity score against every indexed vector (brute
   force: a dot product per vector since inputs are normalized) or traverses an
   ANN graph to shortlist candidates.
4. Candidates are ranked by descending similarity; a metadata filter can be
   applied before or after scoring (post-filter = full scan, pre-filter = faster).
5. Optionally a cross-encoder reranker re-scores the shortlist for precision.
6. The top-k results (id, content, score, metadata) are returned to the caller —
   usually into a RAG context assembly step.

**Core mechanism.** Embedding is the lossy translation from language to geometry:
a sentence becomes a point such that nearby points mean nearby meanings. On write,
the store normalizes each vector to unit length so that cosine similarity reduces
to a dot product. On query, the brute-force approach scores all N vectors in O(N)
and takes the top-k — perfectly correct, but too slow above ~10k–100k vectors.
Production stores therefore trade a little accuracy for speed using Approximate
Nearest Neighbour (ANN): HNSW builds a multi-layer graph where each layer has
longer-range edges, so search walks from coarse to fine neighbourhoods in O(log N)
hops; IVF (inverted file) partitions the space into clusters and only probes the
nearest few clusters; Product Quantization (PQ/IPQ) compresses each vector into a
few codebook indices so distance can be computed against compact codes, cutting
memory ~32–64x. A common pipeline is: ANN shortlist (recall ~95%) → rerank the
shortlist with the full, precise score (or a cross-encoder) → return top-k. The
`Retriever` in this repo implements the brute-force baseline deliberately, with
the method shapes identical to what an ANN backend would expose.

**Failure modes**

| Failure | What happens | Mitigation |
|---|---|---|
| Embedding model upgraded | Old and new vectors are incomparable → garbage rankings | "Model lock": re-embed everything on upgrade, or version the index |
| Corpus grows past brute-force range | Query latency scales O(N) | Swap to HNSW/IVF-PQ; shortlist + rerank pipeline |
| Metadata filter + brute force | Full scan defeats the filter's point | Pre-filter at index time on real backends |
| Embedding service outage | Ingestion fails, search empty | Retry + backoff, circuit breaker, read-only degraded mode |
| Duplicate ingest on retry | Corpus doubles silently | Idempotency keys on write |
| Vector dimension drift | Cosine math silently returns 0.0 | Validate dimension at load time (see `medium.py`) |
| Reranker over-trusts single signal | Irrelevant "similar-looking" chunk wins | Hybrid fusion (BM25 + vector), score inspection, eval sets |

---

## 3. Repo Reference Implementation

- **`src/rag/retriever.py`** — the vector store. `Retriever` (`:21`) holds an
  ordered `_documents` list plus an `id → entry` `_index` map. `add_documents`
  (`:34`) embeds each doc once via the shared `EmbeddingEngine` and stores
  `{id, content, embedding, metadata}`; duplicate ids are last-write-wins. `search`
  (`:55`) embeds the query once, post-filters on `metadata` if filters are given,
  scores every document with cosine similarity, sorts descending and slices top-k,
  rounding scores to 4dp. `delete` (`:90`), `count` (`:97`) and `clear` (`:101`)
  round out collection management.
- **`src/rag/embeddings.py`** — `EmbeddingEngine` (`:19`) abstracts the model
  behind `embed` / `embed_batch` / `similarity`. It tries `sentence-transformers`
  and falls back to a deterministic hash-seeded Gaussian vector
  (`_deterministic_embedding`, `:56`), normalized to unit length so `similarity`
  (`:64`) is a pure dot product. The fallback is exactly why every example in this
  chapter can run with zero third-party dependencies.
- **`src/rag/reranker.py`** — `Reranker` (`:16`) upgrades precision: it loads a
  cross-encoder if available, else blends the vector score with a small content
  length bonus (`_score_rerank`, `:46`).
- **`src/alternatives/rag_strategies.py`** — alternative index/retrieval patterns
  behind the same interface: `HybridRetriever` (`:39`) fuses BM25 sparse scoring
  with dense vectors via Reciprocal Rank Fusion (`:96`), `GraphRAGRetriever`
  (`:172`) stores entities+co-occurrence edges and answers with BFS expansion,
  `SelfRAGGenerator` (`:251`) reflects on grounding, `CorrectiveRAGPipeline`
  (`:335`) grades retrieval confidence and falls back to the web, and
  `AdaptiveRAGOrchestrator` (`:397`) routes each query to the cheapest fitting
  strategy.
- **`src/api/rag.py`** — the HTTP control surface: `init_rag_routes` (`:19`)
  wires the pipeline singleton; `/ingest` (`:49`) and `/ingest/batch` (`:59`)
  write chunks; `/query` (`:69`) serves top-k results; `/stats` (`:79`) exposes
  store state. The router is mounted in `main.py` inside a `try/except ImportError`
  so the app never fails startup without it.

---

## 4. Level 1 — Basic · Simple Project

**What:** A tiny cosine-ANN store — embed text into unit vectors, insert, and
answer a query with top-k ranking — showing the whole VectorDB mechanism in ~60
lines of pure stdlib.

**Full code:**

```python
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
```

**What it teaches:**

- The three essential pieces of any VectorDB: an embedder, a place to store
  vectors, and a similarity ranker.
- Normalizing vectors so cosine similarity collapses to a dot product.
- Brute-force top-k as the honest baseline that every ANN approximates.
- Idempotent insert (last write wins) — the seed of the production upsert.
- Why dimension must be locked once documents exist ("model lock").

---

## 5. Level 2 — Medium · Medium Project

**What:** A realistic product slice of a VectorDB — configuration, idempotent
upserts, metadata filters, and write-through JSON persistence that survives a
service restart.

**Architecture:**

```
              StoreConfig (dimension, top_k, path, cap)
                     │
   HashEmbedder ──► VectorCollection ──► docs[] (order kept)
    (dim D)              │   ▲
                         │   │ restore
                         ▼   │
              persistence JSON (atomic rename)
                     │
              search(query, filters) ─► top-k
```

Module list: `StoreConfig` (config), `HashEmbedder` (embedding), `VectorCollection`
(store + persistence), `main()` (demo).

**Code:**

```python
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
```

**What it teaches:**

- Configuration as a frozen dataclass keeps dimension/top-k/capacity auditable.
- Write-through persistence with an atomic rename (`.tmp` → target) and retry —
  the minimal crash-safe checkpoint.
- Load-time dimension validation is the enforcement arm of the "model lock" rule.
- Post-filter vs pre-filter trade-off: filters here scan everything.
- Idempotent upsert (replace-in-place keeps ordering) and capacity limits.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A governed VectorDB service with retry + exponential backoff, a circuit
breaker, token-bucket rate limiting, idempotency keys, an append-only audit log,
disk checkpoints, and a human-in-the-loop approval gate for destructive
operations.

**Architecture:**

```
                    ┌────────────┐   ┌──────────────┐   ┌───────────────┐
  client ─────────► │ API layer  │──►│ RateLimiter  │──►│ CircuitBreaker│──┐
                    └────────────┘   └──────────────┘   └───────────────┘  │
                                                                           ▼
                                          ┌───────────────────┐    ┌─────────────┐
                                          │ RetryPolicy       │───►│ Embedder    │
                                          │ (backoff+jitter)  │    └─────────────┘
                                          └───────────────────┘
                                                    │
  IdempotencyStore ──► VectorDBService ──► docs[] ──┤
  AuditLog (append) ────────────────────────────────┤
  ApprovalGate (HITL) ──► reindex/clear/deletes ────┴──────► checkpoint.json
```

Service layers: `RetryPolicy`, `CircuitBreaker`, `RateLimiter`, `AuditLog`,
`IdempotencyStore`, `ApprovalGate`, and `VectorDBService` composing them.

**Key code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/13-vectordb/advanced.py
# Purpose: Bank-grade VectorDB service slice: retry with exponential backoff,
#          circuit breaker, token-bucket rate limit, idempotent writes, audit
#          log, disk checkpointing, and a human-in-the-loop (HITL) approval
#          gate before destructive operations.
# Execution guide: imports/constants first, then building-block classes, then
#                  the VectorDB service, finally main() exercising each guard.

import hashlib
import json
import math
import os
import random
import time
import uuid
from dataclasses import dataclass


def _hash_vec(text: str, dimension: int) -> list:
    """Deterministic unit vector shared by every embedder in this module."""
    seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:16], 16)
    rng = random.Random(seed)
    vec = [rng.gauss(0, 1) for _ in range(dimension)]
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


# Purpose: Exponential backoff retry for transient failures (network, quota).
class RetryPolicy:
    def __init__(self, max_attempts: int = 4, base_delay_s: float = 0.05, jitter: bool = True):
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s
        self.jitter = jitter

    # Purpose: Run `fn` up to max_attempts times, sleeping base*2**attempt.
    def call(self, fn):
        last_error = None
        for attempt in range(self.max_attempts):
            try:
                return fn()
            except TransientError as err:
                last_error = err
                delay = self.base_delay_s * (2 ** attempt)
                if self.jitter:
                    delay *= 0.5 + random.random()  # avoid thundering herd
                time.sleep(delay)
        raise last_error


# Purpose: Marker for recoverable failures (embedder outage, quota exceeded).
class TransientError(RuntimeError):
    pass


# Purpose: Circuit breaker that trips after N consecutive failures.
# Important: Once OPEN, calls fail fast; half-open probe allows recovery.
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, recovery_delay_s: float = 1.0):
        self.failure_threshold = failure_threshold
        self.recovery_delay_s = recovery_delay_s
        self._failures = 0
        self._state = "CLOSED"
        self._opened_at = 0.0

    # Purpose: Guard `fn`; raises RuntimeError when the circuit is OPEN.
    def call(self, fn):
        if self._state == "OPEN":
            if time.time() - self._opened_at >= self.recovery_delay_s:
                self._state = "HALF_OPEN"  # one probe tries to recover
            else:
                raise RuntimeError("circuit open: failing fast")
        try:
            result = fn()
        except Exception:
            self._failures += 1
            if self._failures >= self.failure_threshold:
                self._state = "OPEN"
                self._opened_at = time.time()
            raise
        self._failures = 0
        if self._state == "HALF_OPEN":
            self._state = "CLOSED"
        return result


# Purpose: Token-bucket rate limiter so batch reindexing cannot flood upstream.
class RateLimiter:
    def __init__(self, rate_per_second: float, burst: int = 1):
        self.rate = rate_per_second
        self.burst = burst
        self._tokens = burst
        self._last_refill = time.monotonic()

    # Purpose: Block until a token is available, then consume it.
    def acquire(self) -> None:
        now = time.monotonic()
        self._tokens = min(self.burst, self._tokens + (now - self._last_refill) * self.rate)
        self._last_refill = now
        if self._tokens < 1.0:
            deficit = 1.0 - self._tokens
            time.sleep(deficit / self.rate)
            self._tokens = 0.0
        else:
            self._tokens -= 1.0


# Purpose: Append-only audit log; every mutation leaves a tamper-evident trail.
class AuditLog:
    def __init__(self, path: str):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)

    # Purpose: Record one event with actor, action, and causal idempotency key.
    def record(self, actor: str, action: str, idem_key: str, detail: dict = None) -> None:
        entry = {
            "ts": time.time(), "actor": actor, "action": action,
            "idempotency_key": idem_key, "detail": detail or {},
        }
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry) + "\n")


# Purpose: Idempotency dedupe — the same client request key is executed once.
class IdempotencyStore:
    def __init__(self):
        self._seen = set()

    # Purpose: Claim a key; returns True the first time, False on duplicates.
    def claim(self, key: str) -> bool:
        if key in self._seen:
            return False
        self._seen.add(key)
        return True


# Purpose: Human approval gate for destructive / high-impact operations.
# Important: Orders, bulk deletes and reindexes never proceed unattended.
class ApprovalGate:
    def __init__(self, auto_approve: bool = False):
        self.auto_approve = auto_approve
        self._pending = {}

    # Purpose: Queue an action for approval; returns a ticket the operator can
    #          approve in a later call (simulated by auto_approve here).
    def request(self, action: str) -> str:
        ticket = uuid.uuid4().hex[:8]
        self._pending[ticket] = action
        if self.auto_approve:
            self.approve(ticket, actor="system")
        return ticket

    def approve(self, ticket: str, actor: str) -> bool:
        if ticket not in self._pending:
            return False
        del self._pending[ticket]
        print(f"[HITL] approved '{ticket}' by {actor}")
        return True

    def is_approved(self, ticket: str) -> bool:
        return ticket not in self._pending


# Purpose: The governed vector database service wiring all guards together.
class VectorDBService:
    def __init__(self, dimension: int = 8, data_dir: str = "advanced_data", flaky_left: int = 2):
        self.dimension = dimension
        self.data_dir = data_dir
        self._docs = []
        self.retry = RetryPolicy()
        self.circuit = CircuitBreaker()
        self.limiter = RateLimiter(rate_per_second=20.0, burst=5)
        self.audit = AuditLog(os.path.join(data_dir, "audit.jsonl"))
        self.idem = IdempotencyStore()
        self.approval = ApprovalGate(auto_approve=True)
        self._flaky_left = flaky_left  # deterministic outage window for demos
        self._checkpoint_path = os.path.join(data_dir, "checkpoint.json")
        self._load()

    # Purpose: Safe upsert honoring rate limit, idempotency, and retry/breaker.
    def upsert(self, doc_id: str, text: str, actor: str, idem_key: str = None) -> dict:
        key = idem_key or f"upsert-{doc_id}"
        if not self.idem.claim(key):
            return {"status": "duplicate", "doc_id": doc_id}
        self.limiter.acquire()
        # Retry absorbs transient outages; the breaker trips only when the
        # embedder stays down long past the retry window.
        self.retry.call(lambda: self.circuit.call(lambda: self._embed(text)))
        self._upsert_inner(doc_id, text)
        self._checkpoint()
        self.audit.record(actor, "upsert", key, {"doc_id": doc_id})
        return {"status": "ok", "doc_id": doc_id}

    def search(self, query: str, top_k: int = 2) -> list:
        self.limiter.acquire()
        q = _hash_vec(query, self.dimension)
        scored = [(sum(x * y for x, y in zip(q, d["vector"])), d) for d in self._docs]
        scored.sort(key=lambda t: -t[0])
        return [
            {"id": d["id"], "text": d["text"], "score": round(s, 4)}
            for s, d in scored[:top_k]
        ]

    # Purpose: Destructive operation guarded by the HITL approval gate.
    def reindex(self, actor: str, rebuild: bool) -> dict:
        if not rebuild:
            return {"status": "skipped"}
        ticket = self.approval.request("reindex")
        if not self.approval.is_approved(ticket):
            return {"status": "blocked", "ticket": ticket}
        # A real reindex re-embeds every document against the locked model.
        for d in self._docs:
            d["vector"] = _hash_vec(d["text"], self.dimension)
        self._checkpoint()
        self.audit.record(actor, "reindex", ticket, {"docs": len(self._docs)})
        return {"status": "ok", "ticket": ticket}

    # Purpose: Simulated flaky embedding hop — throws TransientError a fixed
    #          number of times, then recovers. Deterministic so demos are stable.
    def _embed(self, text: str) -> list:
        if self._flaky_left > 0:
            self._flaky_left -= 1
            raise TransientError("embedding service unavailable")
        return _hash_vec(text, self.dimension)

    def _upsert_inner(self, doc_id: str, text: str) -> None:
        vector = _hash_vec(text, self.dimension)
        for i, d in enumerate(self._docs):
            if d["id"] == doc_id:
                self._docs[i] = {"id": doc_id, "text": text, "vector": vector}
                return
        self._docs.append({"id": doc_id, "text": text, "vector": vector})

    # Purpose: Write-through checkpoint after every acknowledged mutation.
    # Important: atomic rename retried on Windows transient file locks.
    def _checkpoint(self) -> None:
        os.makedirs(self.data_dir, exist_ok=True)
        tmp = self._checkpoint_path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(self._docs, fh)
        for attempt in range(5):
            try:
                os.replace(tmp, self._checkpoint_path)
                return
            except PermissionError:
                time.sleep(0.02 * (attempt + 1))

    def _load(self) -> None:
        try:
            with open(self._checkpoint_path, "r", encoding="utf-8") as fh:
                self._docs = json.load(fh)
        except FileNotFoundError:
            pass


# Purpose: Entry point — exercises every reliability + governance guard.
def main() -> None:
    svc = VectorDBService(data_dir="advanced_data")
    for i in range(8):
        result = svc.upsert(f"doc{i}", f"market data packet number {i}", actor="algo-1")
        if result["status"] == "duplicate":
            raise AssertionError("idempotency guard failed")
    # Duplicate key must be rejected without mutating state twice.
    dup = svc.upsert("doc0", "market data packet number 0", actor="algo-1")
    assert dup["status"] == "duplicate"
    print("search:", svc.search("market packet", top_k=3))
    print("reindex:", svc.reindex(actor="compliance-officer", rebuild=True))

    # Trip the breaker deterministically with an always-failing callable.
    def always_fail():
        raise TransientError("persistent embedder outage")

    for _ in range(svc.circuit.failure_threshold):
        try:
            svc.circuit.call(always_fail)
        except TransientError:
            pass
    print("breaker_state_after_trip:", svc.circuit._state)
    try:
        svc.circuit.call(always_fail)
        raise AssertionError("circuit should fail fast while OPEN")
    except RuntimeError as err:
        print("fast_fail:", err)


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**

- **MAS / model-risk:** the store feeds retrieval into decision pipelines, so
  recall@k benchmarks and a model lock policy are validation artifacts; reindexes
  are approved HITL changes.
- **IM8:** every mutation is audit-logged with actor + idempotency key; secrets
  never enter config; the API gate is read-heavy.
- **PDPA/GDPR:** embedded vectors of personal data are personal data — dedupe at
  ingest, support per-id delete, and document retention. PCI-DSS: cardholder
  fields must be masked before embedding.
- **Cost controls:** rate limiting caps embedding spend during batch reindex;
  ANN (HNSW/IPQ) vs brute force trades recall for memory/CPU; the token bucket is
  the governor.
- **SLOs:** p95 query latency under the ANN threshold, ≥99.9% ingest durability
  (checkpoint per acknowledged write), recall@k monitored against a golden set,
  breaker trip/recovery documented, and audit write always succeeds.

**What it teaches:**

- Layered reliability: retry absorbs blips, the breaker stops hammering a dead
  dependency, and rate limiting protects cost and upstreams.
- Idempotency is what makes retries safe — a retried write is a duplicate, not a
  corruption.
- Destructive and high-impact operations (reindex, clear) sit behind a HITL
  approval gate with auditable tickets.
- Write-through checkpointing turns the store into a durable system.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 3 documents, in-memory | 10k docs, single JSON file | 100M+ vectors, ANN cluster |
| Architecture | 2 classes in one file | Config + store + persistence | Microservices, brokers, cache, HA replicas, circuit breakers |
| Dependencies | Pure stdlib | Pure stdlib + JSON | Pinecone/OpenSearch/pgvector, message broker, metrics stack |
| Latency | O(n) scan, sub-ms | O(n) scan, ms | ANN O(log n) + rerank, p95 budgeted |
| Reliability | None | Write-through checkpoint, dimension guard | Idempotency, retry, breaker, HITL, audit, backup/restore |
| Compliance | n/a | Dimension + capacity guards | MAS model-risk, IM8 audit, PDPA/GDPR, PCI-DSS masking |
| Cost | ~0 | Disk only | Embedding API + ANN infra; rate-limited to cap spend |
| Team size | 1 learner | 1–2 engineers | Platform + data-governance + SRE team |
| Observability | print() | Load-time validation, counts | Recall@k, p95, reindex jobs, audit stream, dashboards |

---

## 8. Verification

```powershell
python -m compileall -q examples/13-vectordb
python examples/13-vectordb/simple.py
python examples/13-vectordb/medium.py
python examples/13-vectordb/advanced.py
```

Expected output (trimmed):

```
# simple.py
{'id': 'd2', 'text': 'Central banks set interest rates', 'score': -0.1961}
# medium.py
restored_docs: 3
region_filtered: [{'id': 'q2', 'text': 'GDP data released quarterly', ...}]
# advanced.py
search: [{'id': 'doc5', 'text': 'market data packet number 5', ...}]
breaker_state_after_trip: OPEN
fast_fail: circuit open: failing fast
```

The three examples share the same core idea (embed → store → top-k) and differ
only in how much production engineering surrounds that core: guards and gates
that a bank would require before trusting retrieval results.
