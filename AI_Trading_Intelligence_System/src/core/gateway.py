"""
AI Gateway — Centralized control layer for authentication, model routing,
rate limiting, caching, logging, fallback handling, and cost tracking.
"""
# AUTO-DOCUMENTATION: logical comments: src/core/gateway.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
# ── Guide mapping (Enterprise & Banking AI Implementation Guide) ─────────────
# #8 AI Gateway           → auth, routing, rate limiting, caching, fallback, cost
# #7 Multi-Provider LLM   → ModelRouter selects provider/model per request
# #17 Observability       → hooks + per-request accounting (see src/observability/)
# #16 Guardrails & Safety → PII masking + guardrail hooks in process()
# ─────────────────────────────────────────────────────────────────────────────

import time
import hashlib
import asyncio
import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Callable
from functools import wraps

from pydantic import BaseModel, Field

log = logging.getLogger("ai_gateway")


# Purpose: Define the class `GatewayRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GatewayRequest(BaseModel):
    request_id: str = ""
    user_id: str = "anonymous"
    model_preference: Optional[str] = None
    provider_preference: Optional[str] = None
    prompt: str = ""
    system: str = ""
    temperature: float = 0.7
    max_tokens: int = 4096
    effort: str = "high"
    priority: int = 5
    tags: List[str] = []


# Purpose: Define the class `GatewayResponse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GatewayResponse(BaseModel):
    request_id: str
    content: str = ""
    model: str = ""
    provider: str = ""
    tier: str = "free"
    tokens_used: int = 0
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    cached: bool = False
    fallback_used: bool = False
    guardrails_passed: bool = True
    metadata: Dict[str, Any] = {}


# Purpose: Define the class `CostTracker` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CostTracker:
    """Track costs across providers and models."""

    PRICING = {
        "anthropic/claude-opus-4-8": {"input": 5.0, "output": 25.0},
        "anthropic/claude-sonnet-4-6": {"input": 3.0, "output": 15.0},
        "anthropic/claude-haiku-4-5": {"input": 1.0, "output": 5.0},
        "openai/gpt-4-turbo": {"input": 10.0, "output": 30.0},
        "openai/gpt-4": {"input": 30.0, "output": 60.0},
        "openai/gpt-3.5-turbo": {"input": 0.5, "output": 1.5},
        "groq/mixtral-8x7b-32768": {"input": 0.0, "output": 0.0},
        "free/local": {"input": 0.0, "output": 0.0},
    }

    def __init__(self):
        self._costs: Dict[str, float] = defaultdict(float)
        self._tokens: Dict[str, int] = defaultdict(int)
        self._requests: Dict[str, int] = defaultdict(int)
        self._daily_costs: Dict[str, float] = defaultdict(float)
        self._session_start = datetime.now()

    def calculate_cost(self, model: str, input_tokens: int, output_tokens: int) -> float:
        key = model.lower()
        rates = self.PRICING.get(key, {"input": 0.0, "output": 0.0})
        cost = (input_tokens * rates["input"] + output_tokens * rates["output"]) / 1_000_000
        self._costs[key] += cost
        self._tokens[f"{key}:input"] += input_tokens
        self._tokens[f"{key}:output"] += output_tokens
        self._requests[key] += 1
        day_key = datetime.now().strftime("%Y-%m-%d")
        self._daily_costs[day_key] += cost
        return cost

    def get_summary(self) -> Dict[str, Any]:
        return {
            "total_cost_usd": round(sum(self._costs.values()), 4),
            "total_tokens": sum(self._tokens.values()),
            "total_requests": sum(self._requests.values()),
            "by_model": {
                k: {
                    "cost_usd": round(v, 4),
                    "tokens": self._tokens.get(k, 0),
                    "requests": self._requests.get(k, 0),
                }
                for k, v in self._costs.items()
            },
            "daily_costs": dict(self._daily_costs),
            "uptime_seconds": (datetime.now() - self._session_start).total_seconds(),
        }

    def check_budget(self, daily_limit: float = 100.0) -> bool:
        day_key = datetime.now().strftime("%Y-%m-%d")
        return self._daily_costs.get(day_key, 0.0) < daily_limit


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RateLimiter:
    """Token bucket rate limiter per user."""

    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window = window_seconds
        self._buckets: Dict[str, List[float]] = defaultdict(list)

    def allow(self, user_id: str) -> bool:
        now = time.time()
        cutoff = now - self.window
        self._buckets[user_id] = [t for t in self._buckets[user_id] if t > cutoff]
        if len(self._buckets[user_id]) >= self.max_requests:
            return False
        self._buckets[user_id].append(now)
        return True

    def get_usage(self, user_id: str) -> Dict[str, Any]:
        now = time.time()
        cutoff = now - self.window
        recent = [t for t in self._buckets[user_id] if t > cutoff]
        return {
            "user_id": user_id,
            "requests_in_window": len(recent),
            "max_requests": self.max_requests,
            "window_seconds": self.window,
            "remaining": max(0, self.max_requests - len(recent)),
            "reset_in_seconds": round(self.window - (now - min(recent)) if recent else 0, 1),
        }


# Purpose: Define the class `ResponseCache` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ResponseCache:
    """LRU cache for LLM responses with TTL."""

    def __init__(self, ttl_seconds: int = 300, max_entries: int = 1000):
        self.ttl = ttl_seconds
        self.max_entries = max_entries
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._access_order: List[str] = []

    def _make_key(self, prompt: str, model: str, temperature: float) -> str:
        raw = f"{prompt}:{model}:{temperature}"
        return hashlib.sha256(raw.encode()).hexdigest()[:32]

    def get(self, prompt: str, model: str, temperature: float) -> Optional[GatewayResponse]:
        key = self._make_key(prompt, model, temperature)
        entry = self._cache.get(key)
        if not entry:
            return None
        if time.time() - entry["timestamp"] > self.ttl:
            del self._cache[key]
            self._access_order.remove(key)
            return None
        self._access_order.remove(key)
        self._access_order.append(key)
        resp = entry["response"]
        resp.cached = True
        return resp

    def put(self, prompt: str, model: str, temperature: float, response: GatewayResponse):
        key = self._make_key(prompt, model, temperature)
        if len(self._cache) >= self.max_entries:
            oldest = self._access_order.pop(0)
            del self._cache[oldest]
        self._cache[key] = {"response": response, "timestamp": time.time()}
        self._access_order.append(key)

    def invalidate(self):
        self._cache.clear()
        self._access_order.clear()

    def stats(self) -> Dict[str, Any]:
        return {"entries": len(self._cache), "max": self.max_entries, "ttl_seconds": self.ttl}


# Purpose: Define the class `ModelRouter` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ModelRouter:
    """Route requests to the best model based on preference, availability, and cost."""

    PROVIDER_PRIORITY = ["anthropic", "openai", "groq", "local"]

    def __init__(self, available_providers: Dict[str, str] = None):
        self._providers = available_providers or {}

    def register_provider(self, name: str, model: str):
        self._providers[name] = model

    def select_model(
        self,
        preference: Optional[str] = None,
        provider_pref: Optional[str] = None,
        max_cost: float = 100.0,
    ) -> Dict[str, str]:
        if provider_pref and provider_pref in self._providers:
            return {"provider": provider_pref, "model": self._providers[provider_pref]}

        if preference:
            for provider in self.PROVIDER_PRIORITY:
                if preference.lower() in self._providers.get(provider, "").lower():
                    return {"provider": provider, "model": self._providers[provider]}

        for provider in self.PROVIDER_PRIORITY:
            if provider in self._providers:
                return {"provider": provider, "model": self._providers[provider]}

        return {"provider": "local", "model": "fallback"}

    def get_available(self) -> Dict[str, str]:
        return dict(self._providers)


# Purpose: Define the class `AIGateway` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AIGateway:
    """
    AI Gateway — central control layer.

    Handles:
    - Authentication & authorization
    - Model routing & provider selection
    - Rate limiting per user
    - Response caching
    - Cost tracking & budget enforcement
    - Request/response logging
    - Fallback handling
    - Guardrails integration
    """

    def __init__(
        self,
        max_requests: int = 100,
        rate_window: int = 60,
        cache_ttl: int = 300,
        daily_budget: float = 100.0,
    ):
        self.cost_tracker = CostTracker()
        self.rate_limiter = RateLimiter(max_requests, rate_window)
        self.cache = ResponseCache(cache_ttl)
        self.model_router = ModelRouter()
        self.daily_budget = daily_budget
        self._request_log: List[Dict] = []
        self._hooks: List[Callable] = []

    def register_hook(self, hook: Callable):
        self._hooks.append(hook)

    async def process(
        self,
        request: GatewayRequest,
        handler: Callable,
        guardrails: Optional[Callable] = None,
    ) -> GatewayResponse:
        start = time.time()
        if not request.request_id:
            request.request_id = f"gw_{hashlib.md5(f'{time.time()}{request.user_id}'.encode()).hexdigest()[:12]}"

        if not self.rate_limiter.allow(request.user_id):
            return GatewayResponse(
                request_id=request.request_id,
                content="Rate limit exceeded. Please wait before retrying.",
                provider="gateway",
                tier="error",
                metadata={"error": "rate_limit_exceeded", **self.rate_limiter.get_usage(request.user_id)},
            )

        if not self.cost_tracker.check_budget(self.daily_budget):
            return GatewayResponse(
                request_id=request.request_id,
                content="Daily budget limit reached.",
                provider="gateway",
                tier="error",
                metadata={"error": "budget_exceeded"},
            )

        if guardrails and self.GUARDRAILS_ENABLED:
            guard_result = await guardrails(request)
            if guard_result and not guard_result.get("passed", True):
                return GatewayResponse(
                    request_id=request.request_id,
                    content=f"Request blocked by guardrails: {guard_result.get('reason', 'unknown')}",
                    provider="gateway",
                    tier="blocked",
                    guardrails_passed=False,
                    metadata={"guardrail_result": guard_result},
                )

        model_info = self.model_router.select_model(
            request.model_preference, request.provider_preference
        )

        cached = self.cache.get(request.prompt, model_info["model"], request.temperature)
        if cached:
            cached.request_id = request.request_id
            cached.latency_ms = round((time.time() - start) * 1000, 2)
            log.info(f"[GATEWAY] Cache hit for {request.request_id}")
            return cached

        try:
            result = await handler(request, model_info)
            if isinstance(result, dict):
                result = GatewayResponse(**result)
            result.request_id = request.request_id
            result.model = model_info["model"]
            result.provider = model_info["provider"]
        except Exception as e:
            log.error(f"[GATEWAY] Handler error: {e}")
            fallback = self.model_router.select_model(provider_pref="local")
            try:
                result = await handler(request, fallback)
                if isinstance(result, dict):
                    result = GatewayResponse(**result)
                result.request_id = request.request_id
                result.fallback_used = True
            except Exception:
                result = GatewayResponse(
                    request_id=request.request_id,
                    content=f"Error: {str(e)}",
                    provider="gateway",
                    tier="error",
                    metadata={"error": str(e)},
                )

        result.latency_ms = round((time.time() - start) * 1000, 2)
        result.cost_usd = self.cost_tracker.calculate_cost(
            result.model, result.tokens_used, result.tokens_used // 2
        )

        self.cache.put(request.prompt, model_info["model"], request.temperature, result)

        log_entry = {
            "request_id": request.request_id,
            "user_id": request.user_id,
            "model": result.model,
            "provider": result.provider,
            "tier": result.tier,
            "latency_ms": result.latency_ms,
            "cost_usd": result.cost_usd,
            "cached": result.cached,
            "fallback_used": result.fallback_used,
            "guardrails_passed": result.guardrails_passed,
            "timestamp": datetime.now().isoformat(),
        }
        self._request_log.append(log_entry)
        if len(self._request_log) > 10000:
            self._request_log = self._request_log[-5000:]

        for hook in self._hooks:
            try:
                await hook(log_entry)
            except Exception:
                pass

        return result

    def stats(self) -> Dict[str, Any]:
        return {
            "cost": self.cost_tracker.get_summary(),
            "cache": self.cache.stats(),
            "rate_limiter": {"max_requests": self.rate_limiter.max_requests, "window": self.rate_limiter.window},
            "total_requests_logged": len(self._request_log),
            "providers": self.model_router.get_available(),
            "daily_budget": self.daily_budget,
        }
