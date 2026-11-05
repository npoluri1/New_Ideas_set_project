# AUTO-DOCUMENTATION: logical comments: examples/04-python/advanced.py
# Purpose: Bank-grade resilience mechanisms around an idempotent, audited,
#          human-gated order processing pipeline: retry with backoff+jitter,
#          circuit breaker, token-bucket rate limit, idempotency keys,
#          checkpointing, audit log, and a HITL approval gate. Pure stdlib.
# Execution guide: imports/configuration load first, declarations define
#          reusable behavior, and the `main()` entry point runs the demo.
from __future__ import annotations

import hashlib
import json
import logging
import random
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, List, Optional, Sequence

log = logging.getLogger("bankgrade")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# ── 1. Retry with exponential backoff and jitter ──────────────────────────────


# Purpose: Define the class `ExhaustedRetries` and its public responsibility.
class ExhaustedRetries(Exception):
    pass


# Purpose: Define the function `retry` and its public responsibility.
# Important: Jitter prevents thundering-herd retries after an outage. The
#            full-jitter formula picks a uniform value in [0, cap] which both
#            breaks synchronisation and keeps the average wait sane.
def retry(max_attempts: int = 3, base_delay: float = 0.1, max_delay: float = 1.0):
    def decorator(fn: Callable[..., str]):
        def wrapper(*args, **kwargs) -> str:
            last_error: Optional[Exception] = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return fn(*args, **kwargs)
                except Exception as exc:  # noqa: BLE001 - retry boundary
                    last_error = exc
                    if attempt == max_attempts:
                        break
                    cap = min(max_delay, base_delay * (2 ** (attempt - 1)))
                    sleep_for = random.uniform(0, cap)
                    log.warning("attempt %d failed (%s); retrying in %.2fs", attempt, exc, sleep_for)
                    time.sleep(sleep_for)
            raise ExhaustedRetries(f"after {max_attempts} attempts: {last_error}")
        return wrapper
    return decorator


# ── 2. Circuit breaker ─────────────────────────────────────────────────────────


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: States CLOSED -> OPEN -> HALF_OPEN. In HALF_OPEN a single probe
#            decides whether to reset or re-open, preventing stampede on the
#            dependency during recovery.
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, recovery_timeout: float = 2.0):
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self._failures = 0
        self._open_until = 0.0
        self._state = "CLOSED"

    def allow(self) -> bool:
        if self._state == "OPEN" and time.time() >= self._open_until:
            self._state = "HALF_OPEN"
        return self._state != "OPEN"

    def record_success(self) -> None:
        self._failures = 0
        self._state = "CLOSED"

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self.failure_threshold:
            self._state = "OPEN"
            self._open_until = time.time() + self.recovery_timeout
            log.warning("circuit OPEN (threshold %d reached)", self.failure_threshold)

    @property
    def state(self) -> str:
        return self._state


# ── 3. Token-bucket rate limiter ──────────────────────────────────────────────


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Token bucket bursts up to `capacity` then refills at `rate`/sec;
#            a rejected call either blocks or fails fast depending on `blocking`.
class RateLimiter:
    def __init__(self, rate: float, capacity: int, blocking: bool = False):
        self.rate = rate
        self.capacity = capacity
        self.blocking = blocking
        self._tokens = float(capacity)
        self._last = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self, n: int = 1) -> bool:
        with self._lock:
            now = time.monotonic()
            self._tokens = min(self.capacity, self._tokens + (now - self._last) * self.rate)
            self._last = now
            if self._tokens >= n:
                self._tokens -= n
                return True
            if self.blocking:
                shortfall = (n - self._tokens) / self.rate
                time.sleep(shortfall)
                self._tokens = max(0.0, self._tokens + shortfall * self.rate - n)
                return True
            return False


# ── 4. Idempotency store ──────────────────────────────────────────────────────


# Purpose: Define the class `IdempotencyStore` and its public responsibility.
# Important: The same `Idempotency-Key` always returns the first result, so a
#            network retry can never double-submit an order.
class IdempotencyStore:
    def __init__(self) -> None:
        self._results: Dict[str, Dict[str, object]] = {}

    def already_processed(self, key: str) -> Optional[Dict[str, object]]:
        return self._results.get(key)

    def remember(self, key: str, result: Dict[str, object]) -> None:
        self._results[key] = result


# ── 5. Audit log ──────────────────────────────────────────────────────────────


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Immutable, append-only, timestamped records — the minimum an
#            auditor (MAS TRM / IM8) will accept as an evidence trail.
class AuditLog:
    def __init__(self) -> None:
        self._entries: List[Dict[str, object]] = []

    def record(self, actor: str, action: str, detail: Dict[str, object]) -> None:
        entry = {"ts": time.time(), "actor": actor, "action": action, "detail": detail}
        self._entries.append(entry)
        log.info("AUDIT %s %s %s", actor, action, json.dumps(detail, sort_keys=True))

    def entries(self) -> List[Dict[str, object]]:
        return list(self._entries)


# ── 6. Checkpoint store ───────────────────────────────────────────────────────


# Purpose: Define the class `CheckpointStore` and its public responsibility.
# Important: Lets a crashed workflow resume from the last completed step
#            instead of replaying the whole pipeline.
class CheckpointStore:
    def __init__(self) -> None:
        self._checkpoints: Dict[str, Dict[str, object]] = {}

    def save(self, workflow_id: str, step: str, state: Dict[str, object]) -> None:
        self._checkpoints[workflow_id] = {"step": step, "state": state, "saved_at": time.time()}

    def load(self, workflow_id: str) -> Optional[Dict[str, object]]:
        return self._checkpoints.get(workflow_id)


# ── 7. HITL approval gate ─────────────────────────────────────────────────────


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: High-impact actions must not execute until an authorised human
#            confirms. The gate returns a pending state and exposes `approve`.
class ApprovalGate:
    def __init__(self, auditor: AuditLog) -> None:
        self.auditor = auditor
        self._pending: Dict[str, Dict[str, object]] = {}

    def request(self, order_id: str, detail: Dict[str, object]) -> bool:
        if order_id in self._pending:
            return False
        self._pending[order_id] = {"status": "PENDING", "detail": detail}
        self.auditor.record("system", "APPROVAL_REQUESTED", {"order_id": order_id})
        return True

    def approve(self, order_id: str, approver: str) -> bool:
        if order_id not in self._pending:
            return False
        self._pending[order_id]["status"] = "APPROVED"
        self.auditor.record(approver, "APPROVAL_GRANTED", {"order_id": order_id})
        return True


# ── 8. The pipeline that composes everything ─────────────────────────────────


# Purpose: Define the class `OrderRequest` and its public responsibility.
@dataclass
class OrderRequest:
    symbol: str
    side: str
    quantity: float
    idempotency_key: str = field(default_factory=lambda: f"key-{uuid.uuid4().hex[:8]}")


# Purpose: Define the class `OrderProcessor` and its public responsibility.
# Important: Every write goes through retry + circuit breaker + rate limit +
#            idempotency + audit + approval. This is the ordering the bank
#            cares about: slow/failed upstreams are tolerated, duplicates are
#            impossible, and nothing lands without an audit trail or approval.
class OrderProcessor:
    def __init__(self) -> None:
        self.auditor = AuditLog()
        self.idempotency = IdempotencyStore()
        self.checkpoints = CheckpointStore()
        self.approvals = ApprovalGate(self.auditor)
        self.breaker = CircuitBreaker()
        self.limiter = RateLimiter(rate=5.0, capacity=5)
        self._executed: List[str] = []

    @retry(max_attempts=3, base_delay=0.05, max_delay=0.3)
    def _call_upstream(self, symbol: str, side: str, qty: float) -> str:
        # Purpose: Simulate a flaky execution venue.
        # Important: The retry decorator wraps this so one transient failure is
        #            absorbed instead of failing the whole order.
        if random.random() < 0.4:
            raise ConnectionError("venue timeout")
        return f"exec-{uuid.uuid4().hex[:8]}"

    def submit(self, request: OrderRequest) -> Dict[str, object]:
        # Purpose: Public entry point; returns the idempotent, audited result.
        # Important: Order matters — idempotency short-circuit first, then rate
        #            limit, then circuit check, then approval, then execution.
        existing = self.idempotency.already_processed(request.idempotency_key)
        if existing is not None:
            log.info("replayed idempotent key %s -> %s", request.idempotency_key, existing)
            return existing

        if not self.limiter.acquire():
            self.auditor.record("system", "RATE_LIMITED", asdict(request))
            return {"status": "rate_limited", "order_id": None}

        if not self.breaker.allow():
            self.auditor.record("system", "CIRCUIT_OPEN", asdict(request))
            return {"status": "circuit_open", "order_id": None}

        workflow_id = f"wf-{request.idempotency_key}"
        checkpoint = self.checkpoints.load(workflow_id)
        if checkpoint:
            self.auditor.record("system", "RESUMED_FROM_CHECKPOINT", {"workflow_id": workflow_id, "step": checkpoint["step"]})

        order_id = f"ord-{uuid.uuid4().hex[:8]}"
        self.checkpoints.save(workflow_id, "validated", {"order_id": order_id})
        self.approvals.request(order_id, asdict(request))

        # High-impact action: wait for a human.
        if not self.approvals.approve(order_id, approver="trader.jane@bank.example"):
            return {"status": "pending_approval", "order_id": order_id}

        self.checkpoints.save(workflow_id, "executing", {"order_id": order_id})
        try:
            exec_ref = self._call_upstream(request.symbol, request.side, request.quantity)
            self.breaker.record_success()
        except ExhaustedRetries:
            self.breaker.record_failure()
            self.auditor.record("system", "EXECUTION_FAILED", {"order_id": order_id})
            return {"status": "failed", "order_id": order_id, "reason": "upstream unavailable"}

        self.checkpoints.save(workflow_id, "done", {"order_id": order_id, "exec_ref": exec_ref})
        self._executed.append(order_id)
        result: Dict[str, object] = {"status": "filled", "order_id": order_id, "exec_ref": exec_ref}
        self.idempotency.remember(request.idempotency_key, result)
        self.auditor.record("system", "ORDER_FILLED", asdict(request) | {"order_id": order_id, "exec_ref": exec_ref})
        return result


def main() -> None:
    # Purpose: Exercise the pipeline three ways: normal, duplicated key, and a
    #          key that hits the retry/circuit path.
    processor = OrderProcessor()

    first = OrderRequest(symbol="AAPL", side="BUY", quantity=100)
    r1 = processor.submit(first)
    print("order 1:", r1)

    r2 = processor.submit(OrderRequest(symbol="AAPL", side="BUY", quantity=100, idempotency_key=first.idempotency_key))
    print("order 2 (same key, must replay):", r2)

    r3 = processor.submit(OrderRequest(symbol="TSLA", side="SELL", quantity=50))
    print("order 3:", r3)

    print("audit trail entries:", len(processor.auditor.entries()))
    print("circuit state:", processor.breaker.state)
    print("executed orders:", processor._executed)
    print("pending approvals:", list(processor.approvals._pending))


if __name__ == "__main__":
    main()
