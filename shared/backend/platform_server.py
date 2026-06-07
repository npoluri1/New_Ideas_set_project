"""
Standalone Platform Server — Lightweight FastAPI App
=====================================================
No heavy external dependencies. Serves:
  - Health check
  - Platform dashboard (256 projects)
  - Project management API
  - SSE streaming
  - HTML dashboard

Usage:
    uvicorn shared.backend.platform_server:app --reload --port 8000
"""

from __future__ import annotations

import json
import logging
import os
import time
import asyncio
from datetime import datetime
from typing import Optional

from fastapi import FastAPI, HTTPException, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse

logger = logging.getLogger(__name__)

app = FastAPI(
    title="Universal AI Project Platform",
    description="256 next-generation AI projects with real-time execution",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

import shared.dashboard as dashboard
from shared.orchestrator import engine, ProjectCategory, ProjectSpec

# Register all projects
PROJECTS_DIR = os.path.dirname(os.path.dirname(os.path.dirname(__file__)))
_registered = 0
for entry in sorted(os.listdir(PROJECTS_DIR)):
    full_path = os.path.join(PROJECTS_DIR, entry)
    if os.path.isdir(full_path) and not entry.startswith(".") and entry not in ("shared", "tests", ".git", "__pycache__"):
        from shared.domain_templates import get_project_spec_for_directory
        spec_dict = get_project_spec_for_directory(entry)
        if spec_dict:
            try:
                spec = ProjectSpec(**spec_dict)
                engine.register_project(spec)
                _registered += 1
            except Exception as e:
                logger.warning(f"Failed to register {entry}: {e}")

logger.info(f"Registered {_registered} projects")


@app.get("/")
async def root():
    return {
        "name": "Universal AI Project Platform",
        "version": "3.0.0",
        "projects": len(engine._projects),
        "agents": len(engine._agents),
        "docs": "/docs",
        "health": "/health",
        "dashboard": "/api/platform/html-dashboard",
    }


@app.get("/health")
async def health():
    return {
        "status": "ok",
        "version": "3.0.0",
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "projects_registered": len(engine._projects),
        "agents": len(engine._agents),
    }


# === Platform API Routes ===

@app.get("/api/platform/dashboard")
async def platform_dashboard():
    return dashboard.get_dashboard_home()


@app.get("/api/platform/projects")
async def list_projects(
    category: str = Query(""),
    limit: int = Query(50, ge=1, le=256),
    offset: int = Query(0, ge=0),
):
    return dashboard.get_projects_list(category=category, limit=limit, offset=offset)


@app.get("/api/platform/projects/{name}")
async def project_detail(name: str):
    detail = dashboard.get_project_detail(name)
    if not detail:
        raise HTTPException(status_code=404, detail=f"Project '{name}' not found")
    return detail


@app.get("/api/platform/models")
async def models():
    return dashboard.get_models_info()


@app.get("/api/platform/categories")
async def categories():
    stats = engine.get_stats()
    return {"categories": stats.get("categories", {})}


@app.get("/api/platform/realtime")
async def realtime_data():
    from shared.realtime import event_bus, ticker, order_book
    return {
        "events": event_bus.get_all_project_events(limit=20),
        "ticker": ticker.last_n_ticks(20),
        "order_book_depth": order_book.get_depth(),
        "timestamp": datetime.utcnow().isoformat(),
    }


@app.post("/api/platform/execute/{name}")
async def execute_project(name: str):
    spec = engine.get_project(name)
    if not spec:
        raise HTTPException(status_code=404, detail=f"Project '{name}' not found")
    result = await engine.execute_project(name, {"input": f"Execute {spec.display_name}"})
    return {"status": "ok", "result": result}


@app.post("/api/platform/execute/category/{category}")
async def execute_category(category: str):
    try:
        cat = ProjectCategory(category)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid category: {category}")
    result = await engine.run_category(cat)
    return {"status": "ok", "results": result}


@app.post("/api/platform/execute/all")
async def execute_all():
    result = await engine.run_all_projects()
    return {"status": "ok", "executed": len(result.get("results", {})), "total": result.get("total_projects", 0)}


@app.get("/api/platform/stats")
async def stats():
    return engine.get_stats()


@app.get("/api/platform/stream")
async def sse_stream(request: Request):
    async def event_generator():
        while True:
            if await request.is_disconnected():
                break
            try:
                from shared.realtime import event_bus, ticker, order_book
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


@app.get("/api/platform/html-dashboard", response_class=HTMLResponse)
async def html_dashboard():
    return dashboard.generate_html_dashboard()


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    uvicorn.run("shared.backend.platform_server:app", host=host, port=port, reload=True, log_level="info")
