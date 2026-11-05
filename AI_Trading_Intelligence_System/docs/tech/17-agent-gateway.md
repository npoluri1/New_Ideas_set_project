# 17. Agent Gateway — Deep Dive

**What it is:** The Agent Gateway is the *single chokepoint* every AI request must cross before it touches a model or a downstream system. It centralises the controls that banks cannot spread across individual agents: per-user rate limiting, response caching, model routing by task type, multi-provider failover, per-request cost accounting with a daily budget ceiling, guardrail enforcement with PII masking, and human-in-the-loop gates for high-impact prompts. Because every request funnels through one pipeline, governance is *structural* — a developer cannot forget to add a control, because the gateway adds it for them. This technology appears wherever the guide's checklist says "centralise model access", and it is what Multi-Provider LLM (guide §7) and Guardrails & Safety (§16) plug into.

---

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| **Frame** | Decide that a gateway is the right control surface | Enumerate consumers, model providers, cost centres, and which requests are high-impact | Consumer + provider inventory, request taxonomy | `prompts/enterprise-implementation-guide.md` §8 | Model-risk: no direct-to-model access allowed |
| **Discover** | Find every control point | Map rate limits per user, cache TTLs, daily budgets, guardrail rules, fallback chains | Control matrix + budget table | `src/core/gateway.py` `AIGateway` (237–386) | Cost control: daily budget fixed in design |
| **Design** | Design the pipeline stages and their order | Choose routing keys (prompt type / preference), cache keying, failure policy | Sequence diagram + key schema | `src/core/gateway.py` `ModelRouter` (200–232), `ResponseCache` (154–195) | IM8: stage order reviewed |
| **Build** | Implement the pipeline | Wire rate limit → budget → guardrails → route → cache → call → fallback → cost → log | `AIGateway.process` request path | `src/core/gateway.py` `process` (270–376) | MAS model-risk: fail-closed on every stage |
| **Validate** | Prove controls fire in order | Test rate limiting, budget cut-off, cache hits, fallback, blocklist | Test suite + pipeline reports | `tests/`, `pytest` | IM8 audit: evidence of failover and denial |
| **Release** | Expose the control plane | `/gateway/stats`, `/gateway/config`, `/gateway/cache/invalidate` | API endpoints | `src/api/gateway.py` (34–63) | PCI-DSS: config changes are audited |
| **Operate** | Monitor gateway health | Dashboards for cost, cache hit rate, provider failures, rate-limit denials | Stats + alerts | `AIGateway.stats` (`src/core/gateway.py:378`) | Model-risk: cost spikes alert finance |
| **Improve** | Tune budgets and routing | Adjust daily budget, rate limits, TTL from real traffic | Config tuning change | `src/api/gateway.py` `update_config` (43–53) | IM8: change management for gateway config |

---

## 2. How It Really Works — Internals

```
                     ┌───────────────────────────────────────────────┐
                     │               AIGateway.process                │
                     │  GatewayRequest (user_id, prompt, model_pref)  │
                     └───────────────────────┬───────────────────────┘
                                             ▼
              ┌──────────────────────────────────────────────────┐
              │  1. rate limit?   ──denied──►  rate_limit_exceeded│
              │  2. daily budget? ──denied──►  budget_exceeded     │
              │  3. guardrails?   ──blocked─►  blocked by guardrail│
              │  4. model_router.select_model( pref )              │
              │  5. cache hit?    ──hit───►  return cached         │
              │  6. handler(request, model) ──try──► success       │
              │     error ──► fallback provider ──► try again      │
              │  7. cost_tracker.calculate_cost(model, tokens)     │
              │  8. cache.put + request log + hooks                │
              └──────────────────────────────────────────────────┘
                                             │
                                             ▼
                          ┌─────────────── ModelHandler ───────────────┐
                          │  MultiProvider (src/llm/provider.py:212)   │
                          │  anthropic ─► openai ─► groq ─► local      │
                          └───────────────────────────────────────────┘
```

**Numbered request/data flow:**

1. A caller constructs a `GatewayRequest` (`src/core/gateway.py:31`) with `user_id`, `prompt`, optional model/provider preference, temperature, and priority, and calls `AIGateway.process(request, handler, guardrails)` (line 270).
2. **Request id** — if none is supplied, a gateway-generated id is minted from time + user (lines 277–278) so every log line and cache entry is traceable.
3. **Rate limit** — `RateLimiter.allow(user_id)` (line 129) prunes the per-user window and denies when the limit is reached, returning a `rate_limit_exceeded` response *before any spend* (lines 280–287).
4. **Budget** — `CostTracker.check_budget(daily_limit)` (line 114) compares today's accumulated spend against the daily ceiling; at or over the limit the request is refused (lines 289–296).
5. **Guardrails** — an optional guardrail callable is awaited; if it returns `passed=False`, the request is blocked with the guardrail's reason (lines 298–308). This is where PII masking and prompt-injection checks attach.
6. **Route** — `ModelRouter.select_model(preference, provider_pref)` (line 211) honours an explicit provider preference first, then a model preference, then a fixed provider priority `anthropic → openai → groq → local`, and finally falls back to `local` (lines 217–229).
7. **Cache** — `ResponseCache.get(prompt, model, temperature)` (line 167) hashes the triple into a key; a live TTL entry returns the cached `GatewayResponse` marked `cached=True` (lines 314–319).
8. **Call** — the `handler(request, model_info)` runs the actual provider call. On exception the gateway re-routes to the `local` fallback provider and marks `fallback_used=True` (lines 328–344).
9. **Cost** — `CostTracker.calculate_cost(model, input, output)` (line 85) prices the request from the `PRICING` table (lines 67–76), accruing per-model cost, tokens, request counts, and the daily total (lines 89–95).
10. **Cache + log + hooks** — the response is cached (line 351), a structured log entry is appended to `_request_log` (lines 353–368), and every registered hook is awaited (lines 370–374) so observability and cost-alert subsystems see each request.

**Core mechanism:** the gateway is a *serialised pipeline of cheap-to-cheap guards*. The cheapest checks (rate limit, budget) run before the expensive ones (model call), and every denial short-circuits before money is spent. Fail-closure is structural: if any guard cannot be evaluated, the request does not reach the model. Caching and failover sit *between* the guard layers and the provider, so identical traffic is absorbed before it hits a vendor and a degraded vendor never blocks the platform. Cost accounting is the last write, and it feeds both the budget check of the *next* request and the finance dashboards — the gateway is simultaneously a throttle, a broker, and a ledger.

**Failure modes:**

| Failure | What happens | Mitigation |
|---|---|---|
| User exceeds rate limit | Request denied before spend | Per-user fixed-window `RateLimiter` |
| Daily budget exhausted | All requests denied until reset | `CostTracker.check_budget` (fail-closed) |
| Primary provider down | `handler` raises; request falls back to `local` | Try/except around handler + fallback route |
| Malicious / injected prompt | Guardrail returns `passed=False`; request blocked | Guardrail stage before routing |
| Cache grows unbounded | LRU eviction trims to `max_entries` | `ResponseCache` LRU + TTL (line 184) |
| Hook fails | Exception swallowed; request still returns | Hook loop wrapped in `try/except` (line 373) |
| All providers unavailable | `no_provider_available` returned | `model_router` falls back to `local` |
| Config drift | Budget / limits changed via audited endpoint only | `update_config` (`src/api/gateway.py:43`) |

---

## 3. Repo Reference Implementation

**`src/core/gateway.py`** — the production AI gateway.

- `GatewayRequest` (line 31) / `GatewayResponse` (line 47): typed request/response contracts carrying `user_id`, `prompt`, `model`, `provider`, `tokens_used`, `cost_usd`, `cached`, `fallback_used`, `guardrails_passed`.
- `CostTracker` (line 64): the money ledger. `PRICING` table (67–76) maps model → input/output price per million tokens; `calculate_cost` (85) accrues per-model and daily totals; `check_budget` (114) is the fail-closed daily ceiling; `get_summary` (97) feeds finance dashboards.
- `RateLimiter` (line 121): fixed-window per-user limiter — `allow` (129) prunes stale hits then counts; `get_usage` (138) exposes remaining/reset for clients.
- `ResponseCache` (line 154): LRU + TTL cache keyed by SHA-256 of `(prompt, model, temperature)` — `get` (167), `put` (182), `invalidate` (190), `stats` (194).
- `ModelRouter` (line 200): provider/model selection. `PROVIDER_PRIORITY` (203) is the fallback order `anthropic → openai → groq → local`; `select_model` (211) honours explicit preferences first.
- `AIGateway` (line 237): the pipeline owner. `process` (270) runs rate limit → budget → guardrails → route → cache → handler → fallback → cost → log → hooks. `register_hook` (267) attaches observability; `stats` (378) aggregates cost/cache/limiter state.

**`src/llm/provider.py`** — the model-call surface the gateway drives.

- `LLMProvider` (line 25): the abstract provider contract.
- `LocalProvider` (line 185): deterministic, key-free provider used for offline/fallback execution.
- `MultiProvider` (line 212): ordered multi-vendor routing that pairs with `ModelRouter` for failover across Anthropic/OpenAI/Groq/local.

**`src/api/gateway.py`** — the control plane.

- `gateway_stats` (line 34): `GET /gateway/stats` — exposes `AIGateway.stats()`.
- `update_config` (line 43): `POST /gateway/config` — the only way to change `daily_budget`, `rate_limit_requests`, or `cache_ttl` at runtime.
- `invalidate_cache` (line 58): `POST /gateway/cache/invalidate` — emergency flush.

---

## 4. Level 1 — Basic · Simple Project

**What:** A single-function gateway pipeline — rate limit → cache → route by prompt type → cost accounting — with a daily budget, no third-party imports.

**Full code:**

```python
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
```

**What it teaches:**
- The pipeline order is deliberate: rate limit and budget checks run before routing, so denied requests cost nothing.
- Caching is keyed by `(prompt, model)` — the same prompt on a different model is a different cache entry.
- Routing by prompt type is how banks keep cheap work off expensive models: `simple`/`summarize` → sonnet, `reasoning`/`analysis` → opus.
- The daily budget is a running total checked on every request, so overspend is refused, never billed after the fact.

---

## 5. Level 2 — Medium · Medium Project

**What:** A multi-provider gateway with failover, LRU TTL caching, per-user rate limiting, cost tracking against a daily budget, and an append-only JSONL audit log.

**Architecture:**

```
GatewayConfig ──► Gateway ──► Provider chain (opus ─► sonnet)
    │                │  ▲            │
    │                ▼  └─ failover ─┘
    ├──► RateLimiter (per user)      CostTracker (daily budget)
    ├──► ResponseCache (LRU+TTL)     AuditLog (JSONL)
    └──────────────────────────────────────────► stats()
```

Modules: `GatewayConfig`, `Provider` (flaky simulation), `CostTracker`, `RateLimiter`, `ResponseCache`, `AuditLog`, `Gateway`.

**Code:**

```python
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
```

**What it teaches:**
- Failover is a *loop*, not an if: the gateway tries each provider in order until one completes, so a flaky primary degrades to a healthy secondary instead of failing.
- Every outcome — including `rate_limited` and `no_provider_available` — is written to the JSONL audit, so denial-of-service and vendor outages are reconstructible.
- Cost is priced per provider (`input_price`/`output_price` differ), and the daily ceiling is fail-closed: once reached, the gateway refuses rather than overspends.
- The audit entry is created once in `_done`, guaranteeing that every path out of `process` logs exactly one structured record.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A fully hardened gateway: token-bucket rate limiting, per-provider circuit breakers, retry with backoff, request idempotency, a guardrail blocklist with PII masking, a human-in-the-loop gate for high-impact prompts, a daily spend budget, and request metrics.

**Architecture:**

```
                           ┌─────────── Operator ───────────┐
                           │      HITL approval gate        │
                           ▼                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                        BankGateway.process                       │
│  1. idempotency?  2. guardrail block?  3. HITL gate?             │
│  4. daily budget?  5. per-provider: token bucket -> breaker ->   │
│     call -> retry/backoff (x2)                                   │
│  6. mask PII -> cache result -> metrics + audit                  │
└───┬───────────────┬───────────────┬───────────────┬──────────────┘
    ▼               ▼               ▼               ▼
 TokenBucket   CircuitBreaker    Guardrail      CostTracker
 (per provider) (per provider)   (blocklist+PII) (daily limit)
```

Modules: `TokenBucket`, `CircuitBreaker`, `Guardrail`, `ApprovalGate`, `CostTracker`, `Provider`, `BankGateway`.

**Key code:**

```python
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
```

**Compliance, cost & SLO:**
- **MAS model-risk / audit:** every denial, approval, and success is recorded (in-memory audit plus masked JSONL in the real system), and the idempotency ledger makes each request's outcome replayable for a post-mortem.
- **IM8 / change control:** the pipeline's order is fixed in code — idempotency → guardrail → HITL → budget → providers — and the approval policy (`HIGH_IMPACT`) is configuration a reviewer signs off on.
- **PDPA / PCI-DSS:** the guardrail blocklist rejects prompt-injection attempts before any spend; card-number patterns are masked (`[REDACTED_CARD]`) in every stored and logged payload, including provider responses.
- **Cost controls:** the daily budget is checked before any provider call; token buckets and circuit breakers stop a single client or vendor from driving spend.
- **SLO targets:** P99 gateway round-trip < 1 s with the primary provider healthy; 100% of high-impact prompts gated through `ApprovalGate`; zero card numbers ever written unmasked to logs.

**What it teaches:**
- Ordering is a security property: idempotency and guardrails run *before* the budget check so a blocked or replayed request never costs money.
- The circuit breaker is per-provider, so one degraded vendor is skipped without stalling the whole gateway.
- Idempotency dedupes retries: a client that re-sends a request id after a network blip gets the cached result instead of a second model call (or double side effect).
- High-impact prompts are a *gate*, not an error: the gateway returns `awaiting_approval` and the operator's decision unblocks the same request on the next attempt.
- Metrics track every control (`ok`, `cached`, `blocked`, `rate_limited`, `pending`), giving the operations team a per-stage picture of where traffic dies.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| **Scale** | One process, one user | Several providers, multiple users | Platform-wide gateway for many tenants and vendors |
| **Architecture** | rate → cache → route → cost | rate → budget → cache → failover → cost + audit | idempotency → guardrail → HITL → budget → bucket/breaker → call |
| **Dependencies** | `hashlib`, `time` (stdlib) | `hashlib`, `json`, `os`, `time` (stdlib) | `json`, `re`, `time` (stdlib; prod adds queue/cache/secret store) |
| **Latency** | Microseconds | Sub-millisecond (in-process) | P99 < 1 s; HITL adds human decision latency |
| **Reliability** | None | Failover across providers | Per-provider breakers + retry + idempotency |
| **Compliance** | N/A | JSONL audit of every request | Blocklist + PII masking + HITL for high-impact prompts |
| **Cost** | Tracked against a ceiling | Daily budget enforced | Budget + token buckets + per-request pricing |
| **Team size** | 1 developer | Small team | Gateway platform + risk + ops |
| **Observability** | Print statements | Stats dict + audit log | Per-stage metrics + per-request audit |

---

## 8. Verification

```powershell
python -m compileall -q examples/17-agent-gateway
python examples/17-agent-gateway/simple.py
python examples/17-agent-gateway/medium.py
python examples/17-agent-gateway/advanced.py
```

Expected output (simple — cache hit, expensive route, then a rate limit after 7 calls):

```
r1: ok sonnet
r2: cached (cached: True )
r3: ok opus cost: 0.00375
after 7 calls: rate_limited
```

Expected output (medium — primary fails over to sonnet, the cache absorbs the repeat, bob is limited):

```
r1: ok claude-sonnet cost: 0.001215
r2: cached claude-sonnet
r3 after 7 calls: rate_limited
stats: {'daily_spend_usd': 0.009275, 'rate_usage': {'alice': 2, 'bob': 4}, 'cache_entries': 5}
```

Expected output (advanced — blocklist, HITL gate, idempotency, breaker failover):

```
blocked: blocked
pending: awaiting_approval
approved: ok model: sonnet
idempotent replay cached: True
ok: ok provider: backup content: [sonnet] response to 'summarize Q3 earnings'
metrics: {'ok': 2, 'cached': 1, 'blocked': 1, 'rate_limited': 0, 'pending': 1}
```

The repository-wide suite also covers the production engine: `python -m pytest -q` and `python -m compileall -q src`.
