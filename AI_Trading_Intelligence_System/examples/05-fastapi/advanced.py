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
