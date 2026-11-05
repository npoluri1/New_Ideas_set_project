"""Observability — Tracing, metrics, structured logging, and dashboard data."""
# AUTO-DOCUMENTATION: logical comments: src/observability/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from .tracing import Tracer, TraceSpan
from .metrics import MetricsCollector
from .logging_config import setup_logging
