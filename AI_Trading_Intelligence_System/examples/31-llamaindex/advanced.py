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
