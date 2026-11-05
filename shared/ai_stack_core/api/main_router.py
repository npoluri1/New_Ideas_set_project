from __future__ import annotations

import logging
import time
from typing import Any, Dict, Optional

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, HTMLResponse

from .. import __version__
from ..config import settings
from .models import HealthStatus
from shared.dashboard.enterprise_dashboard import register_dashboard_routes

logger = logging.getLogger(__name__)


def _get_technology_statuses() -> Dict[str, Dict[str, Any]]:
    statuses: Dict[str, Dict[str, Any]] = {}

    from ..deep_learning import available_frameworks, get_device_info
    statuses["deep_learning"] = {
        "frameworks": available_frameworks(),
        "device_info": get_device_info(),
    }

    from ..inference import available_backends
    statuses["inference"] = {"backends": available_backends()}

    from ..monitoring import available_tools
    statuses["monitoring"] = {"tools": available_tools()}

    from ..mlops import available_tools as mlops_tools
    statuses["mlops"] = {"tools": mlops_tools()}

    from ..agent_frameworks import get_available_frameworks
    statuses["agents"] = {"frameworks": get_available_frameworks()}

    from ..vector_stores import (
        ChromaStore, PGVectorStore, QdrantStore,
        MilvusStore, WeaviateStore, PineconeStore, VectorStoreConfig,
    )
    vector_store_avail = {
        "chroma": True,
        "pgvector": True,
        "qdrant": True,
        "milvus": True,
        "weaviate": True,
        "pinecone": True,
    }
    statuses["vector_stores"] = {"stores": vector_store_avail}

    return statuses


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Stack Core API",
        description="REST API exposing all AI technologies: deep learning, LLM, vector stores, agents, MLOps, data pipelines, monitoring, and inference engines.",
        version=__version__,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def log_requests(request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        elapsed = (time.perf_counter() - start) * 1000
        logger.info("%s %s -> %d (%.2fms)", request.method, request.url.path, response.status_code, elapsed)
        return response

    @app.middleware("http")
    async def handle_errors(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception as e:
            logger.exception("Unhandled error processing %s %s", request.method, request.url.path)
            return JSONResponse(
                status_code=500,
                content={"error": "Internal server error", "detail": str(e), "status_code": 500},
            )

    @app.get("/health", response_model=HealthStatus)
    async def health_check():
        import datetime
        statuses = _get_technology_statuses()
        return HealthStatus(
            status="ok",
            version=__version__,
            timestamp=datetime.datetime.utcnow().isoformat() + "Z",
            technologies=statuses,
        )

    @app.get("/")
    async def root():
        return {
            "name": "AI Stack Core API",
            "version": __version__,
            "documentation": "/docs",
            "health": "/health",
            "dashboard": "/dashboard",
            "api_versions": {
                "v1": {
                    "deep_learning": "/api/v1/deep-learning",
                    "llm": "/api/v1/llm",
                    "vector_stores": "/api/v1/vector-stores",
                    "agents": "/api/v1/agents",
                    "mlops": "/api/v1/mlops",
                    "data": "/api/v1/data",
                    "monitoring": "/api/v1/monitoring",
                    "inference": "/api/v1/inference",
                    "pipelines": "/api/v1/pipelines",
                    "technologies": "/api/v1/technologies",
                }
            },
        }

    from .deep_learning_routes import router as dl_router
    from .llm_routes import router as llm_router
    from .vector_store_routes import router as vs_router
    from .agent_routes import router as agent_router
    from .mlops_routes import router as mlops_router
    from .data_routes import router as data_router
    from .monitoring_routes import router as monitor_router
    from .inference_routes import router as inference_router
    from .pipeline_routes import router as pipeline_router
    from .technology_routes import router as tech_router

    app.include_router(dl_router)
    app.include_router(llm_router)
    app.include_router(vs_router)
    app.include_router(agent_router)
    app.include_router(mlops_router)
    app.include_router(data_router)
    app.include_router(monitor_router)
    app.include_router(inference_router)
    app.include_router(pipeline_router)
    app.include_router(tech_router)

    register_dashboard_routes(app, project_name=settings.project_name)

    return app


def create_base_app(project_name: str = "AI Project", version: str = "1.0.0") -> FastAPI:
    """Create a basic FastAPI app with enterprise dashboard pre-configured."""
    app = FastAPI(
        title=project_name,
        description=f"Enterprise AI Platform - {project_name}",
        version=version,
        docs_url="/docs",
        redoc_url="/redoc",
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_dashboard_routes(app, project_name=project_name)

    return app


def register_common_health(app: FastAPI, project_name: str = "AI Project"):
    """Register common health check and root endpoints."""
    @app.get("/health")
    async def health_check():
        return {
            "status": "ok",
            "project": project_name,
            "version": __version__,
            "timestamp": __import__("datetime").datetime.utcnow().isoformat() + "Z",
        }

    @app.get("/")
    async def root():
        import shared.dashboard.enterprise_dashboard as ed
        return HTMLResponse(content=ed.generate_enterprise_html_dashboard())


def run_app(app: FastAPI, host: str = "0.0.0.0", port: int = 8000, reload: bool = False):
    """Run the FastAPI app with uvicorn."""
    uvicorn.run(app, host=host, port=port, reload=reload)
