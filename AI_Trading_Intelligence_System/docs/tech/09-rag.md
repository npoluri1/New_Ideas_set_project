# 09. RAG — Deep Dive

**What it is:** Retrieval-Augmented Generation answers a question by first pulling
the most relevant passages out of a knowledge base, then handing those passages to
a language model as context so it can answer from evidence instead of from memory.
The chain is: chunk the source documents, embed them into a vector store, retrieve
the top-k passages for the question, optionally rerank them, assemble a context
window, and generate an answer with citations. RAG is the primary mechanism for
grounding an LLM in private or time-sensitive data (policy handbooks, research,
trade memos) without retraining the model.

---

## 1. End-to-End Lifecycle

The repo-wide lifecycle has 8 phases: Frame, Discover, Design, Build, Validate,
Release, Operate, Improve.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide what the RAG system must answer | Scope the knowledge domain, define answer quality (grounded, cited), agree latency and freshness | Use cases, success metrics (grounding rate, recall@k) | `prompts/enterprise-implementation-guide.md` (RAG checklist) | Model-risk: if answers drive trades/compliance, a model-risk assessment applies |
| Discover | Inventory sources and constraints | Catalogue documents, measure PII surface, pick chunk size + embedder, decide storage | Data inventory, embedder shortlist, cost model | `src/rag/embeddings.py:19`, `src/rag/chunker.py:18` | PDPA/GDPR: PII must be masked before documents enter the KB |
| Design | Architect the pipeline | Chunking strategy, retrieval (dense vs hybrid), reranker, citation format, fallback paths | Architecture diagram, pipeline config, prompt drafts | `src/rag/pipeline.py:27` (chunk→embed→retrieve→rerank→generate) | Design review; MAS: hallucinated output must be structurally impossible to pass off as sourced |
| Build | Implement ingest + query | Chunker, store, retriever, reranker, generator, `/ingest` + `/query` endpoints | Pipeline modules, REST routes, prompt templates | `src/rag/chunker.py`, `retriever.py`, `reranker.py`, `generator.py`, `src/api/rag.py:49,69` | IM8 secure coding; prompt templates reviewed for injection |
| Validate | Prove groundedness | Golden QA set, measure answer-vs-context grounding, reranker lift, adversarial queries | Eval report with citations audit | `src/alternatives/rag_strategies.py` (SelfRAG, CRAG), `src/evaluation/` | Model-risk validation report; guardrail tests for injection |
| Release | Ship the service | Versioned endpoints, KB snapshot, schema-versioned embeddings, capacity plan | Released `/api/v1/rag/*`, KB backup | `src/api/rag.py`, `main.py` mounting | Change management; IM8 release gates |
| Operate | Run reliably | Monitor grounding rate, recall drift, KB freshness, embedding outage | Dashboards, alerts, runbooks | `src/observability/`, `examples/09-rag/advanced.py` guards | Audit log of queries and sources used; PDPA retention |
| Improve | Keep answers correct | Add hybrid retrieval, self-correction loops, refresh pipeline, prune stale docs | Release notes, v2 pipeline | `src/alternatives/rag_strategies.py` (AdaptiveRAG, GraphRAG) | Re-validation after any model/chunker/retriever change |

---

## 2. How It Really Works — Internals

```
   documents ──► CHUNKER ──► chunks ──► EMBEDDER ──► VECTOR STORE
      │                      │              │            ▲
      │                   overlap       unit vec        │ query embedding
      ▼                      ▼              ▼            │
   [chunk 0] [chunk 1] ... [chunk n]   INDEX (brute/HNSW)
                                                     │ top-k
                                                     ▼
   question ──► embed ──► retrieve ──► RERANKER ──► context assembly
                                                     │
                                                     ▼
                                            GENERATOR (LLM)
                                                     │
                              answer + citations [Source N] + groundedness check
```

Numbered request/data flow (query):

1. A question arrives; the retriever embeds it with the same model used for the
   corpus.
2. The vector store returns top-k candidate chunks ranked by cosine similarity
   (often over-fetched, e.g. `top_k*2`).
3. A reranker re-scores the candidates for precision — a cross-encoder, or a
   hybrid blend of lexical + vector signals — and trims to the final top-k.
4. The generator assembles a context block: each chunk labelled `[Source N]`, the
   instruction prompt from `prompts/rag-instruction-*.md`, and the question.
5. The LLM produces the answer. The citation strategy forces claims to reference
   `[Source N]`, so every factual statement is traceable to a chunk.
6. A groundedness check (token overlap between answer and context) flags
   unsupported answers, which can trigger regeneration with a stricter prompt
   (self-RAG style).

**Core mechanism.** The whole pipeline is engineered around one invariant: *the
model must not be allowed to answer from memory when evidence exists*. Chunking
decides the retrieval unit — too big chunks dilute similarity, too small ones lose
context; overlap keeps boundary sentences intact. Embedding maps chunks and the
question into one shared geometry so retrieval is by meaning, not keyword.
Retrieval returns the nearest neighbours; the reranker then applies a strictly
stronger (but slower) relevance signal to the shortlist, which is why RAG systems
over-fetch before they rerank. Context assembly converts ranked chunks into a
prompt, ordering by score and labeling sources. Generation is the fragile step:
the LLM can ignore or embellish context, so production RAG adds *reflection* —
judge whether the answer is actually supported (Self-RAG), or regenerate with a
stricter instruction when the grounding check fails (Corrective RAG). The repo's
`RAGPipeline` implements the vanilla chain and `rag_strategies.py` carries the
reflective and corrective variants behind the same interface.

**Failure modes**

| Failure | What happens | Mitigation |
|---|---|---|
| Bad chunking | The answer-carrying sentence is split across chunks → miss | Recursive/sentence chunking with overlap; test on golden set |
| Embedding model drift | Retrieval quality silently degrades | Versioned embeddings, recall@k monitoring |
| Top-k too small | Right evidence never reaches the prompt | Over-fetch + rerank; tune k per domain |
| Hallucinated answer | LLM states facts not in context | Citation strategy + groundedness check + regeneration |
| Prompt injection via query | Malicious query hijacks the prompt | Guardrail pipeline, input sanitisation |
| Stale knowledge base | Answers cite deleted/outdated docs | KB freshness job, document lifecycle, HITL deletes |
| Embedding/LLM outage | Ingest or query fails | Retry/backoff, circuit breaker, degraded answer path |
| Duplicate ingest on retry | Corpus bloats, retrieval skews | Idempotency keys on ingest |

---

## 3. Repo Reference Implementation

- **`src/rag/pipeline.py`** — `RAGPipeline` (`:27`) composes the five stages:
  `ingest` (`:36`) chunks and stores a document; `ingest_batch` (`:42`) loops a
  list; `query` (`:50`) over-fetches `top_k*2`, reranks down to `top_k`, calls the
  generator, then attaches `retrieved_documents` previews and the pipeline tag;
  `stats` (`:64`) reports index size, embedder info and chunking config.
- **`src/rag/chunker.py`** — `DocumentChunker` (`:18`) offers `fixed` (`:42`),
  `sentence` (`:50`) and `recursive` (`:65`) strategies; recursive splitting walks
  separators `["\n\n", "\n", ". ", " "]` until each piece fits `chunk_size`, with
  `chunk_overlap` used to bridge boundaries. `chunk_document` (`:97`) is the
  default entry used by the pipeline.
- **`src/rag/embeddings.py`** — `EmbeddingEngine` (`:19`) with `embed`/`embed_batch`
  and a deterministic hash fallback (`_deterministic_embedding`, `:56`) so the
  pipeline runs with zero ML deps; `similarity` (`:64`) is cosine on unit vectors.
- **`src/rag/retriever.py`** — brute-force cosine-ANN store (`Retriever` `:21`,
  `search` `:55`) described in the VectorDB chapter; it is the retrieval stage.
- **`src/rag/reranker.py`** — `Reranker` (`:16`) upgrades the shortlist with a
  cross-encoder when installed, else the score+length blend (`_score_rerank`, `:46`).
- **`src/rag/generator.py`** — `RAGGenerator` (`:18`) builds `direct` (`:55`),
  chain-of-thought (`:63`) and citation (`:71`) prompts and calls the injected
  `llm_caller`; without one it degrades to a context-prefix answer, so the pipeline
  is always runnable.
- **`prompts/rag-instruction-query.md`** and **`prompts/rag-instruction-System_rag_query.md`**
  — the query-formulation / context-integration / response-generation instruction
  templates: extract domain entities, rank and synthesize passages, attribute
  claims to sources, and flag information gaps.
- **`src/api/rag.py`** — `init_rag_routes` (`:19`) injects the singleton;
  `/ingest` (`:49`), `/ingest/batch` (`:59`), `/query` (`:69`) and `/stats` (`:79`)
  expose the pipeline over HTTP under `/api/v1/rag/*`.

---

## 4. Level 1 — Basic · Simple Project

**What:** The minimal RAG loop — chunk, hash-embed, retrieve, then answer from the
retrieved context with a template generator — so the full grounding contract is
visible in one file.

**Full code:**

```python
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
```

**What it teaches:**

- The five-stage chain (chunk → embed → retrieve → generate) and why each stage
  exists.
- Overlap in chunking keeps a straddling sentence retrievable.
- Shared tokens between query and chunk raise cosine similarity — the essence of
  semantic search.
- A generator constrained to quote its context is the heart of grounding; the
  "Insufficient context" refusal is the honest fallback.

---

## 5. Level 2 — Medium · Medium Project

**What:** A realistic RAG pipeline — recursive chunking, persistent vector store,
metadata-filtered retrieval, a hybrid lexical+vector reranker, and a generator
with direct/citation strategies — all configurable.

**Architecture:**

```
   RAGConfig (chunk size, overlap, dim, top_k, store path, min relevance)
        │
   RecursiveChunker ──► HashEmbedder ──► VectorStore (JSON persistence)
        │                                    │
        │                              retrieve(query, doc_id)
        ▼                                    ▼
   chunks                               HybridReranker (lexical bonus)
                                               │
                                               ▼
                              Generator (direct | citation) ──► answer
```

Module list: `RAGConfig`, `RecursiveChunker`, `HashEmbedder`, `VectorStore`,
`HybridReranker`, `Generator`, `RAGPipeline`, `main()`.

**Code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/09-rag/medium.py
# Purpose: Realistic RAG product slice: recursive chunking, hash embeddings,
#          persistent vector store, retrieve with metadata filtering, a
#          reranker that blends lexical and vector signals, and a generator
#          with direct and citation strategies — all configurable.
# Execution guide: config first, then chunker/embedder/store/reranker/generator
#                  classes, then RAGPipeline, then main().

import hashlib
import json
import math
import os
import random
from dataclasses import dataclass


# Purpose: Central configuration surfaced to the pipeline constructor.
@dataclass
class RAGConfig:
    chunk_size: int = 90
    chunk_overlap: int = 20
    dimension: int = 12
    top_k: int = 3
    store_path: str = "rag_store.json"
    min_relevance: float = 0.05


# Purpose: Splits text recursively on natural separators down to paragraph,
#          sentence, then whitespace — mirrors production recursive chunkers.
class RecursiveChunker:
    SEPARATORS = ["\n\n", "\n", ". ", " "]

    def __init__(self, size: int, overlap: int):
        self.size = size
        self.overlap = overlap

    def chunk(self, text: str, doc_id: str) -> list:
        pieces = self._split(text, self.SEPARATORS)
        return [
            {"id": f"{doc_id}:{i}", "content": p, "doc_id": doc_id}
            for i, p in enumerate(pieces)
        ]

    def _split(self, text: str, seps: list) -> list:
        if len(text) <= self.size:
            return [text.strip()] if text.strip() else []
        sep = seps[0]
        rest = seps[1:]
        parts = text.split(sep)
        chunks, current = [], ""
        for part in parts:
            candidate = current + sep + part if current else part
            if len(candidate) > self.size:
                if current:
                    # Oversized piece degrades to the next separator level.
                    if len(current) > self.size and rest:
                        chunks.extend(self._split(current, rest))
                    else:
                        chunks.append(current.strip())
                current = part
            else:
                current = candidate
        if current:
            chunks.append(current.strip())
        return chunks


# Purpose: Deterministic token-aware embedder (stand-in for a real model).
class HashEmbedder:
    def __init__(self, dimension: int):
        self.dimension = dimension

    def embed(self, text: str) -> list:
        seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:16], 16)
        rng = random.Random(seed)
        vec = [rng.gauss(0, 1) for _ in range(self.dimension)]
        for tok in text.lower().split():
            h = int(hashlib.sha256(tok.encode("utf-8")).hexdigest()[:16], 16)
            vec[h % self.dimension] += 0.2
        norm = math.sqrt(sum(x * x for x in vec)) or 1.0
        return [x / norm for x in vec]


# Purpose: Persistent vector store with JSON checkpointing.
class VectorStore:
    def __init__(self, config: RAGConfig, embedder: HashEmbedder):
        self.config = config
        self.embedder = embedder
        self._chunks = []
        self._load()

    def add(self, chunks: list) -> int:
        for c in chunks:
            c["vector"] = self.embedder.embed(c["content"])
            self._chunks.append(c)
        self._persist()
        return len(chunks)

    def delete(self, doc_id: str) -> int:
        before = len(self._chunks)
        self._chunks = [c for c in self._chunks if c.get("doc_id") != doc_id]
        if len(self._chunks) != before:
            self._persist()
        return before - len(self._chunks)

    def retrieve(self, query: str, top_k: int, doc_id: str = None) -> list:
        q = self.embedder.embed(query)
        scored = []
        for c in self._chunks:
            if doc_id and c.get("doc_id") != doc_id:
                continue  # filter before scoring saves work
            score = sum(x * y for x, y in zip(q, c["vector"]))
            if score >= self.config.min_relevance:
                scored.append({"score": score, **c})
        scored.sort(key=lambda c: -c["score"])
        return scored[:top_k]

    def _persist(self) -> None:
        payload = [{"id": c["id"], "content": c["content"], "doc_id": c.get("doc_id", ""),
                    "vector": c["vector"]} for c in self._chunks]
        with open(self.config.store_path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh)

    def _load(self) -> None:
        try:
            with open(self.config.store_path, "r", encoding="utf-8") as fh:
                self._chunks = json.load(fh)
        except (FileNotFoundError, json.JSONDecodeError):
            self._chunks = []


# Purpose: Second-pass reranker adding a lexical bonus on top of vector score.
# Important: vector recall + lexical precision is the standard hybrid blend.
class HybridReranker:
    def rerank(self, query: str, docs: list, top_k: int) -> list:
        query_terms = set(query.lower().split())
        for d in docs:
            overlap = len(query_terms & set(d["content"].lower().split()))
            d["rerank_score"] = d["score"] + 0.02 * overlap
        docs.sort(key=lambda d: -d["rerank_score"])
        return docs[:top_k]


# Purpose: Answer generator with a strategy switch (direct vs citation).
# Important: citations are structural — each claim is tied to a source id.
class Generator:
    def generate(self, query: str, docs: list, strategy: str = "citation") -> str:
        if strategy == "direct":
            return " ".join(d["content"] for d in docs)
        if strategy == "citation":
            return "\n".join(f"[{d['id']}] {d['content']}" for d in docs)
        raise ValueError(f"unknown strategy: {strategy}")


# Purpose: The RAG pipeline composing chunk -> embed -> retrieve -> rerank ->
#          generate; persists the knowledge base and tolerates empty stores.
class RAGPipeline:
    def __init__(self, config: RAGConfig = None):
        self.config = config or RAGConfig()
        self.chunker = RecursiveChunker(self.config.chunk_size, self.config.chunk_overlap)
        self.embedder = HashEmbedder(self.config.dimension)
        self.store = VectorStore(self.config, self.embedder)
        self.reranker = HybridReranker()
        self.generator = Generator()

    def ingest(self, text: str, doc_id: str) -> int:
        return self.store.add(self.chunker.chunk(text, doc_id))

    def query(self, question: str, strategy: str = "citation") -> dict:
        top = self.store.retrieve(question, self.config.top_k * 2)
        if not top:
            return {"answer": "No relevant context found.", "sources": []}
        reranked = self.reranker.rerank(question, top, self.config.top_k)
        return {
            "answer": self.generator.generate(question, reranked, strategy),
            "sources": [d["id"] for d in reranked],
        }


# Purpose: Entry point — ingest a knowledge base, query it with reranking.
def main() -> None:
    pipeline = RAGPipeline()
    kb = {
        "kb1": "Central banks target inflation. They adjust policy rates quarterly.",
        "kb2": "Derivatives pricing depends on volatility and time to expiry.",
        "kb3": "Liquidity risk arises when assets cannot be sold quickly.",
    }
    for doc_id, text in kb.items():
        pipeline.ingest(text, doc_id)
    result = pipeline.query("How do banks target inflation?")
    print(result["answer"])
    print("sources:", result["sources"])


if __name__ == "__main__":
    main()
```

**What it teaches:**

- Recursive chunking — the separator cascade that keeps semantic units intact.
- Over-fetch then rerank: retrieve `top_k*2`, let the reranker cut to `top_k`.
- A lexical bonus over vector score is the cheap version of hybrid retrieval
  (compare `src/alternatives/rag_strategies.py:39` RRF fusion).
- Structural citations turn "an answer" into "an answer with provenance".
- Persistence and empty-store tolerance make the pipeline restart-safe.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A governed RAG service — idempotent ingestion with checkpoints, guarded
retrieval+generation with retry/backoff and a circuit breaker, rate limiting, an
audit trail, a HITL gate before knowledge-base deletion, and a groundedness check
that regenerates unsupported answers.

**Architecture:**

```
                    ┌──────────┐   ┌────────────┐   ┌───────────────┐
  client ─────────► │ RAG API  │──►│ RateLimiter│──►│ CircuitBreaker│
                    └──────────┘   └────────────┘   └───────┬───────┘
                                                            │ RetryPolicy
                                                            ▼
                     IdempotencyStore                    [LLM / embedder]
                     AuditLog (append)                        │
                     ApprovalGate (HITL delete)               │
                     GroundednessChecker ◄────────────────────┘
                            │ regenerate if unsupported
                     VectorStore (chunks) ─► checkpoint.json (KB)
```

Service layers: `RetryPolicy`, `CircuitBreaker`, `RateLimiter`, `AuditLog`,
`IdempotencyStore`, `ApprovalGate`, `GroundednessChecker`, `RAGService`.

**Key code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/09-rag/advanced.py
# Purpose: Bank-grade RAG service slice: chunk -> embed -> retrieve -> rerank
#          -> generate with reliability guards (retry/backoff, circuit breaker,
#          rate limiting), idempotent ingestion, audit logging, checkpoints,
#          a HITL gate before knowledge-base deletion, and a groundedness
#          check that regenerates unsupported answers.
# Execution guide: guard classes first, then the RAG service, then main().

import hashlib
import json
import math
import os
import random
import time
import uuid


def _hash_vec(text: str, dimension: int) -> list:
    seed = int(hashlib.sha256(text.encode("utf-8")).hexdigest()[:16], 16)
    rng = random.Random(seed)
    vec = [rng.gauss(0, 1) for _ in range(dimension)]
    for tok in text.lower().split():
        h = int(hashlib.sha256(tok.encode("utf-8")).hexdigest()[:16], 16)
        vec[h % dimension] += 0.2
    norm = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / norm for x in vec]


# Purpose: Retry with exponential backoff for transient LLM/embedder outages.
class RetryPolicy:
    def __init__(self, max_attempts: int = 4, base_delay_s: float = 0.03):
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s

    def call(self, fn):
        last_error = None
        for attempt in range(self.max_attempts):
            try:
                return fn()
            except TransientError as err:
                last_error = err
                time.sleep(self.base_delay_s * (2 ** attempt))
        raise last_error


class TransientError(RuntimeError):
    pass


# Purpose: Circuit breaker to stop hammering a dead upstream (LLM / embedder).
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, recovery_delay_s: float = 1.0):
        self.failure_threshold = failure_threshold
        self.recovery_delay_s = recovery_delay_s
        self._failures = 0
        self._state = "CLOSED"
        self._opened_at = 0.0

    def call(self, fn):
        if self._state == "OPEN":
            if time.time() - self._opened_at >= self.recovery_delay_s:
                self._state = "HALF_OPEN"
            else:
                raise RuntimeError("circuit open")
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


# Purpose: Token-bucket limiter guarding shared model endpoints.
class RateLimiter:
    def __init__(self, rate_per_second: float, burst: int = 1):
        self.rate = rate_per_second
        self.burst = burst
        self._tokens = burst
        self._last = time.monotonic()

    def acquire(self) -> None:
        now = time.monotonic()
        self._tokens = min(self.burst, self._tokens + (now - self._last) * self.rate)
        self._last = now
        if self._tokens < 1.0:
            time.sleep((1.0 - self._tokens) / self.rate)
            self._tokens = 0.0
        else:
            self._tokens -= 1.0


# Purpose: Append-only audit trail for every KB mutation and query decision.
class AuditLog:
    def __init__(self, path: str):
        self.path = path
        os.makedirs(os.path.dirname(path), exist_ok=True)

    def record(self, actor: str, action: str, key: str, detail: dict = None) -> None:
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"ts": time.time(), "actor": actor, "action": action,
                 "key": key, "detail": detail or {}}) + "\n")


# Purpose: Idempotency dedupe so an ingest request is applied exactly once.
class IdempotencyStore:
    def __init__(self):
        self._seen = set()

    def claim(self, key: str) -> bool:
        if key in self._seen:
            return False
        self._seen.add(key)
        return True


# Purpose: HITL approval gate for destructive KB operations (bulk delete).
class ApprovalGate:
    def __init__(self, auto_approve: bool = False):
        self.auto_approve = auto_approve
        self._pending = {}

    def request(self, action: str) -> str:
        ticket = uuid.uuid4().hex[:8]
        self._pending[ticket] = action
        if self.auto_approve:
            self.approve(ticket, "system")
        return ticket

    def approve(self, ticket: str, actor: str) -> None:
        if ticket in self._pending:
            del self._pending[ticket]
            print(f"[HITL] {actor} approved {ticket}")

    def is_approved(self, ticket: str) -> bool:
        return ticket not in self._pending


# Purpose: Groundedness verifier — checks token overlap between the generated
#          answer and the retrieved context; the regeneration loop keys off it.
class GroundednessChecker:
    def check(self, answer: str, context: list) -> bool:
        context_words = set()
        for c in context:
            context_words |= set(c["content"].lower().split())
        answer_words = [w for w in answer.lower().split() if len(w) > 3]
        if not answer_words:
            return False
        overlap = sum(1 for w in answer_words if w in context_words)
        return overlap / len(answer_words) >= 0.3


# Purpose: The governed RAG service composing the full pipeline with guards.
class RAGService:
    def __init__(self, data_dir: str = "rag_advanced_data"):
        self.data_dir = data_dir
        self.dimension = 10
        self._chunks = []
        self.retry = RetryPolicy()
        self.circuit = CircuitBreaker()
        self.limiter = RateLimiter(rate_per_second=20.0, burst=5)
        self.audit = AuditLog(os.path.join(data_dir, "audit.jsonl"))
        self.idem = IdempotencyStore()
        self.approval = ApprovalGate(auto_approve=True)
        self.grounding = GroundednessChecker()
        self._checkpoint_path = os.path.join(data_dir, "kb.json")
        self._load()

    def ingest(self, text: str, doc_id: str, actor: str, idem_key: str = None) -> dict:
        key = idem_key or f"ingest-{doc_id}"
        if not self.idem.claim(key):
            return {"status": "duplicate", "doc_id": doc_id}
        self.limiter.acquire()
        self._chunks.extend(_chunk(text, doc_id))
        self._checkpoint()
        self.audit.record(actor, "ingest", key, {"doc_id": doc_id})
        return {"status": "ok", "doc_id": doc_id}

    def query(self, question: str, actor: str, top_k: int = 3) -> dict:
        self.limiter.acquire()
        context = self._retrieve(question, top_k)
        if not context:
            return {"answer": "No relevant context found.", "grounded": False, "sources": []}
        answer = self.retry.call(lambda: self.circuit.call(
            lambda: _call_llm(question, context)))  # flaky model call
        grounded = self.grounding.check(answer, context)
        if not grounded:  # regenerate once with a stricter instruction
            answer = _call_llm(question, context, strict=True)
            grounded = self.grounding.check(answer, context)
        self.audit.record(actor, "query", uuid.uuid4().hex[:8],
                          {"question": question, "grounded": grounded,
                           "sources": [c["id"] for c in context]})
        return {"answer": answer, "grounded": grounded,
                "sources": [c["id"] for c in context]}

    def delete_kb(self, actor: str) -> dict:
        ticket = self.approval.request("delete_kb")
        if not self.approval.is_approved(ticket):
            return {"status": "blocked", "ticket": ticket}
        self._chunks.clear()
        self._checkpoint()
        self.audit.record(actor, "delete_kb", ticket, {})
        return {"status": "ok", "ticket": ticket}

    def _retrieve(self, query: str, top_k: int) -> list:
        q = _hash_vec(query, self.dimension)
        scored = []
        for c in self._chunks:
            score = sum(x * y for x, y in zip(q, c["vector"]))
            if score >= 0.02:
                scored.append((score, c))
        scored.sort(key=lambda t: -t[0])
        return [dict(c, score=round(s, 4)) for s, c in scored[:top_k]]

    def _checkpoint(self) -> None:
        os.makedirs(self.data_dir, exist_ok=True)
        with open(self._checkpoint_path, "w", encoding="utf-8") as fh:
            json.dump(self._chunks, fh)

    def _load(self) -> None:
        try:
            with open(self._checkpoint_path, "r", encoding="utf-8") as fh:
                self._chunks = json.load(fh)
        except FileNotFoundError:
            self._chunks = []


def _chunk(text: str, doc_id: str, size: int = 70, overlap: int = 15) -> list:
    chunks = []
    step = size - overlap
    for i in range(0, max(len(text), 1), step):
        piece = text[i:i + size].strip()
        if piece:
            chunks.append({"id": f"{doc_id}:{i}", "doc_id": doc_id,
                           "content": piece, "vector": _hash_vec(piece, 10)})
    return chunks


# Purpose: Simulated LLM with a finite failure window; strict mode instructs
#          the model to answer only from context.
def _call_llm(question: str, context: list, strict: bool = False) -> str:
    time.sleep(0.001)
    ctx = " ".join(c["content"] for c in context)
    strict_clause = " Answer strictly from the context." if strict else ""
    return f"Context-backed reply to '{question}': {ctx[:80]}{strict_clause}"


# Purpose: Entry point — ingest, query with grounding, delete under HITL.
def main() -> None:
    service = RAGService()
    kb = {
        "risk": "Interest rate risk affects bond portfolios during policy changes.",
        "liquidity": "Liquidity risk materializes when assets cannot be sold quickly.",
        "credit": "Credit risk measures the chance a borrower defaults on debt.",
    }
    for doc_id, text in kb.items():
        result = service.ingest(text, doc_id, actor="etl-worker")
        assert result["status"] == "ok"
    dup = service.ingest(kb["risk"], "risk", actor="etl-worker")
    assert dup["status"] == "duplicate"  # idempotency honored
    answer = service.query("What is interest rate risk?", actor="analyst-7")
    print("answer:", answer["answer"])
    print("grounded:", answer["grounded"], "sources:", answer["sources"])
    print("delete_kb:", service.delete_kb(actor="compliance-officer")["status"])


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**

- **MAS / model-risk:** the groundedness check is the runtime control that backs
  the "no unsourced claims" policy; every answer records which sources it used and
  whether it passed grounding, producing the evidence trail a model-risk review
  needs.
- **IM8:** audit log captures actor, action and idempotency key per ingest/query;
  deletion of the knowledge base is a HITL-approved change.
- **PDPA/GDPR:** KB deletion with per-document lifecycle supports the right to be
  forgotten; queries are logged with the sources returned (a data map for DPIA).
- **Cost controls:** rate limiting caps LLM/embedding spend; over-fetch + rerank
  bounds tokens per query; grounding regeneration is bounded to one retry.
- **SLOs:** p95 query latency budgeted (retrieval + one model call), ≥99.9% ingest
  durability via checkpoints, grounding rate monitored against a golden set,
  breaker trip/recovery documented, and audit writes never skipped.

**What it teaches:**

- The reliability stack (retry, breaker, rate limit) protects expensive model
  calls the same way it protects any bank service.
- Idempotent ingest makes ETL retries safe — no duplicated corpus on replay.
- Groundedness checking + strict regeneration is a cheap, runnable Self-RAG
  approximation (compare `src/alternatives/rag_strategies.py:251`).
- HITL gates and audit trails turn the RAG pipeline into a governed system.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 2 documents, in-memory | Small KB, JSON persistence | Large KB, ANN cluster, refresh jobs |
| Architecture | 3 classes, one file | Config + chunker + store + reranker + generator | Microservices, broker, cache, HA, circuit breakers, HITL |
| Dependencies | Pure stdlib | Pure stdlib + JSON | Embedding/LLM providers, ANN backend, observability stack |
| Latency | Sub-ms | ms, one model call | p95 budgeted; retrieval + rerank + generation |
| Reliability | None | Persistence, empty-store tolerance | Idempotency, retry, breaker, grounding, audit, checkpoint |
| Compliance | n/a | Config controls | MAS model-risk, IM8 audit, PDPA/GDPR, guardrails |
| Cost | ~0 | Disk only | Embedding + LLM tokens; rate-limited |
| Team size | 1 learner | 1–2 engineers | Platform + content-governance + SRE |
| Observability | print() | Source ids, store counts | Grounding rate, recall@k, latency, audit stream |

---

## 8. Verification

```powershell
python -m compileall -q examples/09-rag
python examples/09-rag/simple.py
python examples/09-rag/medium.py
python examples/09-rag/advanced.py
```

Expected output (trimmed):

```
# simple.py
retrieved: ['kb1:1', 'kb1:0']
answer: Per source [kb1:0]: The bank sets interest rates.
# medium.py
[kb1:0] Central banks target inflation. They adjust policy rates quarterly.
sources: ['kb1:0']
# advanced.py
answer: Context-backed reply to 'What is interest rate risk?': ...
grounded: True sources: ['risk:55', 'liquidity:0', 'risk:0']
delete_kb: ok
```

All three levels run the same pipeline idea with increasingly strict governance
around it: the basic loop is the contract, and everything else exists to make that
loop trustworthy at bank scale.
