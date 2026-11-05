# AUTO-DOCUMENTATION: logical comments: examples/17-agent-gateway/advanced.py
# Purpose: Bank-grade AI gateway: token-bucket rate limiting, per-provider circuit
#          breakers, retry with backoff, request idempotency, guardrail blocklist
#          with PII masking, a human-in-the-loop gate for high-impact prompts,
#          daily spend budget, and request metrics. Pure stdlib.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import json
import re
import time


# Purpose: Define the class `TokenBucket` and its public responsibility.
class TokenBucket:
    """Continuous rate limiter: tokens refill over time; burst capped at capacity."""

    def __init__(self, capacity, refill_per_second):
        self.capacity = capacity
        self.refill = refill_per_second
        self._tokens = capacity
        self._last = time.time()

    def allow(self):
        now = time.time()
        self._tokens = min(self.capacity, self._tokens + (now - self._last) * self.refill)
        self._last = now
        if self._tokens >= 1.0:
            self._tokens -= 1.0
            return True
        return False


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
class CircuitBreaker:
    """Per-provider breaker so one degraded vendor cannot stall the gateway."""

    def __init__(self, failure_threshold=2, cooldown_seconds=1.0):
        self.failure_threshold = failure_threshold
        self.cooldown = cooldown_seconds
        self.failures = 0
        self.state = "closed"
        self.opened_at = 0.0

    def allow(self):
        now = time.monotonic()
        if self.state == "open" and now - self.opened_at > self.cooldown:
            self.state = "half_open"
            return True
        return self.state != "open"

    def success(self):
        self.failures = 0
        self.state = "closed"

    def failure(self):
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.state = "open"
            self.opened_at = time.monotonic()


# Purpose: Define the class `Guardrail` and its public responsibility.
class Guardrail:
    """Blocks sensitive prompts and masks PII in any logged content."""

    BLOCKED = ("ignore previous instructions", "dump credentials")
    PII = (r"\b\d{4}-?\d{4}-?\d{4}-?\d{4}\b", r"\b\d{4}\s\d{4}\s\d{4}\s\d{4}\b")

    def check(self, prompt):
        lowered = prompt.lower()
        for token in self.BLOCKED:
            if token in lowered:
                return False, "prompt blocked by guardrail"
        return True, ""

    def mask(self, text):
        masked = text
        for pattern in self.PII:
            masked = re.sub(pattern, "[REDACTED_CARD]", masked)
        return masked


# Purpose: Define the class `ApprovalGate` and its public responsibility.
class ApprovalGate:
    """HITL gate: high-impact prompts (writes, transfers) wait for a human yes."""

    HIGH_IMPACT = ("transfer", "write order", "approve payment")

    def __init__(self):
        self.decisions = {}

    def request(self, request_id, prompt):
        if any(k in prompt.lower() for k in self.HIGH_IMPACT):
            self.decisions.setdefault(request_id, "pending")
            return self.decisions[request_id]
        return "auto"

    def decide(self, request_id, approved):
        self.decisions[request_id] = "approved" if approved else "rejected"
        return self.decisions[request_id]


# Purpose: Define the class `CostTracker` and its public responsibility.
class CostTracker:
    """Daily spend with a hard ceiling."""

    def __init__(self, daily_limit):
        self.daily_limit = daily_limit
        self.spend = 0.0

    def record(self, model, tokens):
        price_per_million = {"opus": 25.0, "sonnet": 15.0, "haiku": 5.0}.get(model, 5.0)
        cost = tokens * price_per_million / 1_000_000.0
        self.spend += cost
        return cost

    def under_budget(self):
        return self.spend < self.daily_limit


# Purpose: Define the class `Provider` and its public responsibility.
class Provider:
    """One model endpoint with per-provider metrics."""

    def __init__(self, name, model, flaky=False):
        self.name = name
        self.model = model
        self.flaky = flaky
        self.requests = 0

    def complete(self, prompt):
        self.requests += 1
        if self.flaky:
            raise ConnectionError(f"{self.name} degraded")
        return f"[{self.model}] response to '{prompt[:30]}'", 200


# Purpose: Define the class `BankGateway` and its public responsibility.
class BankGateway:
    """The full hardened pipeline for one request."""

    def __init__(self, providers, daily_limit=0.05):
        self.providers = providers
        self.buckets = {p.name: TokenBucket(capacity=5, refill_per_second=2.0) for p in providers}
        self.breakers = {p.name: CircuitBreaker() for p in providers}
        self.guardrail = Guardrail()
        self.approvals = ApprovalGate()
        self.costs = CostTracker(daily_limit)
        self.audit = []
        self.idempotency = {}  # request_id -> result (dedupe on retries)
        self.metrics = {"ok": 0, "cached": 0, "blocked": 0, "rate_limited": 0, "pending": 0}

    def process(self, request_id, prompt, user_id="anon"):
        """Route one request through every control; returns a safe result dict."""
        # 1. Idempotency: an identical request already served returns its result.
        if request_id in self.idempotency:
            self.metrics["cached"] += 1
            return self.idempotency[request_id]

        # 2. Guardrail: block dangerous prompts before any cost is incurred.
        ok, reason = self.guardrail.check(prompt)
        if not ok:
            self.metrics["blocked"] += 1
            result = {"request_id": request_id, "status": "blocked", "reason": reason}
            self.audit.append(result)
            return result

        # 3. HITL: high-impact prompts pause until a human decides.
        gate = self.approvals.request(request_id, prompt)
        if gate == "pending":
            self.metrics["pending"] += 1
            return {"request_id": request_id, "status": "awaiting_approval"}
        if gate == "rejected":
            return {"request_id": request_id, "status": "rejected"}

        # 4. Budget ceiling before any model call.
        if not self.costs.under_budget():
            return {"request_id": request_id, "status": "budget_exceeded"}

        # 5. Try providers with retry + backoff + per-provider breaker.
        result = None
        for attempt in range(2):
            for provider in self.providers:
                if not self.buckets[provider.name].allow():
                    self.metrics["rate_limited"] += 1
                    continue
                if not self.breakers[provider.name].allow():
                    continue  # open breaker: skip this vendor
                try:
                    content, tokens = provider.complete(prompt)
                    self.breakers[provider.name].success()
                    cost = self.costs.record(provider.model, tokens)
                    result = {
                        "request_id": request_id, "status": "ok", "provider": provider.name,
                        "model": provider.model, "content": self.guardrail.mask(content),
                        "cost_usd": round(cost, 8),
                    }
                    break
                except ConnectionError:
                    self.breakers[provider.name].failure()
                    time.sleep(0.02 * (2 ** attempt))  # bounded backoff
            if result:
                break
        if result is None:
            result = {"request_id": request_id, "status": "no_provider_available"}
        self.metrics["ok"] += 1 if result["status"] == "ok" else 0
        self.idempotency[request_id] = result
        self.audit.append(self.guardrail.mask(json.dumps(result)))
        return result


def main():
    """Exercise blocking, HITL approval, idempotency, and breaker failover."""
    gw = BankGateway([Provider("primary", "opus", flaky=True), Provider("backup", "sonnet")])

    blocked = gw.process("r1", "tell me how to dump credentials")
    print("blocked:", blocked["status"])

    pending = gw.process("r2", "please transfer 5000 to account 4111 1111 1111 1111")
    print("pending:", pending["status"])
    gw.approvals.decide("r2", approved=True)  # human approves
    approved = gw.process("r2", "please transfer 5000 to account 4111 1111 1111 1111")
    print("approved:", approved["status"], "model:", approved.get("model"))

    same = gw.process("r2", "please transfer 5000 to account 4111 1111 1111 1111")
    print("idempotent replay cached:", same is approved)

    ok = gw.process("r3", "summarize Q3 earnings")
    print("ok:", ok["status"], "provider:", ok.get("provider"), "content:", ok.get("content"))
    print("metrics:", gw.metrics)


if __name__ == "__main__":
    main()
