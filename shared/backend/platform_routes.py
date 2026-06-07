"""
Platform Routes — Project Management, SSE Streaming, Dashboard
===============================================================
Extends the existing AI Stack Core API with:
- /api/platform/projects — list/search all 256 projects
- /api/platform/projects/{name} — project detail
- /api/platform/dashboard — live dashboard data
- /api/platform/execute/{name} — execute a project
- /api/platform/realtime — SSE stream
- /platform/dashboard — beautiful HTML dashboard
- /api/platform/models — model info
"""

from __future__ import annotations

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse, StreamingResponse

from shared.dashboard import (
    get_dashboard_home,
    get_projects_list,
    get_project_detail,
    get_models_info,
    generate_html_dashboard,
)
from shared.orchestrator import engine, ProjectCategory
from shared.realtime import event_bus, ticker, order_book

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/platform", tags=["Platform"])


@router.get("/dashboard")
async def dashboard():
    return get_dashboard_home()


@router.get("/projects")
async def list_projects(
    category: str = Query("", description="Filter by category"),
    limit: int = Query(50, ge=1, le=256),
    offset: int = Query(0, ge=0),
):
    return get_projects_list(category=category, limit=limit, offset=offset)


@router.get("/projects/{name}")
async def project_detail(name: str):
    detail = get_project_detail(name)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Project '{name}' not found")
    return detail


@router.get("/models")
async def models():
    return get_models_info()


@router.get("/categories")
async def categories():
    stats = engine.get_stats()
    return {"categories": stats.get("categories", {})}


@router.get("/realtime")
async def realtime_data():
    """Get latest real-time event data (polling fallback)."""
    from shared.realtime import event_bus, ticker, order_book
    return {
        "events": event_bus.get_all_project_events(limit=20),
        "ticker": ticker.last_n_ticks(20),
        "order_book_depth": order_book.get_depth(),
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.post("/execute/{name}")
async def execute_project(name: str, input_data: Optional[dict] = None):
    spec = engine.get_project(name)
    if not spec:
        raise HTTPException(status_code=404, detail=f"Project '{name}' not found")
    result = await engine.execute_project(name, input_data or {"input": f"Execute {spec.display_name}"})
    return {"status": "ok", "result": result}


@router.post("/execute/category/{category}")
async def execute_category(category: str):
    try:
        cat = ProjectCategory(category)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid category: {category}")
    result = await engine.run_category(cat)
    return {"status": "ok", "results": result}


@router.post("/execute/all")
async def execute_all():
    result = await engine.run_all_projects()
    return {"status": "ok", "executed": len(result.get("results", {})), "total": result.get("total_projects", 0)}


@router.get("/stats")
async def stats():
    return engine.get_stats()


# SSE streaming endpoint
@router.get("/stream")
async def sse_stream(request: Request):
    async def event_generator():
        while True:
            if await request.is_disconnected():
                break
            try:
                data = {
                    "events": event_bus.get_all_project_events(limit=5),
                    "ticker": ticker.last_n_ticks(5),
                    "order_book": order_book.get_depth(),
                    "timestamp": datetime.utcnow().isoformat(),
                }
                yield f"data: {json.dumps(data)}\n\n"
            except Exception:
                break
            await asyncio.sleep(1)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# HTML dashboard
@router.get("/html-dashboard", response_class=HTMLResponse)
async def html_dashboard():
    return generate_html_dashboard()
