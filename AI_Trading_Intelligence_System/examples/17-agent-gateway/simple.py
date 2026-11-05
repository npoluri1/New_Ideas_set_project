# AUTO-DOCUMENTATION: logical comments: examples/17-agent-gateway/simple.py
# Purpose: Minimal AI gateway pipeline: rate limit -> cache -> model routing by
#          prompt type -> cost accounting, all in pure stdlib. Mirrors the
#          request path of src/core/gateway.py::AIGateway.process.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import hashlib
import time


# Purpose: Define the class `RateLimiter` and its public responsibility.
class RateLimiter:
    """Fixed-window limiter: at most `limit` calls per user per window."""

    def __init__(self, limit, window_seconds):
        self.limit = limit
        self.window = window_seconds
        self._hits = {}

    def allow(self, user_id):
        now = time.time()
        cutoff = now - self.window
        self._hits[user_id] = [t for t in self._hits.get(user_id, []) if t > cutoff]
        if len(self._hits[user_id]) >= self.limit:
            return False
        self._hits[user_id].append(now)
        return True


# Purpose: Define the class `ResponseCache` and its public responsibility.
class ResponseCache:
    """TTL cache keyed by a hash of (prompt, model)."""

    def __init__(self, ttl_seconds):
        self.ttl = ttl_seconds
        self._entries = {}

    def _key(self, prompt, model):
        return hashlib.sha256(f"{prompt}:{model}".encode()).hexdigest()[:24]

    def get(self, prompt, model):
        key = self._key(prompt, model)
        entry = self._entries.get(key)
        if entry and time.time() - entry["ts"] <= self.ttl:
            return entry["content"]
        self._entries.pop(key, None)
        return None

    def put(self, prompt, model, content):
        self._entries[self._key(prompt, model)] = {"content": content, "ts": time.time()}


# Purpose: Define the class `ModelRouter` and its public responsibility.
class ModelRouter:
    """Route by prompt type: cheap models for simple work, expensive for hard."""

    # prompt type -> (model, price per 1M tokens)
    ROUTES = {
        "simple": ("sonnet", 3.0),
        "reasoning": ("opus", 25.0),
        "analysis": ("opus", 25.0),
        "summarize": ("sonnet", 3.0),
    }

    def route(self, prompt_type):
        return self.ROUTES.get(prompt_type, ("haiku", 1.0))


# Purpose: Define the class `CostLedger` and its public responsibility.
class CostLedger:
    """Accumulates spend per model; the daily-budget check reads it."""

    def __init__(self):
        self.spend = 0.0

    def record(self, model, price_per_million, tokens):
        cost = tokens * price_per_million / 1_000_000.0
        self.spend += cost
        return cost


# Purpose: Define the class `Gateway` and its public responsibility.
class Gateway:
    """Pipeline: rate limit -> cache -> route -> mock LLM -> cost accounting."""

    def __init__(self, daily_budget=10.0):
        self.limiter = RateLimiter(limit=5, window_seconds=60)
        self.cache = ResponseCache(ttl_seconds=60)
        self.router = ModelRouter()
        self.ledger = CostLedger()
        self.daily_budget = daily_budget

    def process(self, prompt, prompt_type, user_id="anonymous"):
        """Run one request through the pipeline and return the response dict."""
        if not self.limiter.allow(user_id):
            return {"content": "rate limited", "status": "rate_limited"}
        if self.ledger.spend >= self.daily_budget:
            return {"content": "daily budget reached", "status": "budget_exceeded"}

        model, price = self.router.route(prompt_type)
        cached = self.cache.get(prompt, model)
        if cached is not None:
            return {"content": cached, "model": model, "status": "cached"}

        content = f"[{model}] mock answer to: {prompt[:40]}"
        tokens = 150
        cost = self.ledger.record(model, price, tokens)
        self.cache.put(prompt, model, content)
        return {"content": content, "model": model, "status": "ok",
                "cost_usd": round(cost, 6), "daily_spend": round(self.ledger.spend, 4)}


def main():
    """Exercise the pipeline: a cache hit, a reasoning call, then a rate limit."""
    gw = Gateway(daily_budget=10.0)
    r1 = gw.process("what is 2+2", "simple", user_id="alice")
    r2 = gw.process("what is 2+2", "simple", user_id="alice")   # cache hit
    r3 = gw.process("derive a valuation model", "reasoning", user_id="alice")
    print("r1:", r1["status"], r1["model"])
    print("r2:", r2["status"], "(cached:", r2["content"] == r1["content"], ")")
    print("r3:", r3["status"], r3["model"], "cost:", r3["cost_usd"])
    for i in range(5):
        gw.process("more", "simple", user_id="alice")
    rl = gw.process("still more", "simple", user_id="alice")
    print("after 7 calls:", rl["status"])


if __name__ == "__main__":
    main()
