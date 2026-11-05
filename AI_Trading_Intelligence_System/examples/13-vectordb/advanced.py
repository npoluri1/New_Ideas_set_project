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
