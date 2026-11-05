# AUTO-DOCUMENTATION: logical comments: examples/17-agent-gateway/medium.py
# Purpose: Realistic AI gateway slice: multi-provider failover, TTL cache, per-user
#          rate limiting, cost tracking with a daily budget, and a JSON audit log,
#          all in pure stdlib. Mirrors src/core/gateway.py.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import hashlib
import json
import os
import time


# Purpose: Define the function `safe_remove` and its public responsibility.
def safe_remove(path):
    """Delete a file, retrying briefly to ride out transient Windows locks."""
    for _ in range(5):
        try:
            os.remove(path)
            return
        except FileNotFoundError:
            return
        except PermissionError:
            time.sleep(0.05)


# Purpose: Define the class `GatewayConfig` and its public responsibility.
class GatewayConfig:
    """Operational knobs: rate limits, cache TTL, daily spend budget."""

    def __init__(self, rate_limit=4, rate_window=60, cache_ttl=120, daily_budget=5.0,
                 audit_path="gateway_audit.jsonl"):
        self.rate_limit = rate_limit
        self.rate_window = rate_window
        self.cache_ttl = cache_ttl
        self.daily_budget = daily_budget
        self.audit_path = audit_path


# Purpose: Define the class `Provider` and its public responsibility.
class Provider:
    """Abstraction over one model provider; cost is USD per million tokens."""

    def __init__(self, name, model, input_price, output_price, available=True, flaky=False):
        self.name = name
        self.model = model
        self.input_price = input_price
        self.output_price = output_price
        self.available = available
        self.flaky = flaky
        self.failures = 0

    def is_available(self):
        return self.available

    def complete(self, prompt):
        """Mock completion; flaky providers throw to exercise failover."""
        if self.flaky and self.failures < 2:
            self.failures += 1
            raise ConnectionError(f"{self.name} unavailable")
        tokens_in = len(prompt) // 4
        tokens_out = 80
        content = f"[{self.model}] grounded answer for: {prompt[:50]}"
        return content, tokens_in, tokens_out


# Purpose: Define the class `CostTracker` and its public responsibility.
class CostTracker:
    """Accumulates spend per day and enforces a daily budget (fail-closed)."""

    def __init__(self):
        self.daily_spend = 0.0

    def record(self, provider, tokens_in, tokens_out):
        cost = (tokens_in * provider.input_price + tokens_out * provider.output_price) / 1_000_000.0
        self.daily_spend += cost
        return cost

    def under_budget(self, limit):
        return self.daily_spend < limit


# Purpose: Define the class `RateLimiter` and its public responsibility.
class RateLimiter:
    """Per-user fixed-window rate limiter."""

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

    def usage(self, user_id):
        now = time.time()
        return len([t for t in self._hits.get(user_id, []) if now - t < self.window])


# Purpose: Define the class `ResponseCache` and its public responsibility.
class ResponseCache:
    """LRU TTL cache for identical prompts."""

    def __init__(self, ttl_seconds, max_entries=100):
        self.ttl = ttl_seconds
        self.max_entries = max_entries
        self._cache = {}
        self._order = []

    def get(self, prompt, model):
        key = hashlib.sha256(f"{prompt}:{model}".encode()).hexdigest()[:20]
        entry = self._cache.get(key)
        if not entry:
            return None, key
        if time.time() - entry["ts"] > self.ttl:
            self._cache.pop(key, None)
            self._order.remove(key)
            return None, key
        return entry["content"], key

    def put(self, key, content):
        if len(self._cache) >= self.max_entries and key not in self._cache:
            oldest = self._order.pop(0)
            self._cache.pop(oldest, None)
        self._cache[key] = {"content": content, "ts": time.time()}
        if key not in self._order:
            self._order.append(key)


# Purpose: Define the class `AuditLog` and its public responsibility.
class AuditLog:
    """Append-only JSONL audit of every request and its outcome."""

    def __init__(self, path):
        self.path = path

    def write(self, event):
        event["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, sort_keys=True) + "\n")


# Purpose: Define the class `Gateway` and its public responsibility.
class Gateway:
    """Central control layer: rate limit -> budget -> cache -> failover -> cost."""

    def __init__(self, config, providers):
        self.config = config
        self.providers = providers
        self.limiter = RateLimiter(config.rate_limit, config.rate_window)
        self.cache = ResponseCache(config.cache_ttl)
        self.costs = CostTracker()
        self.audit = AuditLog(config.audit_path)

    def process(self, prompt, user_id):
        """Run a request through the full pipeline; returns a result dict."""
        request_id = hashlib.md5(f"{time.time_ns()}{user_id}{prompt}".encode()).hexdigest()[:12]
        if not self.limiter.allow(user_id):
            return self._done(request_id, user_id, "rate_limited", None, None)
        if not self.costs.under_budget(self.config.daily_budget):
            return self._done(request_id, user_id, "budget_exceeded", None, None)

        # Purpose: Try each provider in order until one succeeds (failover).
        for provider in self.providers:
            if not provider.is_available():
                continue
            try:
                cached, key = self.cache.get(prompt, provider.model)
                if cached is not None:
                    return self._done(request_id, user_id, "cached", provider, cached)
                content, tin, tout = provider.complete(prompt)
                cost = self.costs.record(provider, tin, tout)
                self.cache.put(key, content)
                return self._done(request_id, user_id, "ok", provider, content, cost)
            except ConnectionError:
                continue  # next provider

        return self._done(request_id, user_id, "no_provider_available", None, None)

    def _done(self, request_id, user_id, status, provider, content, cost=None):
        entry = {
            "request_id": request_id, "user_id": user_id, "status": status,
            "provider": provider.name if provider else None,
            "model": provider.model if provider else None,
            "cost_usd": round(cost, 8) if cost is not None else 0.0,
        }
        self.audit.write(entry)
        result = dict(entry)
        result["content"] = content
        return result

    def stats(self):
        return {
            "daily_spend_usd": round(self.costs.daily_spend, 6),
            "rate_usage": {u: self.limiter.usage(u) for u in set(self.limiter._hits)},
            "cache_entries": len(self.cache._cache),
        }


def main():
    """Route requests across providers, trigger a failover, and hit the budget."""
    config = GatewayConfig(daily_budget=0.02)
    providers = [
        Provider("opus", "claude-opus", 5.0, 25.0, available=True, flaky=True),
        Provider("sonnet", "claude-sonnet", 3.0, 15.0, available=True),
    ]
    gw = Gateway(config, providers)
    safe_remove(config.audit_path)

    r1 = gw.process("analyze the yield curve", "alice")
    print("r1:", r1["status"], r1.get("model"), "cost:", r1.get("cost_usd"))
    r2 = gw.process("analyze the yield curve", "alice")  # opus flaked once -> fails over
    print("r2:", r2["status"], r2.get("model"))
    for i in range(6):
        gw.process(f"hello request {i}", "bob")  # exhaust bob's rate limit
    r3 = gw.process("one more", "bob")
    print("r3 after 7 calls:", r3["status"])
    print("stats:", gw.stats())
    safe_remove(config.audit_path)


if __name__ == "__main__":
    main()
