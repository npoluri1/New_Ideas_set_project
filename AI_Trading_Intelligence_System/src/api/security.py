"""Security middleware — production hardening for the FastAPI backend.

Exports five lightweight ASGI middleware classes that compose with the
existing FastAPI stack (no third-party security library required):

1. SecurityHeadersMiddleware     — adds HSTS, X-Frame-Options, etc.
2. SimpleRateLimiter             — per-IP token-bucket-style limiter (RAM-only)
3. RequestIDMiddleware           — guarantees every request has an x-request-id
4. CORSPreflightMiddleware       — answers OPTIONS requests without inner app
5. BlockedUserAgentMiddleware    — drops recon tools (sqlmap/nikto/…)

The middleware is intentionally framework-agnostic so the same modules can be
applied to plain ASGI apps or in front of nginx / Cloudflare / CloudFront WAFs.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/security.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import time
import uuid
from collections import defaultdict, deque
from typing import Callable, Deque, Dict, Iterable, Optional

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.types import ASGIApp


# ─── 1. Security headers ───────────────────────────────────────────────
# Purpose: Define the class `SecurityHeadersMiddleware` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """Adds OWASP-recommended hardening headers to every response."""

    def __init__(
        self,
        app: ASGIApp,
        hsts_seconds: int = 31536000,
        frame_options: str = "SAMEORIGIN",
        referrer_policy: str = "strict-origin-when-cross-origin",
        content_security_policy: Optional[str] = None,
        permissions_policy: str = "interest-cohort=()",
    ) -> None:
        super().__init__(app)
        self.hsts_seconds = hsts_seconds
        self.frame_options = frame_options
        self.referrer_policy = referrer_policy
        # CSP note: 'unsafe-inline' for styles is required for the 3-D orbital
        # scene's CSS-keyframe animations injected at runtime; 'unsafe-eval' is
        # deliberately NOT included — Three.js r158 runs cleanly without it and
        # allowing eval would defeat the header's XSS protection.
        # frame-ancestors 'self' is the modern CSS-CSP equivalent of X-Frame-Options
        # SAMEORIGIN — emits both so older browsers honour X-Frame-Options while
        # newer browsers use the CSP directive.
        self.csp = content_security_policy or (
            "default-src 'self'; "
            "img-src * data:; "
            "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net https://fonts.googleapis.com; "
            "font-src 'self' data: https://fonts.gstatic.com https://cdn.jsdelivr.net; "
            "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
            "connect-src 'self' ws: wss: https://cdn.jsdelivr.net; "
            "frame-src 'self'; "
            "frame-ancestors 'self'"
        )
        self.permissions_policy = permissions_policy

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", self.frame_options)
        response.headers.setdefault("Strict-Transport-Security",
                                     f"max-age={self.hsts_seconds}; includeSubDomains")
        response.headers.setdefault("Referrer-Policy", self.referrer_policy)
        response.headers.setdefault("Content-Security-Policy", self.csp)
        response.headers.setdefault("Permissions-Policy", self.permissions_policy)
        response.headers.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        return response


# ─── 2. Simple per-IP rate limiter ───────────────────────────────────
# Purpose: Define the class `SimpleRateLimiter` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SimpleRateLimiter(BaseHTTPMiddleware):
    """Token-bucket-style limiter keyed on (ip, route) for a sliding window.

    RAM-only — fine for a single uvicorn worker. For multi-worker
    deployments, point this at Redis (windows_keys are already
    prepended with the route for shard-friendly migration).
    """

    def __init__(self, app: ASGIApp, max_requests: int = 120,
                 window_seconds: int = 60, scope_per_route: bool = True) -> None:
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.scope_per_route = scope_per_route
        self._buckets: Dict[str, Deque[float]] = defaultdict(deque)

    def _key(self, request: Request) -> str:
        ip = request.client.host if request.client else "anonymous"
        if self.scope_per_route:
            return f"{ip}|{request.url.path}"
        return ip

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        key = self._key(request)
        now = time.monotonic()
        bucket = self._buckets[key]
        # Drop entries outside the window
        cutoff = now - self.window_seconds
        while bucket and bucket[0] < cutoff:
            bucket.popleft()
        if len(bucket) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (now - bucket[0])))
            payload = {
                "error": "rate_limited",
                "limit": self.max_requests,
                "window_seconds": self.window_seconds,
                "retry_after_seconds": retry_after,
            }
            return JSONResponse(
                payload, status_code=429,
                headers={"Retry-After": str(retry_after)},
            )
        bucket.append(now)
        response = await call_next(request)
        response.headers.setdefault("X-RateLimit-Limit", str(self.max_requests))
        response.headers.setdefault("X-RateLimit-Remaining",
                                     str(max(0, self.max_requests - len(bucket))))
        return response


# ─── 3. Request id propagation ───────────────────────────────────────
# Purpose: Define the class `RequestIDMiddleware` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RequestIDMiddleware(BaseHTTPMiddleware):
    """Echoes an inbound x-request-id or synthesises a UUID4.

    Also stores the id on request.state so route handlers can include
    it in structured logs and downstream HTTP calls.
    """

    HEADER = "x-request-id"

    def __init__(self, app: ASGIApp, header_name: Optional[str] = None) -> None:
        super().__init__(app)
        self.header = (header_name or self.HEADER).lower()

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        rid = request.headers.get(self.header) or f"req_{uuid.uuid4().hex[:12]}"
        request.state.request_id = rid
        response = await call_next(request)
        response.headers[self.header] = rid
        return response


# ─── 4. CORS preflight shortcut ──────────────────────────────────────
# Purpose: Define the class `CORSPreflightMiddleware` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CORSPreflightMiddleware(BaseHTTPMiddleware):
    """Answers OPTIONS preflight requests without forwarding to the inner app.

    Useful as a backstop when a more permissive CORSMiddleware (in
    main.py) is configured globally and we want a hardened default
    for unlisted origins.
    """

    def __init__(self, app: ASGIApp, allow_origins: Iterable[str],
                 allow_methods: Iterable[str] = ("GET", "POST"),
                 allow_headers: Iterable[str] = ("*",),
                 max_age: int = 600) -> None:
        super().__init__(app)
        self.allow_origins = list(allow_origins)
        self.allow_methods = list(allow_methods)
        self.allow_headers = list(allow_headers)
        self.max_age = max_age

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        if request.method != "OPTIONS":
            return await call_next(request)
        origin = request.headers.get("origin", "")
        if origin not in self.allow_origins:
            return JSONResponse({"error": "origin_not_allowed"}, status_code=403)
        headers = {
            "Access-Control-Allow-Origin": origin,
            "Access-Control-Allow-Methods": ", ".join(self.allow_methods),
            "Access-Control-Allow-Headers": ", ".join(self.allow_headers),
            "Access-Control-Max-Age": str(self.max_age),
            "Vary": "Origin",
        }
        return Response(status_code=204, headers=headers)


# ─── 5. Block obvious attacker user-agents ────────────────────────────
# Purpose: Define the class `BlockedUserAgentMiddleware` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class BlockedUserAgentMiddleware(BaseHTTPMiddleware):
    """403 any request whose User-Agent contains a banned substring.

    Default banned strings cover the most common pen-test tools.
    Extend via blocked_substrings=[…] on construction.
    """

    DEFAULT_BLOCK = ("sqlmap", "nikto", "masscan", "nessus",
                     "metasploit", "acunetix")

    def __init__(self, app: ASGIApp,
                 blocked_substrings: Optional[Iterable[str]] = None) -> None:
        super().__init__(app)
        self.banned = tuple(s.lower() for s in (blocked_substrings or self.DEFAULT_BLOCK))

    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        ua = (request.headers.get("user-agent") or "").lower()
        if any(s in ua for s in self.banned):
            return JSONResponse({"error": "user_agent_blocked"}, status_code=403)
        return await call_next(request)


# ─── Convenience installer ───────────────────────────────────────────
# Purpose: Define the function `install_security` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def install_security(app, *, rate_limit_per_route: int = 240,
                     rate_window_seconds: int = 60,
                     allowed_origins: Optional[Iterable[str]] = None) -> None:
    """Wire all 5 middleware onto the FastAPI app in the recommended order.

    The order matters: BlockedUserAgent (cheapest) → RateLimit → Security
    headers → RequestID → CORS preflight (last for OPTIONS short-circuit).
    """
    from starlette.middleware import Middleware  # noqa: PLC0415

    app.user_middleware.insert(0, Middleware(BlockedUserAgentMiddleware))
    app.user_middleware.insert(1, Middleware(SimpleRateLimiter,
                                            max_requests=rate_limit_per_route,
                                            window_seconds=rate_window_seconds))
    app.user_middleware.insert(2, Middleware(RequestIDMiddleware))
    app.user_middleware.insert(3, Middleware(SecurityHeadersMiddleware))
    if allowed_origins:
        app.user_middleware.insert(4, Middleware(CORSPreflightMiddleware,
                                                 allow_origins=allowed_origins))
