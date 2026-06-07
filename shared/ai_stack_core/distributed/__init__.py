from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

__all__ = ["RayCluster", "RayTuneJob", "RayServeDeployment", "available_tools"]

_TOOLS: dict[str, bool] = {}

try:
    import ray  # noqa: F401
    _TOOLS["ray"] = True
except ImportError:
    _TOOLS["ray"] = False

if _TOOLS["ray"]:
    from .ray_cluster import RayCluster, RayTuneJob, RayServeDeployment
else:
    logger.warning("Ray not available")


def available_tools() -> dict[str, bool]:
    return dict(_TOOLS)
