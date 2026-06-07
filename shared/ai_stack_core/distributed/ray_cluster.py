from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple, Type

logger = logging.getLogger(__name__)


@dataclass
class RayConfig:
    address: Optional[str] = None
    namespace: str = "ai-stack"
    runtime_env: Dict[str, Any] = field(default_factory=dict)
    ignore_reinit_error: bool = True
    log_to_driver: bool = True
    num_cpus: Optional[int] = None
    num_gpus: Optional[int] = None
    object_store_memory: Optional[int] = None
    temp_dir: Optional[str] = None
    dashboard_host: str = "127.0.0.1"
    dashboard_port: int = 8265
    include_dashboard: bool = True
    resources: Dict[str, float] = field(default_factory=dict)


class RayCluster:
    def __init__(self, config: Optional[RayConfig] = None):
        self.config = config or RayConfig()
        self._initialized = False

    def _import_ray(self):
        try:
            import ray
            return ray
        except ImportError as e:
            raise ImportError("Ray not installed. Install with: pip install ray") from e

    def start(self, **overrides: Any) -> None:
        ray = self._import_ray()
        for k, v in overrides.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        kwargs = {
            "namespace": self.config.namespace,
            "ignore_reinit_error": self.config.ignore_reinit_error,
            "log_to_driver": self.config.log_to_driver,
            "runtime_env": self.config.runtime_env,
            "include_dashboard": self.config.include_dashboard,
            "dashboard_host": self.config.dashboard_host,
            "dashboard_port": self.config.dashboard_port,
        }
        if self.config.address:
            kwargs["address"] = self.config.address
        if self.config.num_cpus:
            kwargs["num_cpus"] = self.config.num_cpus
        if self.config.num_gpus:
            kwargs["num_gpus"] = self.config.num_gpus
        if self.config.object_store_memory:
            kwargs["object_store_memory"] = self.config.object_store_memory
        if self.config.resources:
            kwargs["resources"] = self.config.resources
        ray.init(**kwargs)
        self._initialized = True
        logger.info("Ray initialized (namespace=%s, dashboard=%s:%d)",
                     self.config.namespace, self.config.dashboard_host, self.config.dashboard_port)

    def connect(self, address: str, **kwargs: Any) -> None:
        ray = self._import_ray()
        self.config.address = address
        ray.init(address=address, **kwargs)
        self._initialized = True

    def shutdown(self) -> None:
        if self._initialized:
            self._import_ray().shutdown()
            self._initialized = False

    @property
    def is_connected(self) -> bool:
        try:
            return self._import_ray().is_initialized()
        except Exception:
            return False

    def cluster_info(self) -> Dict[str, Any]:
        ray = self._import_ray()
        if not ray.is_initialized():
            return {"status": "not initialized"}
        try:
            return {
                "nodes": len(ray.nodes()),
                "cluster_resources": ray.cluster_resources(),
                "available_resources": ray.available_resources(),
                "namespace": ray.get_runtime_context().namespace,
            }
        except Exception as e:
            return {"error": str(e)}

    def remote(self, fn: Callable) -> Any:
        return self._import_ray().remote(fn)

    def put(self, obj: Any) -> Any:
        return self._import_ray().put(obj)

    def get(self, refs: Any, timeout: Optional[float] = None) -> Any:
        return self._import_ray().get(refs, timeout=timeout)

    def wait(self, refs: List[Any], num_returns: int = 1, timeout: Optional[float] = None) -> Tuple[List[Any], List[Any]]:
        return self._import_ray().wait(refs, num_returns=num_returns, timeout=timeout)

    def create_actor(self, cls: Type, *args: Any, **kwargs: Any) -> Any:
        ray = self._import_ray()
        return ray.remote(cls).remote(*args, **kwargs)

    def submit_task(self, fn: Callable, *args: Any, **kwargs: Any) -> Any:
        ray = self._import_ray()
        return ray.remote(fn).remote(*args, **kwargs)

    def object_store_stats(self) -> Dict[str, Any]:
        try:
            ray = self._import_ray()
            return {
                "object_store_memory": ray.cluster_resources().get("object_store_memory", "N/A"),
                "available": ray.available_resources().get("object_store_memory", "N/A"),
            }
        except Exception:
            return {}


@dataclass
class RayTuneConfig:
    metric: str = "loss"
    mode: str = "min"
    num_samples: int = 10
    max_concurrent: int = 2
    storage_path: str = "./ray_tune_results"
    name: str = "experiment"
    resources_per_trial: Dict[str, Any] = field(default_factory=lambda: {"cpu": 1, "gpu": 0.5})


class RayTuneJob:
    def __init__(self, config: Optional[RayTuneConfig] = None):
        self.config = config or RayTuneConfig()

    def _import_tune(self):
        try:
            from ray import tune
            from ray.tune import Tuner, TuneConfig as RTC, RunConfig
            return tune, Tuner, RTC, RunConfig
        except ImportError as e:
            raise ImportError("Ray Tune not installed") from e

    def hyperparameter_search(self, train_fn: Callable, param_space: Dict[str, Any]) -> Any:
        _, Tuner, RTC, RunConfig = self._import_tune()
        tuner = Tuner(
            train_fn, param_space=param_space,
            tune_config=RTC(metric=self.config.metric, mode=self.config.mode,
                            num_samples=self.config.num_samples,
                            max_concurrent_trials=self.config.max_concurrent),
            run_config=RunConfig(name=self.config.name, storage_path=self.config.storage_path),
        )
        return tuner.fit()

    def get_best_result(self, results: Any) -> Dict[str, Any]:
        try:
            best = results.get_best_result()
            return {"config": best.config, "metrics": best.metrics, "path": best.path}
        except Exception as e:
            return {"error": str(e)}


@dataclass
class RayServeConfig:
    deployment_name: str = "model"
    num_replicas: int = 1
    ray_actor_options: Dict[str, Any] = field(default_factory=lambda: {"num_gpus": 1})
    max_concurrent_queries: int = 100
    health_check_period_s: int = 10
    health_check_timeout_s: int = 30
    autoscaling_config: Optional[Dict[str, Any]] = None


class RayServeDeployment:
    def __init__(self, config: Optional[RayServeConfig] = None):
        self.config = config or RayServeConfig()

    def _import_serve(self):
        try:
            from ray import serve
            return serve
        except ImportError as e:
            raise ImportError("Ray Serve not installed") from e

    def deploy(self, deployment_class: Type, config: Optional[RayServeConfig] = None) -> Any:
        serve = self._import_serve()
        cfg = config or self.config
        serve.start(detached=True)
        dep = serve.deployment(
            deployment_class, name=cfg.deployment_name, num_replicas=cfg.num_replicas,
            ray_actor_options=cfg.ray_actor_options,
            max_concurrent_queries=cfg.max_concurrent_queries,
            health_check_period_s=cfg.health_check_period_s,
            health_check_timeout_s=cfg.health_check_timeout_s,
            autoscaling_config=cfg.autoscaling_config,
        )
        dep.deploy()
        logger.info("Deployed '%s' with %d replicas", cfg.deployment_name, cfg.num_replicas)
        return dep

    def list_deployments(self) -> List[Any]:
        return self._import_serve().list_deployments()

    def shutdown(self) -> None:
        self._import_serve().shutdown()
