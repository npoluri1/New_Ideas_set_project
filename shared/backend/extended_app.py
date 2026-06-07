"""
Extended FastAPI App — Merges AI Stack Core + Platform Routes
=============================================================
Usage:
    uvicorn shared.backend.extended_app:app --reload --port 8000
"""

from __future__ import annotations

import logging
import os
import time

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    """Create the extended FastAPI app combining AI Stack Core + Platform routes."""
    # Import and use existing AI Stack Core app as base
    from shared.ai_stack_core.api.main_router import create_app as create_core_app

    app = create_core_app()

    # Add CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Add platform routes
    from .platform_routes import router as platform_router
    app.include_router(platform_router)

    # Register project definitions from all 256 directories
    _register_all_projects(app)

    # Log all routes
    for route in app.routes:
        if hasattr(route, "methods") and hasattr(route, "path"):
            logger.debug("Route: %s %s", route.methods, route.path)

    logger.info("Platform API ready — served alongside AI Stack Core")
    return app


def _register_all_projects(app: FastAPI):
    """Auto-register all 256 project directories with the ProjectEngine."""
    from shared.orchestrator import engine, ProjectSpec
    from shared.domain_templates import get_project_spec_for_directory

    import os as _os

    projects_dir = _os.path.dirname(_os.path.dirname(_os.path.dirname(__file__)))
    registered = 0

    for entry in sorted(_os.listdir(projects_dir)):
        full_path = _os.path.join(projects_dir, entry)
        if _os.path.isdir(full_path) and not entry.startswith(".") and entry not in ("shared", "tests", ".git", "__pycache__"):
            spec_dict = get_project_spec_for_directory(entry)
            if spec_dict:
                spec = ProjectSpec(**spec_dict)
                engine.register_project(spec)
                registered += 1

    logger.info("Registered %d projects from directories", registered)


app = create_app()


if __name__ == "__main__":
    import uvicorn
    host = os.getenv("API_HOST", "0.0.0.0")
    port = int(os.getenv("API_PORT", "8000"))
    uvicorn.run("shared.backend.extended_app:app", host=host, port=port, reload=True, log_level="info")
