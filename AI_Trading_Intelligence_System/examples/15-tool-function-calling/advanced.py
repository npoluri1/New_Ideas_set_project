# AUTO-DOCUMENTATION: logical comments: examples/15-tool-function-calling/advanced.py
# Purpose: Bank-grade tool/function-calling gateway: every invocation is
# schema-validated, rate-limited per (user, tool), protected by a circuit breaker,
# retried with exponential backoff when the failure is transient, deduplicated by
# request id (idempotency), gated behind human approval for high-risk tools, and
# written to a JSONL audit trail.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import json
import os
import random
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIT_PATH = os.path.join(HERE, "audit.jsonl")


# Purpose: Define the class `ToolResult` and its public responsibility.
# Important: retryable distinguishes transient failures (retry may help) from
# permanent ones; deduped marks an idempotent replay of a previous call.
@dataclass
class ToolResult:
    ok: bool
    data: Any = None
    error: str = ""
    retryable: bool = False
    tool: str = ""
    deduped: bool = False
    duration_ms: float = 0.0


# Purpose: Define the class `ToolSpec` and its public responsibility.
# Important: risk_tier and requires_approval drive governance; idempotent tools
# get request-level deduplication; retryable tells the gateway it may retry.
@dataclass
class ToolSpec:
    name: str
    description: str
    handler: Callable
    properties: Dict[str, str] = field(default_factory=dict)
    required: List[str] = field(default_factory=list)
    risk_tier: str = "low"
    requires_approval: bool = False
    rate_limit_per_minute: int = 60
    idempotent: bool = True
    retryable: bool = True


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: A failing dependency trips the breaker; while open, calls fail fast
# instead of hammering the failing service.
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, reset_timeout_s: float = 5.0):
        self.failure_threshold = failure_threshold
        self.reset_timeout_s = reset_timeout_s
        self._failures = 0
        self._opened_at = 0.0
        self.state = "closed"

    def allow(self) -> bool:
        if self.state == "open":
            if time.monotonic() - self._opened_at >= self.reset_timeout_s:
                self.state = "half_open"
                return True
            return False
        return True

    def record_success(self) -> None:
        self._failures = 0
        self.state = "closed"

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self.failure_threshold:
            self.state = "open"
            self._opened_at = time.monotonic()


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Exponential backoff with jitter; the attempt count bounds cost.
@dataclass
class RetryPolicy:
    max_attempts: int = 3
    base_delay_s: float = 0.05
    backoff_factor: float = 2.0
    jitter: float = 0.02

    def delay_for(self, attempt: int) -> float:
        return self.base_delay_s * (self.backoff_factor ** (attempt - 1)) + \
            random.uniform(0.0, self.jitter)


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Sliding-window per (user, tool) so one caller cannot exhaust a shared
# budget (each rapid re-call is counted against the window).
class RateLimiter:
    def __init__(self, window_s: float = 60.0):
        self.window_s = window_s
        self._hits: Dict[str, List[float]] = {}

    def allow(self, key: str, limit: int) -> bool:
        now = time.monotonic()
        bucket = self._hits.setdefault(key, [])
        bucket[:] = [t for t in bucket if now - t < self.window_s]
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Append-only JSONL, flushed per event; argument previews are masked at
# the gateway so secrets never reach the log (PDPA/IM8-friendly).
class AuditLog:
    def __init__(self, path: str = AUDIT_PATH):
        self.path = path
        self._fh = open(path, "a", encoding="utf-8")

    def record(self, event: Dict[str, Any]) -> None:
        event["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self._fh.write(json.dumps(event, default=str) + "\n")
        self._fh.flush()

    def close(self) -> None:
        self._fh.close()


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: High-risk tools are paused until a human approves the request id; an
# unapproved request simply never executes.
class ApprovalGate:
    def __init__(self):
        self._status: Dict[str, str] = {}

    def request(self, request_id: str) -> None:
        self._status.setdefault(request_id, "pending")

    def approve(self, request_id: str) -> None:
        self._status[request_id] = "approved"

    def is_approved(self, request_id: str) -> bool:
        return self._status.get(request_id) == "approved"


# Purpose: Define the class `ToolGateway` and its public responsibility.
# Important: The single execution surface: allowlist -> schema -> rate limit ->
# breaker -> approval -> retry -> audit -> idempotent cache. No other path exists.
class ToolGateway:
    def __init__(self):
        self.tools: Dict[str, ToolSpec] = {}
        self.breaker = CircuitBreaker()
        self.retry = RetryPolicy()
        self.rate = RateLimiter()
        self.approvals = ApprovalGate()
        self.audit = AuditLog()
        self._idempotency: Dict[str, ToolResult] = {}

    def register(self, spec: ToolSpec) -> None:
        self.tools[spec.name] = spec

    def call(self, request_id: str, user_ref: str, name: str,
             arguments: Optional[Dict[str, Any]] = None) -> ToolResult:
        start = time.monotonic()
        spec = self.tools.get(name)
        if spec is None:
            return ToolResult(False, error=f"tool '{name}' not registered", tool=name)

        # Idempotency: replay of an executed (request_id, tool) returns the
        # stored result instead of executing again (crash-safe retries).
        cache_key = f"{request_id}:{name}"
        if spec.idempotent and cache_key in self._idempotency:
            return self._idempotency[cache_key]

        args = dict(arguments or {})
        valid, message = self._validate(spec, args)
        if not valid:
            return ToolResult(False, error=message, tool=name)

        if not self.rate.allow(f"{user_ref}:{name}", spec.rate_limit_per_minute):
            self.audit.record({"event": "rate_limited", "tool": name,
                               "user": user_ref, "request": request_id})
            return ToolResult(False, error="rate limit exceeded", retryable=True, tool=name)

        # Human-in-the-loop gate for high-risk tools.
        if spec.requires_approval and not self.approvals.is_approved(request_id):
            self.approvals.request(request_id)
            self.audit.record({"event": "approval_requested", "tool": name,
                               "request": request_id, "user": user_ref})
            return ToolResult(False, error="awaiting human approval", tool=name,
                              retryable=True)

        if not self.breaker.allow():
            self.audit.record({"event": "circuit_open", "tool": name})
            return ToolResult(False, error="circuit open, failing fast", tool=name)

        attempt = 0
        while True:
            attempt += 1
            try:
                data = spec.handler(**args)
                self.breaker.record_success()
                result = ToolResult(True, data=data, tool=name,
                                    duration_ms=(time.monotonic() - start) * 1000)
                if spec.idempotent:
                    self._idempotency[cache_key] = result
                self.audit.record({"event": "tool_success", "tool": name,
                                   "request": request_id, "attempt": attempt})
                return result
            except Exception as exc:
                self.breaker.record_failure()
                self.audit.record({"event": "tool_failure", "tool": name,
                                   "request": request_id, "attempt": attempt,
                                   "error": str(exc)})
                if not spec.retryable or attempt >= self.retry.max_attempts:
                    return ToolResult(False, error=str(exc), retryable=spec.retryable,
                                      tool=name)
                time.sleep(self.retry.delay_for(attempt))

    def approve_and_retry(self, request_id: str, user_ref: str, name: str,
                          arguments: Optional[Dict[str, Any]] = None) -> ToolResult:
        self.approvals.approve(request_id)
        self.audit.record({"event": "approval_granted", "tool": name,
                           "request": request_id, "user": user_ref})
        return self.call(request_id, user_ref, name, arguments)

    def stats(self) -> Dict[str, Any]:
        return {"tools": len(self.tools), "cached": len(self._idempotency),
                "breaker": self.breaker.state}

    # ---- helpers -------------------------------------------------------------------
    def _validate(self, spec: ToolSpec, args: Dict[str, Any]) -> tuple:
        for key in args:
            if key not in spec.properties:
                return False, f"unknown argument '{key}' for tool '{spec.name}'"
        for key in spec.required:
            if key not in args or args[key] is None:
                return False, f"missing required argument '{key}' for tool '{spec.name}'"
        for key, typ in spec.properties.items():
            if key in args:
                try:
                    args[key] = self._coerce(args[key], typ)
                except ValueError:
                    return False, f"argument '{key}' must be {typ} for tool '{spec.name}'"
        return True, ""

    @staticmethod
    def _coerce(value: Any, typ: str) -> Any:
        if typ == "int":
            return int(value)
        if typ in ("float", "number"):
            return float(value)
        if typ == "bool":
            return str(value).lower() in ("1", "true", "yes")
        if typ == "str":
            return str(value)
        raise ValueError(f"unsupported schema type '{typ}'")


# Purpose: Define the class `QuoteService` and its public responsibility.
# Important: External feed stand-in; transient first failure demonstrates retry,
# persistent failure demonstrates the circuit breaker.
class QuoteService:
    def __init__(self):
        self._failed_once: set = set()
        self._persistent_fail: set = set()

    def quote(self, symbol: str) -> Dict[str, Any]:
        if symbol in self._persistent_fail:
            raise RuntimeError("feed down (persistent)")
        if symbol not in self._failed_once:
            self._failed_once.add(symbol)
            raise RuntimeError("feed timeout (transient)")
        return {"symbol": symbol, "price": 150.25}

    def mark_persistent_failure(self, symbol: str) -> None:
        self._persistent_fail.add(symbol)


# Purpose: Define the class `OrderBook` and its public responsibility.
# Important: High-impact side-effect store; apply() is idempotent by key so a
# replayed approved order can never double-fill.
class OrderBook:
    def __init__(self):
        self._orders: Dict[str, Dict[str, Any]] = {}

    def place(self, key: str, symbol: str, quantity: int) -> Dict[str, Any]:
        if key in self._orders:
            return {"deduped": True, "order": self._orders[key]}
        order = {"key": key, "symbol": symbol, "quantity": quantity,
                 "status": "filled", "ts": time.time()}
        self._orders[key] = order
        return {"deduped": False, "order": order}

    def total_orders(self) -> int:
        return len(self._orders)


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point demonstrating retry, idempotent replay, HITL approval,
# the circuit breaker, and rate limiting through one governed gateway.
def main() -> None:
    gateway = ToolGateway()
    quotes = QuoteService()
    orders = OrderBook()

    gateway.register(ToolSpec("fetch_quote", "read market quote", quotes.quote,
                              properties={"symbol": "str"}, required=["symbol"],
                              risk_tier="low", rate_limit_per_minute=3))
    gateway.register(ToolSpec("place_order", "submit a buy order", orders.place,
                              properties={"symbol": "str", "quantity": "int"},
                              required=["symbol", "quantity"],
                              risk_tier="high", requires_approval=True,
                              rate_limit_per_minute=2, retryable=False))

    req = f"req_{uuid.uuid4().hex[:8]}"
    # 1) Transient failure is retried with backoff, then succeeds.
    r1 = gateway.call(req, "alice", "fetch_quote", {"symbol": "AAPL"})
    print(f"fetch_quote (retried): ok={r1.ok} data={r1.data}")

    # 2) Idempotent replay returns the cached result without re-executing.
    r1b = gateway.call(req, "alice", "fetch_quote", {"symbol": "AAPL"})
    print(f"fetch_quote replay: deduped-cache-hit={r1b is r1}")

    # 3) High-risk order pauses for human approval, then executes once.
    req2 = f"req_{uuid.uuid4().hex[:8]}"
    r2 = gateway.call(req2, "bob", "place_order", {"symbol": "AAPL", "quantity": 100})
    print(f"place_order before approval: ok={r2.ok} error={r2.error}")
    r2b = gateway.approve_and_retry(req2, "bob", "place_order",
                                    {"symbol": "AAPL", "quantity": 100})
    print(f"place_order after approval: ok={r2b.ok} data={r2b.data}")
    # Replaying the SAME request id must not double-fill.
    gateway.approve_and_retry(req2, "bob", "place_order",
                              {"symbol": "AAPL", "quantity": 100})
    print(f"orders in book after replay: {orders.total_orders()} (expected 1)")

    # 4) Persistent failure trips the circuit breaker; the next call fails fast.
    quotes.mark_persistent_failure("BADCO")
    r3 = gateway.call(f"req_{uuid.uuid4().hex[:8]}", "carol", "fetch_quote", {"symbol": "BADCO"})
    print(f"fetch_quote persistent: ok={r3.ok} breaker={gateway.breaker.state}")
    r4 = gateway.call(f"req_{uuid.uuid4().hex[:8]}", "dave", "fetch_quote", {"symbol": "GOOD"})
    print(f"fetch_quote while open: ok={r4.ok} error={r4.error}")

    # 5) Rate limiting: 4 rapid calls against a window limit of 3.
    outcomes = []
    for _ in range(4):
        r = gateway.call(f"req_{uuid.uuid4().hex[:8]}", "eve", "fetch_quote", {"symbol": "MSFT"})
        outcomes.append(r.ok)
    print(f"4 rapid fetch_quote calls ok={outcomes} (limit 3/min)")

    print(f"Gateway stats: {gateway.stats()}")
    gateway.audit.close()
    print(f"Audit trail: {AUDIT_PATH}")


if __name__ == "__main__":
    main()
