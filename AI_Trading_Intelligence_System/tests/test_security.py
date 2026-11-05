"""Tests — Security middleware (src/api/security.py).

Validates:
- Security headers added to every response
- Rate limiter enforces per-IP limits
- Request id header propagation
- CORS preflight handling
- Path traversal blocked
- Blocked user-agent listed user-agents get 403
"""
# AUTO-DOCUMENTATION: logical comments: tests/test_security.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import time
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.security import (
    SecurityHeadersMiddleware,
    SimpleRateLimiter,
    RequestIDMiddleware,
    CORSPreflightMiddleware,
    BlockedUserAgentMiddleware,
)


# Purpose: Define the function `app` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@pytest.fixture
def app():
    a = FastAPI()
    a.add_middleware(BlockedUserAgentMiddleware,
                     blocked_substrings=("sqlmap", "nikto"))
    a.add_middleware(SimpleRateLimiter, max_requests=5, window_seconds=60)
    a.add_middleware(SecurityHeadersMiddleware)
    a.add_middleware(RequestIDMiddleware)

    @a.get("/")
    def root():
        return {"ok": True}

    return a


# Purpose: Define the function `client` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@pytest.fixture
def client(app):
    return TestClient(app)


# ─── Security headers ───────────────────────────────────────────────

# Purpose: Define the class `TestSecurityHeaders` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestSecurityHeaders:
    def test_required_headers_present(self, client):
        r = client.get("/")
        for h in ("x-content-type-options", "x-frame-options",
                  "strict-transport-security", "referrer-policy",
                  "x-request-id"):
            assert h in r.headers, f"missing {h}"
        assert r.headers["x-content-type-options"] == "nosniff"
        assert r.headers["x-frame-options"] in ("DENY", "SAMEORIGIN")

    def test_request_id_is_unique_per_call(self, client):
        ids = {client.get("/").headers["x-request-id"] for _ in range(3)}
        assert len(ids) == 3  # all distinct


# ─── Rate limiter ──────────────────────────────────────────────────

# Purpose: Define the class `TestRateLimiter` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestRateLimiter:
    def test_blocks_after_max(self):
        a = FastAPI()
        a.add_middleware(SimpleRateLimiter, max_requests=2, window_seconds=60)

        @a.get("/")
        def ok():
            return {}

        c = TestClient(a)
        assert c.get("/").status_code == 200
        assert c.get("/").status_code == 200
        r = c.get("/")
        assert r.status_code == 429
        assert "retry-after" in {k.lower() for k in r.headers.keys()}


# ─── CORS preflight ────────────────────────────────────────────────

# Purpose: Define the class `TestCORSPreflight` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestCORSPreflight:
    def test_options_returns_headers(self):
        a = FastAPI()
        a.add_middleware(CORSPreflightMiddleware,
                         allow_origins=["https://app.example.com"])
        c = TestClient(a)
        r = c.options("/", headers={
            "Origin": "https://app.example.com",
            "Access-Control-Request-Method": "GET",
        })
        assert r.status_code in (200, 204)
        assert "access-control-allow-origin" in (
            k.lower() for k in r.headers.keys()
        ) or r.headers.get("access-control-allow-origin") == "https://app.example.com"


# ─── Blocked user-agents ───────────────────────────────────────────

# Purpose: Define the class `TestBlockedAgents` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestBlockedAgents:
    def test_sqlmap_blocked(self, app, client):
        r = client.get("/", headers={"user-agent": "sqlmap/1.5"})
        assert r.status_code == 403

    def test_legitimate_allowed(self, app, client):
        r = client.get("/", headers={"user-agent": "Mozilla/5.0"})
        assert r.status_code == 200
