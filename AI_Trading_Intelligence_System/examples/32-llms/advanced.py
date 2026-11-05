# AUTO-DOCUMENTATION: logical comments: examples/32-llms/advanced.py
# Purpose: Production-shaped LLM gateway for a bank: provider abstraction with
#          automatic failover, retry + exponential backoff, circuit breaker,
#          token-bucket rate limiting, idempotency by request hash, HITL
#          approval for high-risk prompt categories, cost tracking, and an
#          audit trail. Mirrors src/core/gateway.py + src/llm/provider.py.
# Execution guide: primitives first (retry/breaker/rate/audit), then providers,
#          then LLMGateway, then main() exercising failover, replay, gate, cost.
from __future__ import annotations

import hashlib
import json
import os
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

HIGH_RISK = {"pii", "trade-order", "market-impact"}


# Purpose: Define the dataclass `GatewayRequest` and its public responsibility.
# Important: `category` drives the HITL gate; `idempotency_key` lets callers
#            replay safely; `budget_usd` caps cost per call.
@dataclass
class GatewayRequest:
    prompt: str
    category: str = "generic"
    temperature: float = 0.4
    idempotency_key: str = ""
    budget_usd: float = 0.10


@dataclass
class GatewayResponse:
    provider: str
    text: str
    cached: bool = False
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    events: List[str] = field(default_factory=list)


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Exponentially backs off only for transient errors; permanent
#            failures are raised immediately so the caller can fail over.
class RetryPolicy:
    def __init__(self, max_attempts: int = 3, base_delay: float = 0.02):
        self.max_attempts = max_attempts
        self.base_delay = base_delay

    def run(self, fn: Callable[[], str]) -> str:
        attempt = 0
        while True:
            try:
                return fn()
            except (ConnectionError, TimeoutError, OSError):
                attempt += 1
                if attempt >= self.max_attempts:
                    raise
                time.sleep(self.base_delay * (2 ** (attempt - 1)))


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: After `threshold` consecutive failures the breaker opens and fast-
#            fails; a trial call after `cooldown` re-checks provider health.
class CircuitBreaker:
    def __init__(self, threshold: int = 3, cooldown: float = 1.0):
        self.threshold = threshold
        self.cooldown = cooldown
        self.failures = 0
        self.open_until = 0.0

    def allow(self) -> bool:
        if time.time() < self.open_until:
            return False
        return True

    def record_success(self) -> None:
        self.failures = 0

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.threshold:
            self.open_until = time.time() + self.cooldown


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Token-bucket: `capacity` tokens refill at `rate` per second; each
#            call consumes one token and is rejected while the bucket is empty.
class RateLimiter:
    def __init__(self, capacity: int = 5, rate: float = 10.0):
        self.capacity = float(capacity)
        self.rate = rate
        self.tokens = float(capacity)
        self.updated = time.time()

    def acquire(self) -> bool:
        now = time.time()
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if self.tokens < 1.0:
            return False
        self.tokens -= 1.0
        return True


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Every decision (allowed, replayed, gated, approved, failed) is
#            appended with a timestamp so the trail is complete and immutable
#            in practice; this is the MAS audit trail in miniature.
class AuditLog:
    def __init__(self) -> None:
        self.events: List[Dict[str, Any]] = []

    def record(self, event: Dict[str, Any]) -> None:
        self.events.append({"ts": time.time(), **event})

    def to_json(self) -> str:
        return json.dumps(self.events, indent=2)


# Purpose: Define the class `PromptGuard` and its public responsibility.
# Important: HITL gate: requests in HIGH_RISK categories are parked pending
#            approval; the approve() call records who approved what, which is
#            what regulators require for high-impact LLM actions.
class PromptGuard:
    def __init__(self) -> None:
        self.pending: Dict[str, Dict[str, Any]] = {}
        self.approved: Dict[str, str] = {}

    def check(self, request: GatewayRequest) -> str:
        if request.category in HIGH_RISK:
            key = self._key(request)
            if key in self.approved:
                return "approved"
            self.pending.setdefault(key, {"request": request, "approver": None})
            return "awaiting_approval"
        return "allowed"
    def approve(self, request: GatewayRequest, approver: str) -> str:
        if approver not in ("compliance_officer", "model_risk_officer"):
            return "approval_required"
        key = self._key(request)
        if key not in self.pending:
            raise KeyError("no pending request for this prompt")
        self.approved[key] = approver
        self.pending.pop(key, None)
        return "approved"

    @staticmethod
    def _key(request: GatewayRequest) -> str:
        return hashlib.sha256(request.prompt.encode("utf-8")).hexdigest()[:16]


# Purpose: Define the class `CostTracker` and its public responsibility.
# Important: Approximates tokens (chars/4) and applies a per-1K-token rate per
#            provider; a simple way to surface that LLM calls cost money.
class CostTracker:
    def __init__(self, price_per_1k: float = 0.01):
        self.price_per_1k = price_per_1k
        self.total_usd = 0.0

    def cost(self, text: str) -> float:
        tokens = len(text) / 4.0
        return round(tokens / 1000.0 * self.price_per_1k, 6)


# Purpose: Define the class `MockProvider` and its public responsibility.
# Important: A fake model endpoint. `fail_on` makes the primary provider raise
#            transient errors for some prompts so main() can demo failover.
class MockProvider:
    def __init__(self, name: str, fail_on: Optional[set] = None, flakiness: float = 0.0, seed: int = 0):
        self.name = name
        self.fail_on = fail_on or set()
        self.flakiness = flakiness
        self.rng = random.Random(seed)

    def complete(self, prompt: str, temperature: float) -> str:
        if any(tag in prompt.lower() for tag in self.fail_on) or self.rng.random() < self.flakiness:
            raise ConnectionError(f"{self.name} upstream unavailable")
        if "summary" in prompt.lower():
            return f"[{self.name}] executive summary for: {prompt[:40]}..."
        return f"[{self.name}] reasoned response to: {prompt[:40]}..."


# Purpose: Define the class `LLMGateway` and its public responsibility.
# Important: Orchestrates the whole request path in one place so callers get a
#            single surface: gate -> dedupe -> throttle -> provider with retry
#            and failover -> audit + cost. This is the enterprise pattern.
class LLMGateway:
    def __init__(self, primary: MockProvider, fallback: MockProvider, model_path: Optional[str] = None):
        self.primary = primary
        self.fallback = fallback
        self.retry = RetryPolicy()
        self.breaker = CircuitBreaker()
        self.rate = RateLimiter(capacity=8, rate=20.0)
        self.audit = AuditLog()
        self.guard = PromptGuard()
        self.cost = CostTracker()
        self.cache: Dict[str, GatewayResponse] = {}
        self.model_path = model_path

    def complete(self, request: GatewayRequest) -> GatewayResponse:
        # Purpose: Public entry point; returns a GatewayResponse and records the
        #          whole lifecycle in the audit log.
        start = time.time()
        events: List[str] = []

        gate = self.guard.check(request)
        if gate == "awaiting_approval":
            events.append("gated:awaiting_approval")
            self.audit.record({"event": "gate", "category": request.category, "result": gate})
            resp = GatewayResponse(provider="gate", text="", events=events)
            resp.cost_usd = 0.0
            resp.latency_ms = round((time.time() - start) * 1000, 2)
            return resp
        if gate == "approved":
            events.append("gated:approved")
            self.audit.record({"event": "gate", "category": request.category, "result": gate})

        key = request.idempotency_key or hashlib.sha256(request.prompt.encode("utf-8")).hexdigest()[:16]
        if key in self.cache:
            cached = self.cache[key]
            events.append("replayed:idempotent")
            self.audit.record({"event": "replay", "key": key})
            return GatewayResponse(provider=cached.provider, text=cached.text, cached=True,
                                   cost_usd=cached.cost_usd, latency_ms=0.0, events=events)

        if not self.rate.acquire():
            events.append("rejected:rate_limited")
            self.audit.record({"event": "rate_limit", "key": key})
            return GatewayResponse(provider="gate", text="", events=events)

        if not self.breaker.allow():
            events.append("rejected:circuit_open")
            self.audit.record({"event": "circuit_open", "key": key})
            return GatewayResponse(provider="gate", text="", events=events)

        # Purpose: Pre-flight budget check. Cost is estimated from the prompt
        #          length before any provider call so a runaway spend is
        #          rejected up front rather than billed after the fact.
        est_cost = self.cost.cost(request.prompt)
        if est_cost > request.budget_usd and request.budget_usd > 0:
            events.append("rejected:cost_cap")
            self.audit.record({"event": "cost_cap", "key": key, "est_usd": est_cost})
            return GatewayResponse(provider="gate", text="", events=events)

        # Purpose: Failover loop: try the primary provider under retry; if it
        #          gives up, fall through to the secondary provider.
        text = ""
        provider = self.primary
        try:
            text = self.retry.run(lambda: self.primary.complete(request.prompt, request.temperature))
            self.breaker.record_success()
        except (ConnectionError, TimeoutError, OSError):
            self.breaker.record_failure()
            events.append("failed_over:primary_down")
            provider = self.fallback
            text = self.fallback.complete(request.prompt, request.temperature)

        if len(text) == 0:
            raise ValueError("provider returned empty completion")

        cost = self.cost.cost(text)
        self.cost.total_usd += cost
        resp = GatewayResponse(provider=provider.name, text=text, cost_usd=cost,
                               latency_ms=round((time.time() - start) * 1000, 2), events=events)
        self.cache[key] = resp
        self.audit.record({"event": "complete", "key": key, "provider": provider.name, "cost_usd": cost})
        return resp

    def approve(self, request: GatewayRequest, approver: str) -> str:
        return self.guard.approve(request, approver)


def main() -> None:
    primary = MockProvider("tradesim-a", fail_on={"system down"}, flakiness=0.05, seed=1)
    fallback = MockProvider("tradesim-b", seed=2)
    gateway = LLMGateway(primary, fallback)

    # 1) Normal low-risk call.
    normal = gateway.complete(GatewayRequest("Summarize yesterday's credit risk position", category="research"))
    print(json.dumps({"call": "normal", "provider": normal.provider, "events": normal.events}, indent=2))

    # 2) Primary is flaky/down for this prompt -> transparent failover.
    risky = gateway.complete(GatewayRequest("Summary on the system down event", category="research"))
    print(json.dumps({"call": "failover", "provider": risky.provider, "events": risky.events}, indent=2))

    # 3) Identical request is served from the idempotency cache (no new cost).
    replay = gateway.complete(GatewayRequest("Summarize yesterday's credit risk position", category="research"))
    print(json.dumps({"call": "replay", "cached": replay.cached, "provider": replay.provider, "events": replay.events}, indent=2))

    # 4) High-risk category is gated for human approval.
    trade = GatewayRequest("Recommend a large sell order for the market impact", category="trade-order")
    gated = gateway.complete(trade)
    print(json.dumps({"call": "gated", "result": "awaiting_approval", "events": gated.events}, indent=2))

    # 5) Wrong approver is still blocked; the compliance officer approves, and
    #    only then does the trade-order prompt reach a provider.
    blocked = gateway.approve(trade, approver="auditor")
    approved = gateway.approve(trade, approver="compliance_officer")
    final = gateway.complete(trade)
    print(json.dumps({"call": "approved", "wrong_approver": blocked, "approved": approved,
                      "provider": final.provider, "events": final.events}, indent=2))

    # 6) A long prompt whose estimated cost exceeds its budget is rejected
    #    before any provider is contacted.
    oversized = gateway.complete(GatewayRequest("L" * 4000, category="research", budget_usd=0.00001))
    print(json.dumps({"call": "cost_cap", "events": oversized.events, "text": oversized.text}, indent=2))

    print(f"total cost tracked: ${gateway.cost.total_usd:.6f}; audit entries: {len(gateway.audit.events)}")


if __name__ == "__main__":
    main()
