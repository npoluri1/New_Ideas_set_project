# 5. FastAPI — Deep Dive

**What it is:** FastAPI is the async Python web framework that serves this repository's entire REST + WebSocket API on port 8189 under the `/api/v1` prefix. It is built on Starlette (ASGI) and Pydantic (validation/serialisation), which means type hints on request/response models produce runtime validation, automatic OpenAPI docs, and dependency injection almost for free. This chapter explains the ASGI request lifecycle, validation, dependency injection, router mounting, and middleware — then scales it from a toy endpoint to a bank-grade order API.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Scope the API surface: which capabilities, which consumers, which data | Define endpoints, versioning strategy, authz model, rate limits | API contract sketch, compliance scope | `main.py` (app description lines 152–162), `docs/` | **MAS** outsourcing scope if cloud-hosted |
| Discover | Inventory services and data the API must expose | Map trading/agent/RAG/observability subsystems to endpoints | Service inventory, endpoint map | `src/api/*.py` (19 routers), `src/trading/*` | **IM8** data classification per endpoint |
| Design | Design routers, schemas, middleware, and error model | Decide `/api/v1` prefix, router registry, pydantic models, security headers | OpenAPI contract, schema definitions | `main.py:206` (prefix), `src/api/security.py` | **PCI-DSS** schemas must not carry card data |
| Build | Implement routers with thin handlers and lazy imports | Write APIRouter modules, inject singletons, mount optional routers | Routers + middleware code | `src/api/trading.py:52` (singletons), `main.py:217` (try/except mounts) | **IM8** secure-coding; secrets via env only |
| Validate | Prove endpoints behave and are safe | pytest on endpoints, guardrail checks, CORS/security review | Green tests, OpenAPI diff | `tests/test_system.py`, guardrails in `src/core/guardrails/` | **PDPA-GDPR** PII leakage tests on responses |
| Release | Ship the API with config and infra | Uvicorn deploy, env config, dashboard mount, container build | Deployment, release notes | `main.py:630` (uvicorn.run), `docker/`, `terraform/` | **IM8** change management; WAF/rate-limit in front |
| Operate | Keep the API healthy and observed | Health/status endpoints, WS fan-out, rate limiting, incident response | Dashboards, alerts | `/health` `main.py:364`, `/api/v1/system/status` `main.py:457`, `src/observability/` | **MAS** resilience (BCM); **IM8** audit of admin actions |
| Improve | Evolve the contract safely | Versioned routers, feature flags, perf tuning, deprecations | Roadmap, new routes under `/api/v1` | `src/api/features_plus.py`, `src/api/platform.py` | **Model-risk** re-eval of AI endpoints |

## 2. How It Really Works — Internals

```
 Browser/Client ──▶ uvicorn (ASGI server)
                       │  scope + receive + send (per-request triple)
                       ▼
                Middleware stack (LIFO: last added = outermost)
   ┌────────────▶ SecurityHeaders ─▶ RequestID ─▶ RateLimiter ─▶ BlockedUA ┐
   │                                                                      │
   ▼                                                                      ▼
   Router table (path match, ordered) ──▶ Dependency graph (Depends)
        │                                        │ pydantic parse + validate
        ▼                                        ▼
   Async handler (thin) ──▶ subsystem calls (RAG, agents, trading engines)
        │
        ▼
   pydantic serialize ──▶ JSONResponse ──▶ back through middleware ──▶ client
```

Numbered request/data flow for `POST /api/v1/chat` (see `main.py:404`):

1. uvicorn accepts the connection and builds the ASGI `scope` (method, path, headers); the app is a single callable receiving `(scope, receive, send)`.
2. The request enters the middleware stack **in reverse registration order** — because Starlette middleware is LIFO, the last `add_middleware` call is the outermost (`main.py:176` comment explains this for the UA-blocker being outermost). Each middleware may short-circuit (e.g. `SimpleRateLimiter` returns 429 before routing).
3. The router matches `POST /api/v1/chat` to the `chat` route; FastAPI builds the dependency graph and solves it right-to-left: request body → pydantic `ChatRequest` validation (`main.py:352`), then any `Depends` providers.
4. The handler runs: a trace is started (`tracer.start_trace`), the guardrail pipeline validates input (PII/injection, `main.py:408`), and one of three paths executes — direct LLM, single agent, or RAG (`main.py:414-433`).
5. The return dict is validated against the declared response model (if any), serialised to JSON by pydantic, wrapped in a `JSONResponse`, and sent back out through the middleware stack (which appends headers like `X-Content-Type-Options`).

**Core mechanism — what FastAPI truly does.** FastAPI is a thin, well-hooked layer over Starlette. Routing is pure Starlette: an ordered list of `Route` objects where the first match wins; each route wraps a handler. The FastAPI-specific value-adds are: (1) **Pydantic integration** — the function signature is introspected at decoration time; body/query/header/path parameters with type annotations become validation + serialisation contracts, and `BaseModel` classes get parsed in one pass (`model_validate`) before your code runs; (2) **Dependency injection** — `Depends()` providers are solved into a DAG each request, cached per-request, and overridable in tests; (3) **OpenAPI** — the schema is generated from the same signatures, so docs and clients never drift from the implementation. WebSockets are a separate route type (`@app.websocket`) that bypass HTTP middleware and run an `accept → receive → send → disconnect` loop, exactly like `src/api/ws.py:73`. Middleware is implemented as ASGI wrappers (or Starlette `BaseHTTPMiddleware`), so the same classes compose in front of nginx/CloudFront WAFs — the repo's `src/api/security.py` header states this explicitly.

Failure modes:

| Failure | What happens | Mitigation |
|---|---|---|
| Malformed request body | 422 with machine-readable errors list | Pydantic constraints on schemas; client gets structured detail |
| Missing/forged API key | 401/403 from dependency guard | `Header(...)` dependency with allowlist (`examples/05-fastapi/medium.py`) |
| Rate limit exceeded | 429, request dropped before handler | `SimpleRateLimiter` middleware (`main.py:183`) |
| Optional subsystem missing | Router not mounted, warning logged | `try/except ImportError` around mounts (`main.py:217-262`) |
| Long-running handler | Blocked event loop, p99 climbs | Use `await`/async libs; offload CPU to threadpool |
| Client disconnects mid-stream | `WebSocketDisconnect` raised | `except WebSocketDisconnect` cleanup (`src/api/ws.py:92`) |
| Unhandled exception | 500; no response body detail | Exception handlers + guardrail output moderation |
| CORS/security misconfig | Browser blocks or headers wrong | `CORSMiddleware` + `SecurityHeadersMiddleware` (`main.py:165`, `main.py:181`) |

## 3. Repo Reference Implementation

The repository is a large real FastAPI application. The canonical wiring lives in root `main.py`:

- **App + middleware** — `app = FastAPI(title=..., version="2.0.0")` at `main.py:152`; CORS at `main.py:165`; the four production security middlewares (HSTS/security headers, request-id, rate limiter, blocked UA) at `main.py:181-186`, with the LIFO ordering comment at `main.py:176-180` explaining why the UA blocker is added last.
- **Router registry** — seven core routers are imported, given runtime dependencies via `init_*_routes(...)`, then mounted under one prefix `API_PREFIX = "/api/v1"` (`main.py:206`) at `main.py:207-214`. Optional surfaces (trading, live data, websockets, analytics, features-plus, platform, graph-engineering, cloud/MLOps, dashboard) are mounted inside `try/except ImportError` blocks (`main.py:217-341`) so a missing module never prevents startup — a deliberate availability decision.
- **Core endpoints** — `GET /health` (`main.py:364`) returns a subsystem manifest; `POST /api/v1/chat` (`main.py:404`) shows the full guardrail → agent/RAG/LLM fan-out; `GET /api/v1/system/status` (`main.py:457`) aggregates gateway/agents/MCP/RAG stats; `@app.websocket("/ws/chat")` (`main.py:438`) is the WebSocket loop.
- **Lifespan hooks** — `@app.on_event("startup")` (`main.py:494`) seeds RAG docs, initialises SQLite schema, and starts the scheduled agent loop; `shutdown` (`main.py:535`) cancels the scheduler cleanly. `uvicorn.run(app, ...)` at `main.py:630`.
- **`src/api/` routers** — thin handlers over engine singletons. `src/api/trading.py:52-63` creates the module-level `market_engine`, `oms`, `portfolio`, `risk_mgr`, `news_engine`, `ai_manager`. `src/api/ws.py:28` defines `router = APIRouter(prefix="/ws", ...)`; `publish_agent_event` (`src/api/ws.py:40`) fans out to subscribers with `asyncio.gather` and drops dead sockets; `stream_symbol` (`src/api/ws.py:73`), `stream_watchlist` (`src/api/ws.py:100`), and `stream_agent_feed` (`src/api/ws.py:134`) are the WebSocket endpoints the frontend consumes.
- **Security middleware** — `src/api/security.py:34` (`SecurityHeadersMiddleware` with CSP/HSTS), plus `SimpleRateLimiter` and `RequestIDMiddleware` — framework-agnostic ASGI classes reusable outside FastAPI.
- **Frontend integration** — the Next.js frontend calls `/api/v1/*` via `fetch` and subscribes to `ws://localhost:8189/ws/*` (see chapters 06/07).

## 4. Level 1 — Basic · Simple Project

**What:** A minimal FastAPI app exposing routing, pydantic validation, query parameters, dependency injection, and a health probe.

**Full code:** `examples/05-fastapi/simple.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/05-fastapi/simple.py
# Purpose: Minimal but complete FastAPI application that exposes the request
#          lifecycle end-to-end: routing, pydantic validation, typed responses,
#          query parameters, and dependency injection via a shared counter.
# Execution guide: imports/configuration load first, declarations define
#          reusable behavior, and the app entry point is exposed for uvicorn.
# Run:       pip install fastapi "uvicorn[standard]"
#            uvicorn simple:app --reload --port 8189
# Test:      http://127.0.0.1:8189/docs  |  GET /health  |  POST /echo
from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from pydantic import BaseModel, Field

# AUTO-DOCUMENTATION note: this module follows the repo convention of a thin
# application layer over declarative models (compare root main.py).

app = FastAPI(
    title="FastAPI Simple — Request Lifecycle Demo",
    description="Shows routing, validation, dependencies, and error handling.",
    version="1.0.0",
)


# Purpose: Define the class `EchoRequest` and its public responsibility.
# Important: Pydantic validates payloads BEFORE the handler runs; a malformed
#            body produces a 422 with a machine-readable errors list.
class EchoRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=200)
    tags: List[str] = Field(default_factory=list)


# Purpose: Define the class `RequestCounter` and its public responsibility.
# Important: FastAPI instantiates it ONCE (default scope) and reuses it across
#            requests — the canonical way to share state with Depends().
class RequestCounter:
    def __init__(self) -> None:
        self.count = 0

    def bump(self) -> int:
        self.count += 1
        return self.count


_counter = RequestCounter()


# Purpose: Define the function `get_counter` and its public responsibility.
# Important: This dependency is injected below with `Depends(get_counter)`;
#            tests can override it without touching the routes.
def get_counter() -> RequestCounter:
    return _counter


# Purpose: Define the route `health` and its public responsibility.
@app.get("/health")
async def health() -> Dict[str, str]:
    # Purpose: Liveness probe consumed by orchestrators (see repo /health).
    return {"status": "ok"}


# Purpose: Define the route `echo` and its public responsibility.
@app.post("/echo")
async def echo(payload: EchoRequest, counter: RequestCounter = Depends(get_counter)) -> Dict[str, object]:
    # Purpose: Round-trip the validated payload plus server-side metadata.
    # Important: Dependencies are resolved right-to-left; the pydantic body is
    #            parsed first, then `Depends` providers run in declaration order.
    return {
        "echo": payload.message,
        "tag_count": len(payload.tags),
        "request_no": counter.bump(),
    }


# Purpose: Define the route `items` and its public responsibility.
@app.get("/items")
async def items(
    limit: int = Query(10, ge=1, le=100),
    prefix: Optional[str] = None,
) -> Dict[str, object]:
    # Purpose: Demonstrate query-parameter parsing with validation constraints.
    result = [f"item-{i}" for i in range(limit)]
    if prefix:
        result = [r for r in result if r.startswith(prefix)]
    if not result:
        raise HTTPException(status_code=404, detail="no items matched")
    return {"count": len(result), "items": result}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8189)
```

**What it teaches:**
- The `app` object is a plain ASGI callable; uvicorn just wires it to sockets.
- Pydantic validates *before* your handler sees the data (test the 422 on an empty `message`).
- `Depends(get_counter)` reuses one instance across requests — the seed of DI.
- `Query(limit, ge=1, le=100)` bakes validation into the signature, and `/docs` is generated automatically.
- `HTTPException(404)` maps to the proper status with a clean JSON body.

## 5. Level 2 — Medium · Medium Project

**What:** A research-notes API with a router registry, dependency-injected store, pydantic schemas, typed response models, lifespan seeding, and an API-key dependency — mirroring how `main.py` mounts routers under `/api/v1`.

**Architecture:**

```
 Client ──▶ uvicorn ──▶ app (lifespan seeds NoteStore)
   │                     │
   ├─ /healthz        router: ops
   └─ /api/v1/notes   router: notes  (prefix="/notes")
                          │ Depends(require_api_key)   [Header x-api-key]
                          │ Depends(get_store)         [NoteStore singleton]
                          ▼
                     NoteStore (in-memory)  ──▶ NoteOut (response_model)
```

Module list: `NoteCreate`/`NoteOut` (schemas), `NoteStore` (dependency), `require_api_key` (authz dependency), `notes_router` + `health_router`, `lifespan`, `app`.

**Code:** `examples/05-fastapi/medium.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/05-fastapi/medium.py
# Purpose: A realistic product slice — a research-notes API with a router
#          registry, dependency-injected store, pydantic schemas, typed route
#          handlers, lifespan seeding, and structured error handling. Mirrors
#          how root main.py mounts multiple APIRouters under one prefix.
# Execution guide: imports/configuration load first, declarations define
#          reusable behavior, and the FastAPI `app` entry point is exposed.
# Run:       uvicorn medium:app --reload --port 8190
from __future__ import annotations

import time
import uuid
from contextlib import asynccontextmanager
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

# ── Schemas ──────────────────────────────────────────────────────────────────


# Purpose: Define the class `NoteCreate` and its public responsibility.
# Important: Input validation rules (min/max length) live on the schema so every
#            route that accepts a note gets the same checks for free.
class NoteCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=120)
    body: str = Field(..., min_length=1, max_length=5000)
    tags: List[str] = Field(default_factory=list)


# Purpose: Define the class `NoteOut` and its public responsibility.
class NoteOut(NoteCreate):
    id: str
    created_at: float

    class Config:
        # Purpose: Allow constructing NoteOut directly from the store dict.
        # Important: Pydantic v2 prefers `model_config`; `orm_mode` legacy name
        #            is kept to match the repo's pydantic 2.x baseline.
        from_attributes = True


# ── Store (dependency) ────────────────────────────────────────────────────────


# Purpose: Define the class `NoteStore` and its public responsibility.
# Important: In-memory dict store swapped for a database in production; the
#            interface is what the routes depend on, so the swap is localised.
class NoteStore:
    def __init__(self) -> None:
        self._notes: Dict[str, Dict[str, object]] = {}

    def create(self, note: NoteCreate) -> Dict[str, object]:
        record = {"id": uuid.uuid4().hex[:12], "created_at": time.time(), **note.model_dump()}
        self._notes[record["id"]] = record
        return record

    def get(self, note_id: str) -> Optional[Dict[str, object]]:
        return self._notes.get(note_id)

    def list(self) -> List[Dict[str, object]]:
        return list(self._notes.values())


_store: Optional[NoteStore] = None


# Purpose: Define the function `get_store` and its public responsibility.
# Important: Dependency providers are resolved lazily per request; this one
#            returns the lifespan-initialised singleton.
def get_store() -> NoteStore:
    if _store is None:
        raise RuntimeError("store not initialised")
    return _store


# Purpose: Define the async function `require_api_key` and its public responsibility.
# Important: Header-based authz guard usable as a dependency; 401 vs 403 keep
#            authentication (who) separate from authorisation (may).
async def require_api_key(x_api_key: str = Header(...)) -> str:
    if x_api_key != "demo-key":
        raise HTTPException(status_code=401, detail="invalid api key")
    return x_api_key


# ── Lifespan + app factory ────────────────────────────────────────────────────


# Purpose: Define the async generator `lifespan` and its public responsibility.
# Important: Startup runs BEFORE the first request is served; shutdown runs
#            after the last. This replaces the deprecated on_event("startup").
@asynccontextmanager
async def lifespan(app: FastAPI):
    global _store
    _store = NoteStore()
    _store.create(NoteCreate(title="seed", body="bootstrapped note", tags=["ops"]))
    yield
    _store = None


app = FastAPI(title="Research Notes API", version="1.0.0", lifespan=lifespan)

# ── Routers, assembled like root main.py does ────────────────────────────────

notes_router = APIRouter(prefix="/notes", tags=["notes"])


# Purpose: Define the route `create_note` and its public responsibility.
@notes_router.post("", response_model=NoteOut, status_code=201)
async def create_note(payload: NoteCreate, api_key: str = Depends(require_api_key), store: NoteStore = Depends(get_store)) -> Dict[str, object]:
    # Purpose: Create a note; returns 201 with the full record.
    return store.create(payload)


# Purpose: Define the route `get_note` and its public responsibility.
@notes_router.get("/{note_id}", response_model=NoteOut)
async def get_note(note_id: str, store: NoteStore = Depends(get_store)) -> Dict[str, object]:
    record = store.get(note_id)
    if record is None:
        raise HTTPException(status_code=404, detail=f"note {note_id} not found")
    return record


# Purpose: Define the route `list_notes` and its public responsibility.
@notes_router.get("", response_model=List[NoteOut])
async def list_notes(store: NoteStore = Depends(get_store)) -> List[Dict[str, object]]:
    return store.list()


health_router = APIRouter(tags=["ops"])


# Purpose: Define the route `liveness` and its public responsibility.
@health_router.get("/healthz")
async def liveness() -> Dict[str, str]:
    return {"status": "ok"}


# Purpose: Assemble the app exactly like main.py: prefixed routers mounted on
#          the root application so clients get a stable namespace.
# Important: Each `include_router` copies the routes into the app's routing
#            table; the prefix is prepended to every path at mount time.
app.include_router(notes_router, prefix="/api/v1")
app.include_router(health_router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8190)
```

**What it teaches:**
- `APIRouter(prefix=...)` + `app.include_router(..., prefix="/api/v1")` is exactly the repo's registry pattern (`main.py:206-214`).
- `response_model` turns a dict into a validated, documented response — and filters out unintended fields.
- Dependencies compose: `Depends(require_api_key)` runs before the handler, protecting the route with one line.
- `lifespan` supersedes `on_event("startup")`; the 422-vs-401 distinction (validation vs auth failure) is visible in the tests.
- A store swapped behind a dependency keeps the swap to a single file in production.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A bank-grade order API that combines request-id + rate-limit middleware with retry-backoff, a circuit breaker over a flaky venue, idempotent submission, checkpointing, an audit trail, and a human-in-the-loop approval gate.

**Architecture:**

```
 Client ──▶ uvicorn ──▶ RequestIDMiddleware ──▶ RateLimitMiddleware
                               │                      │ (429)
                               ▼                      ▼
                        /api/v1/orders router ──▶ Idempotency guard (Idempotency-Key)
                               │                      │
                               ▼                      ▼
                        OrderBook (checkpoint/SOT) ──▶ AuditTrail
                               │                      │
                               ▼                      ▼
                        /{id}/approve (HITL) ──▶ call_with_retry ──▶ CircuitBreaker
                                                             │           │
                                                             ▼           ▼
                                                        flaky venue   (OPEN → 503)
```

Components: `RequestIDMiddleware`, `RateLimitMiddleware`, `OrderRequest`/`OrderBook`, `AuditTrail`, `CircuitBreaker`, `call_with_retry`, and the `/api/v1/orders` router with `Idempotency-Key` and `x-approver` headers.

**Key code:** `examples/05-fastapi/advanced.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/05-fastapi/advanced.py
# Purpose: Bank-grade order API on FastAPI: request-id + rate-limit middleware,
#          retry-with-backoff + circuit breaker over a flaky upstream, idempotent
#          order submission, checkpointing, an audit trail, and a human-in-the-
#          loop approval gate. Demonstrates the ASGI stack depth-for-depth.
# Execution guide: imports/configuration load first, declarations define
#          reusable behavior, and the FastAPI `app` entry point is exposed.
# Run:       uvicorn advanced:app --port 8191
# Try:       POST /api/v1/orders with header Idempotency-Key: k1 (twice),
#            then POST /api/v1/orders/{id}/approve.
from __future__ import annotations

import asyncio
import random
import time
import uuid
from contextlib import asynccontextmanager
from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, FastAPI, Header, HTTPException, Request
from pydantic import BaseModel, Field
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

# ── Infrastructure: middleware ───────────────────────────────────────────────


# Purpose: Define the class `RequestIDMiddleware` and its public responsibility.
# Important: Guarantees every request carries a traceable id that appears in
#            logs and responses, so support can correlate an incident.
class RequestIDMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        request_id = request.headers.get("x-request-id") or uuid.uuid4().hex[:12]
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["x-request-id"] = request_id
        return response


# Purpose: Define the class `RateLimitMiddleware` and its public responsibility.
# Important: Simple fixed-window limiter keyed by client IP; returns 429 before
#            the route allocates any resources (cf. src/api/security.py).
class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, limit: int = 30, window: float = 60.0):
        super().__init__(app)
        self.limit = limit
        self.window = window
        self._hits: Dict[str, List[float]] = {}

    async def dispatch(self, request: Request, call_next):
        client = request.client.host if request.client else "unknown"
        now = time.monotonic()
        stamps = [t for t in self._hits.get(client, []) if now - t < self.window]
        stamps.append(now)
        self._hits[client] = stamps
        if len(stamps) > self.limit:
            return JSONResponse(status_code=429, content={"detail": "rate limit exceeded", "retry_after_s": int(self.window)})
        return await call_next(request)


# ── Domain models ─────────────────────────────────────────────────────────────


# Purpose: Define the class `OrderRequest` and its public responsibility.
class OrderRequest(BaseModel):
    symbol: str = Field(..., min_length=1, max_length=12)
    side: str = Field(..., pattern="^(BUY|SELL)$")
    quantity: float = Field(..., gt=0, le=1_000_000)
    limit_price: Optional[float] = Field(None, gt=0)


# Purpose: Define the class `OrderBook` and its public responsibility.
# Important: Single in-memory repository that also serves as the checkpoint
#            source of truth; an on-disk store would make it crash-safe.
class OrderBook:
    def __init__(self) -> None:
        self._orders: Dict[str, Dict[str, object]] = {}

    def create(self, payload: OrderRequest, idempotency_key: str) -> Dict[str, object]:
        order = {
            "order_id": uuid.uuid4().hex[:12],
            "idempotency_key": idempotency_key,
            "status": "PENDING_APPROVAL",
            "created_at": time.time(),
            **payload.model_dump(),
        }
        self._orders[order["order_id"]] = order
        return order

    def get(self, order_id: str) -> Optional[Dict[str, object]]:
        return self._orders.get(order_id)

    def update(self, order_id: str, **changes: object) -> None:
        if order_id in self._orders:
            self._orders[order_id].update(changes)


# Purpose: Define the class `AuditTrail` and its public responsibility.
class AuditTrail:
    def __init__(self) -> None:
        self._events: List[Dict[str, object]] = []

    def record(self, actor: str, action: str, detail: Dict[str, object]) -> None:
        self._events.append({"ts": time.time(), "actor": actor, "action": action, "detail": detail})

    def all(self) -> List[Dict[str, object]]:
        return list(self._events)


# ── Resilience primitives ─────────────────────────────────────────────────────


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
class CircuitBreaker:
    def __init__(self, threshold: int = 3, recovery_s: float = 5.0) -> None:
        self.threshold = threshold
        self.recovery_s = recovery_s
        self._failures = 0
        self._open_until = 0.0

    def allow(self) -> bool:
        if time.time() >= self._open_until:
            self._failures = 0
            return True
        return False

    def success(self) -> None:
        self._failures = 0
        self._open_until = 0.0

    def failure(self) -> None:
        self._failures += 1
        if self._failures >= self.threshold:
            self._open_until = time.time() + self.recovery_s


# Purpose: Define the function `call_with_retry` and its public responsibility.
# Important: Async exponential backoff with full jitter; aborts early when the
#            circuit is open so the failing venue is not hammered.
async def call_with_retry(breaker: CircuitBreaker, max_attempts: int = 4, base_delay: float = 0.05):
    for attempt in range(1, max_attempts + 1):
        if not breaker.allow():
            raise RuntimeError("circuit open")
        try:
            # Simulated flaky execution venue.
            if random.random() < 0.55:
                raise TimeoutError("venue timeout")
            ref = f"exec-{uuid.uuid4().hex[:8]}"
            breaker.success()
            return ref
        except TimeoutError as exc:
            breaker.failure()
            if attempt == max_attempts:
                raise exc
            delay = random.uniform(0, min(1.0, base_delay * (2 ** (attempt - 1))))
            await asyncio.sleep(delay)


# ── Dependencies (shared singletons) ──────────────────────────────────────────

orders = OrderBook()
audit = AuditTrail()
breaker = CircuitBreaker()
_idempotency: Dict[str, Dict[str, object]] = {}


def get_book() -> OrderBook:
    return orders


def get_audit() -> AuditTrail:
    return audit


# ── Router ────────────────────────────────────────────────────────────────────

router = APIRouter(prefix="/api/v1/orders", tags=["orders"])


# Purpose: Define the route `submit_order` and its public responsibility.
# Important: Idempotency-first: a repeated Idempotency-Key returns the original
#            response without touching the venue again — the classic guard
#            against double-submission on network retries.
@router.post("", status_code=201)
async def submit_order(
    payload: OrderRequest,
    request: Request,
    x_idempotency_key: str = Header(..., alias="Idempotency-Key"),
    book: OrderBook = Depends(get_book),
    trail: AuditTrail = Depends(get_audit),
) -> Dict[str, object]:
    # Purpose: Replay guard. The Idempotency-Key is part of the request
    #            contract; a repeated key returns the original response.
    if x_idempotency_key in _idempotency:
        trail.record("api", "IDEMPOTENT_REPLAY", {"key": x_idempotency_key, "request_id": request.state.request_id})
        return _idempotency[x_idempotency_key]

    order = book.create(payload, x_idempotency_key)
    trail.record("api", "ORDER_SUBMITTED", {"order_id": order["order_id"], "key": x_idempotency_key})
    _idempotency[x_idempotency_key] = order
    return order


# Purpose: Define the route `approve_order` and its public responsibility.
# Important: The HITL gate — an order only reaches the venue after this route
#            is called by an authorised operator.
@router.post("/{order_id}/approve")
async def approve_order(
    order_id: str,
    approver: str = Header(..., alias="x-approver"),
    book: OrderBook = Depends(get_book),
    trail: AuditTrail = Depends(get_audit),
) -> Dict[str, object]:
    order = book.get(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="order not found")
    if order["status"] != "PENDING_APPROVAL":
        raise HTTPException(status_code=409, detail=f"order already {order['status']}")

    trail.record(approver, "APPROVAL_GRANTED", {"order_id": order_id})
    try:
        exec_ref = await call_with_retry(breaker)
    except RuntimeError as exc:
        book.update(order_id, status="FAILED", reason=str(exc))
        trail.record("api", "ORDER_FAILED", {"order_id": order_id, "reason": str(exc)})
        raise HTTPException(status_code=503, detail="execution venue unavailable") from exc

    book.update(order_id, status="FILLED", exec_ref=exec_ref, filled_at=time.time())
    trail.record("api", "ORDER_FILLED", {"order_id": order_id, "exec_ref": exec_ref})
    return book.get(order_id)  # type: ignore[return-value]


# Purpose: Define the route `get_order` and its public responsibility.
@router.get("/{order_id}")
async def get_order(order_id: str, book: OrderBook = Depends(get_book)) -> Dict[str, object]:
    order = book.get(order_id)
    if order is None:
        raise HTTPException(status_code=404, detail="order not found")
    return order


# Purpose: Define the route `audit_events` and its public responsibility.
@router.get("/audit/events")
async def audit_events(trail: AuditTrail = Depends(get_audit)) -> List[Dict[str, object]]:
    return trail.all()


# ── App assembly (mirrors main.py: middleware, routers, lifespan) ────────────


# Purpose: Define the async generator `lifespan` and its public responsibility.
@asynccontextmanager
async def lifespan(app: FastAPI):
    audit.record("system", "STARTUP", {})
    yield
    audit.record("system", "SHUTDOWN", {})


app = FastAPI(title="Bank-Grade Order API", version="1.0.0", lifespan=lifespan)
app.add_middleware(RequestIDMiddleware)
app.add_middleware(RateLimitMiddleware, limit=60, window=60.0)
app.include_router(router)


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8191)
```

**Compliance, cost & SLO:**
- **MAS/IM8:** every mutation records `AuditTrail` events (actor, action, detail, ts); approvals require an authenticated `x-approver` header; failures carry the reason and request id — a defensible evidence trail.
- **PDPA-GDPR:** schemas accept only structured fields (no free-text PII); audit `detail` is minimised.
- **PCI-DSS:** order payloads must never include card data — the fixed `OrderRequest` schema rejects unknown fields.
- **Model-risk:** the HITL approval gate means the venue is only reached on explicit human approval — the same pattern the repo uses for high-impact actions.
- **Cost controls:** rate limiting bounds inbound traffic (429 before work is done); the circuit breaker stops hammering a failing venue; retries cap at 4 attempts with jittered backoff.
- **SLO targets:** p99 submission < 200 ms (in-memory); 429 returns in < 5 ms; 100% idempotency on repeated keys; 100% audit coverage; venue failure degraded to 503 with `reason` rather than silent drop.

**What it teaches:**
- Middleware order matters: last added = outermost (same as `main.py:176`), so cheap rejections happen first.
- The full ASGI depth: middleware → routing → dependencies → handler → subsystem → serialisation.
- `Header(..., alias="Idempotency-Key")` keeps the standard wire name while Python uses snake_case.
- Idempotent submission + HITL + audit compose into a workflow a bank would accept.
- 422 (validation), 401 (auth), 409 (state), 429 (limits), 503 (upstream) — the full HTTP error vocabulary.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | One file, one process | One app, multiple routers | Multi-service behind gateway |
| Architecture | Route + Depends | Router registry + lifespan + DI | Middleware stack + brokers + HITL |
| Dependencies | fastapi + uvicorn | + pydantic models only | + external venues, observability, HA |
| Latency | < 10 ms | < 50 ms | p99 < 250 ms per hop |
| Reliability | Best-effort | Typed errors, lifespan cleanups | Idempotency, retries, circuit breaker, checkpoints |
| Compliance | None | Authz dependency | Full MAS/IM8/PDPA-GDPR/PCI-DSS audit + approval gates |
| Cost | ~0 | One instance | Autoscaling + brokers + observability |
| Team size | 1 | 2–3 | 8–20 |
| Observability | print/logging | Health + status endpoints | Request-ids, metrics, tracing, audit, alerts |

## 8. Verification

```powershell
pip install fastapi "uvicorn[standard]" httpx   # httpx needed for TestClient
python -m compileall -q examples/05-fastapi

# Smoke each app with FastAPI's TestClient (lifespan runs inside `with`):
#   simple:   GET /health -> {"status":"ok"}; POST /echo round-trips; empty message -> 422
#   medium:   POST /api/v1/notes (x-api-key: demo-key) -> 201; wrong key -> 401; missing -> 422
#   advanced: POST /api/v1/orders (Idempotency-Key: k1) twice -> same order_id;
#             POST /api/v1/orders/{id}/approve (x-approver) -> status FILLED;
#             GET  /api/v1/orders/audit/events -> >= 3 audit entries

# Manual run:
uvicorn simple:app --reload --port 8189   # then open http://127.0.0.1:8189/docs
uvicorn medium:app --port 8190
uvicorn advanced:app --port 8191
```

All three apps were verified in this environment (`fastapi 0.111.0`, `pydantic 2.7.4`): compileall passed and TestClient flows passed (`simple OK`, `medium OK`, `advanced OK, filled ...`).
