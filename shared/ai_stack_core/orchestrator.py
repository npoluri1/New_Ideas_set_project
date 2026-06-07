import asyncio
import logging
import time
from typing import Any, Callable, Dict, List, Optional, Type
from dataclasses import dataclass, field
from enum import Enum

logger = logging.getLogger(__name__)


class TechnologyCategory(str, Enum):
    DEEP_LEARNING = "deep_learning"
    LLM = "llm"
    VECTOR_STORE = "vector_store"
    AGENT_FRAMEWORK = "agent_framework"
    MLOPS = "mlops"
    DATA_PIPELINE = "data_pipeline"
    MONITORING = "monitoring"
    INFERENCE = "inference"
    FINE_TUNING = "fine_tuning"
    DISTRIBUTED = "distributed"
    REGISTRY = "registry"
    DEPLOYMENT = "deployment"


@dataclass
class TechnologyInfo:
    name: str
    category: TechnologyCategory
    version: str
    description: str
    status: str = "inactive"
    latency_ms: float = 0.0
    error: Optional[str] = None


class TechnologyRegistry:
    def __init__(self):
        self._technologies: Dict[str, TechnologyInfo] = {}
        self._providers: Dict[str, Any] = {}

    def register(self, name: str, category: TechnologyCategory, version: str, description: str, provider: Optional[Any] = None):
        self._technologies[name] = TechnologyInfo(
            name=name, category=category, version=version, description=description
        )
        if provider:
            self._providers[name] = provider

    def get_info(self, name: str) -> Optional[TechnologyInfo]:
        return self._technologies.get(name)

    def get_provider(self, name: str) -> Optional[Any]:
        return self._providers.get(name)

    def list_technologies(self, category: Optional[TechnologyCategory] = None) -> List[TechnologyInfo]:
        if category:
            return [t for t in self._technologies.values() if t.category == category]
        return list(self._technologies.values())

    def all_names(self) -> List[str]:
        return list(self._technologies.keys())


class AIStackOrchestrator:
    def __init__(self, project_name: str = "AIStackProject"):
        self.project_name = project_name
        self.registry = TechnologyRegistry()
        self._pipeline_steps: List[Dict[str, Any]] = []
        self._active_pipelines: Dict[str, Any] = {}

    def register_technology(self, name: str, category: TechnologyCategory, version: str, description: str, provider: Optional[Any] = None):
        self.registry.register(name, category, version, description, provider)

    def build_pipeline(self, name: str, steps: List[Dict[str, Any]]):
        self._pipeline_steps = steps
        self._active_pipelines[name] = {"steps": steps, "status": "ready"}

    async def execute_pipeline(self, name: str, input_data: Any = None) -> Dict[str, Any]:
        pipeline = self._active_pipelines.get(name)
        if not pipeline:
            return {"error": f"Pipeline '{name}' not found"}

        results = {}
        pipeline["status"] = "running"
        pipeline["started_at"] = time.time()

        try:
            for step in pipeline["steps"]:
                tech_name = step.get("technology")
                action = step.get("action")
                params = step.get("params", {})

                provider = self.registry.get_provider(tech_name)
                if provider and hasattr(provider, action):
                    start = time.time()
                    result = await asyncio.to_thread(getattr(provider, action), **params) if asyncio.iscoroutinefunction(getattr(provider, action)) else getattr(provider, action)(**params)
                    elapsed = (time.time() - start) * 1000

                    tech_info = self.registry.get_info(tech_name)
                    if tech_info:
                        tech_info.latency_ms = elapsed
                        tech_info.status = "active"

                    results[step.get("name", tech_name)] = {
                        "result": result,
                        "latency_ms": elapsed,
                        "technology": tech_name
                    }

            pipeline["status"] = "completed"
            pipeline["results"] = results
            pipeline["duration_ms"] = (time.time() - pipeline["started_at"]) * 1000

        except Exception as e:
            pipeline["status"] = "failed"
            pipeline["error"] = str(e)
            logger.error(f"Pipeline '{name}' failed: {e}")

        return pipeline
