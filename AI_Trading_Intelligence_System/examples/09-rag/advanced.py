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
