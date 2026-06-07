from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

__all__ = ["HuggingFaceHub", "MLflowRegistry", "WandbArtifacts", "available_tools"]

_TOOLS: dict[str, bool] = {}

try:
    from huggingface_hub import HfApi  # noqa: F401
    _TOOLS["huggingface"] = True
except ImportError:
    _TOOLS["huggingface"] = False

if _TOOLS["huggingface"]:
    from .huggingface_hub import HuggingFaceHub
else:
    logger.warning("huggingface_hub not available")

try:
    import mlflow  # noqa: F401
    _TOOLS["mlflow"] = True
except ImportError:
    _TOOLS["mlflow"] = False

if _TOOLS["mlflow"]:
    from .mlflow_registry import MLflowRegistry
else:
    logger.warning("mlflow not available")

try:
    import wandb  # noqa: F401
    _TOOLS["wandb"] = True
except ImportError:
    _TOOLS["wandb"] = False

if _TOOLS["wandb"]:
    from .wandb_artifacts import WandbArtifacts
else:
    logger.warning("wandb not available")


def available_tools() -> dict[str, bool]:
    return dict(_TOOLS)
