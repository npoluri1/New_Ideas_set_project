"""
Monitoring Module - Unified interface across Arize, WhyLabs, Evidently, LangSmith, and Phoenix.

Provides LLM evaluation, data drift detection, model performance monitoring,
trace analysis, and alerting for all major AI observability platforms.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

logger = logging.getLogger(__name__)

_TOOLS: dict[str, bool] = {}

# -- Arize AI -----------------------------------------------------------------
try:
    import arize  # noqa: F401
    _TOOLS["arize"] = True
except ImportError:
    _TOOLS["arize"] = False

if _TOOLS["arize"]:
    from .arize_monitor import (
        ArizeMonitor,
        ArizePhoenixClient,
        openinference_tracer,
    )
else:
    logger.warning("Arize not available — arize_monitor stubs unreachable")

# -- WhyLabs ------------------------------------------------------------------
try:
    import whylabs  # noqa: F401
    _TOOLS["whylabs"] = True
except ImportError:
    _TOOLS["whylabs"] = False

if _TOOLS["whylabs"]:
    from .whylabs_monitor import (
        WhyLabsMonitor,
        ProfileLogger,
        WhyLabsAlertConfig,
    )
else:
    logger.warning("WhyLabs not available — whylabs_monitor stubs unreachable")

# -- Evidently AI -------------------------------------------------------------
try:
    import evidently  # noqa: F401
    _TOOLS["evidently"] = True
except ImportError:
    _TOOLS["evidently"] = False

if _TOOLS["evidently"]:
    from .evidently_monitor import (
        EvidentlyMonitor,
        DataDriftDetector,
        ModelQualityMonitor,
    )
else:
    logger.warning("Evidently not available — evidently_monitor stubs unreachable")

# -- LangSmith ----------------------------------------------------------------
try:
    import langsmith  # noqa: F401
    _TOOLS["langsmith"] = True
except ImportError:
    _TOOLS["langsmith"] = False

if _TOOLS["langsmith"]:
    from .langsmith_monitor import (
        LangSmithMonitor,
        EvaluationRunner,
        FeedbackCollector,
    )
else:
    logger.warning("LangSmith not available — langsmith_monitor stubs unreachable")

# -- Phoenix ------------------------------------------------------------------
try:
    import phoenix  # noqa: F401
    _TOOLS["phoenix"] = True
except ImportError:
    _TOOLS["phoenix"] = False

if _TOOLS["phoenix"]:
    from .phoenix_monitor import (
        PhoenixMonitor,
        TraceExporter,
        SessionTracker,
    )
else:
    logger.warning("Phoenix not available — phoenix_monitor stubs unreachable")


__all__ = [
    "ArizeMonitor",
    "ArizePhoenixClient",
    "openinference_tracer",
    "WhyLabsMonitor",
    "ProfileLogger",
    "WhyLabsAlertConfig",
    "EvidentlyMonitor",
    "DataDriftDetector",
    "ModelQualityMonitor",
    "LangSmithMonitor",
    "EvaluationRunner",
    "FeedbackCollector",
    "PhoenixMonitor",
    "TraceExporter",
    "SessionTracker",
    "available_tools",
]


def available_tools() -> dict[str, bool]:
    return dict(_TOOLS)
