from __future__ import annotations

import logging
import time
from typing import Dict

from fastapi import APIRouter, HTTPException, Path

from ..orchestrator import AIStackOrchestrator
from .models import (
    BuildPipelineRequest,
    ExecutePipelineRequest,
    PipelineStatusResponse,
    PipelinesListResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/pipelines", tags=["pipelines"])

_orchestrator: AIStackOrchestrator = AIStackOrchestrator()


@router.post("/build")
async def build_pipeline(req: BuildPipelineRequest):
    start = time.perf_counter()
    try:
        _orchestrator.build_pipeline(req.name, req.steps)
        elapsed = (time.perf_counter() - start) * 1000
        return {
            "name": req.name,
            "status": "built",
            "steps": len(req.steps),
            "duration_ms": round(elapsed, 2),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{name}/execute")
async def execute_pipeline(name: str = Path(...), req: ExecutePipelineRequest = None):
    start = time.perf_counter()
    try:
        input_data = req.input_data if req else None
        result = await _orchestrator.execute_pipeline(name, input_data)
        elapsed = (time.perf_counter() - start) * 1000
        result["api_duration_ms"] = round(elapsed, 2)
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{name}/status", response_model=PipelineStatusResponse)
async def pipeline_status(name: str = Path(...)):
    pipelines = getattr(_orchestrator, "_active_pipelines", {})
    pipeline = pipelines.get(name)
    if not pipeline:
        raise HTTPException(status_code=404, detail=f"Pipeline '{name}' not found")
    return PipelineStatusResponse(
        name=name,
        status=pipeline.get("status", "unknown"),
        started_at=pipeline.get("started_at"),
        duration_ms=pipeline.get("duration_ms"),
        results=pipeline.get("results"),
        error=pipeline.get("error"),
    )


@router.get("", response_model=PipelinesListResponse)
async def list_pipelines():
    pipelines = getattr(_orchestrator, "_active_pipelines", {})
    result = []
    for name, data in pipelines.items():
        result.append({
            "name": name,
            "status": data.get("status", "unknown"),
            "steps": len(data.get("steps", [])),
        })
    return PipelinesListResponse(pipelines=result)
