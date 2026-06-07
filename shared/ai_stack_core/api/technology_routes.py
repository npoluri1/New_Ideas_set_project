from __future__ import annotations

import logging
from typing import Optional

from fastapi import APIRouter, HTTPException, Path, Query

from ..orchestrator import AIStackOrchestrator
from .models import (
    TechnologyInfoResponse,
    TechnologyListResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/technologies", tags=["technologies"])

_orchestrator: AIStackOrchestrator = AIStackOrchestrator()


@router.get("", response_model=TechnologyListResponse)
async def list_technologies(category: Optional[str] = Query(None, description="Filter by category")):
    from ..orchestrator import TechnologyCategory

    techs = _orchestrator.registry.list_technologies(
        category=TechnologyCategory(category) if category else None
    )
    items = [
        TechnologyInfoResponse(
            name=t.name, category=t.category.value if hasattr(t.category, "value") else str(t.category),
            version=t.version, description=t.description,
            status=t.status, latency_ms=t.latency_ms, error=t.error,
        )
        for t in techs
    ]
    return TechnologyListResponse(technologies=items, count=len(items))


@router.get("/category/{category}", response_model=TechnologyListResponse)
async def technologies_by_category(category: str = Path(...)):
    from ..orchestrator import TechnologyCategory

    try:
        cat = TechnologyCategory(category)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Invalid category: {category}")
    techs = _orchestrator.registry.list_technologies(category=cat)
    items = [
        TechnologyInfoResponse(
            name=t.name, category=t.category.value if hasattr(t.category, "value") else str(t.category),
            version=t.version, description=t.description,
            status=t.status, latency_ms=t.latency_ms, error=t.error,
        )
        for t in techs
    ]
    return TechnologyListResponse(technologies=items, count=len(items))


@router.get("/{name}", response_model=TechnologyInfoResponse)
async def technology_detail(name: str = Path(...)):
    tech = _orchestrator.registry.get_info(name)
    if not tech:
        raise HTTPException(status_code=404, detail=f"Technology '{name}' not found")
    return TechnologyInfoResponse(
        name=tech.name, category=tech.category.value if hasattr(tech.category, "value") else str(tech.category),
        version=tech.version, description=tech.description,
        status=tech.status, latency_ms=tech.latency_ms, error=tech.error,
    )
