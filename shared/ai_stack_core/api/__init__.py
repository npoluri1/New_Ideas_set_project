from .main_router import create_app
from . import (
    deep_learning_routes,
    llm_routes,
    vector_store_routes,
    agent_routes,
    mlops_routes,
    data_routes,
    monitoring_routes,
    inference_routes,
    pipeline_routes,
    technology_routes,
)

__all__ = [
    "create_app",
    "deep_learning_routes",
    "llm_routes",
    "vector_store_routes",
    "agent_routes",
    "mlops_routes",
    "data_routes",
    "monitoring_routes",
    "inference_routes",
    "pipeline_routes",
    "technology_routes",
]
