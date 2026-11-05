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
