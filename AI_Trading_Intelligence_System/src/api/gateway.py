"""Gateway API Routes — AI Gateway status, stats, and configuration."""
# AUTO-DOCUMENTATION: logical comments: src/api/gateway.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import Any, Dict, Optional
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/gateway", tags=["gateway"])

_gateway = None


# Purpose: Define the function `init_gateway_routes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def init_gateway_routes(gateway):
    global _gateway
    _gateway = gateway


# Purpose: Define the class `GatewayConfigUpdate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GatewayConfigUpdate(BaseModel):
    daily_budget: Optional[float] = None
    rate_limit_requests: Optional[int] = None
    cache_ttl: Optional[int] = None


# Purpose: Define the async function `gateway_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/stats")
async def gateway_stats():
    if not _gateway:
        return {"status": "error", "message": "Gateway not initialized"}
    return _gateway.stats()


# Purpose: Define the async function `update_config` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/config")
async def update_config(req: GatewayConfigUpdate):
    if not _gateway:
        return {"status": "error"}
    if req.daily_budget is not None:
        _gateway.daily_budget = req.daily_budget
    if req.rate_limit_requests is not None:
        _gateway.rate_limiter.max_requests = req.rate_limit_requests
    if req.cache_ttl is not None:
        _gateway.cache.ttl = req.cache_ttl
    return {"status": "success", "updated": req.model_dump(exclude_none=True), "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `invalidate_cache` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/cache/invalidate")
async def invalidate_cache():
    if not _gateway:
        return {"status": "error"}
    _gateway.cache.invalidate()
    return {"status": "success", "message": "Cache invalidated", "timestamp": datetime.now().isoformat()}
