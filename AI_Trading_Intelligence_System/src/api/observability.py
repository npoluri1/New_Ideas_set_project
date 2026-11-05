"""Observability API Routes — Traces, metrics, and logs."""
# AUTO-DOCUMENTATION: logical comments: src/api/observability.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from datetime import datetime
from fastapi import APIRouter
router = APIRouter(prefix="/observability", tags=["observability"])

_tracer = None
_metrics = None


# Purpose: Define the function `init_obs_routes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def init_obs_routes(tracer, metrics):
    global _tracer, _metrics
    _tracer = tracer
    _metrics = metrics


# Purpose: Define the async function `get_traces` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/traces")
async def get_traces(limit: int = 50):
    if not _tracer:
        return {"traces": []}
    return {"traces": _tracer.get_recent(limit)}


# Purpose: Define the async function `get_trace` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/traces/{trace_id}")
async def get_trace(trace_id: str):
    if not _tracer:
        return {"trace": []}
    return {"trace": _tracer.get_trace(trace_id)}


# Purpose: Define the async function `get_metrics` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/metrics")
async def get_metrics():
    if not _metrics:
        return {"metrics": {}}
    return _metrics.summary()


# Purpose: Define the async function `llm_metrics` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/metrics/llm")
async def llm_metrics():
    if not _metrics:
        return {}
    return {
        "calls": _metrics.get_counter("llm_calls_total"),
        "tokens": _metrics.get_counter("llm_tokens_total"),
        "latency": _metrics.get_histogram_stats("llm_latency_ms"),
        "cost": _metrics.get_histogram_stats("llm_cost_usd"),
    }


# Purpose: Define the async function `health` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/health")
async def health():
    return {"status": "healthy", "service": "AI-Trading-Intelligence", "timestamp": datetime.now().isoformat()}
