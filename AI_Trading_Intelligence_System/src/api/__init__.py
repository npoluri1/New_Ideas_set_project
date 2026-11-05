"""API Routes — HTTP endpoints for all system components."""
# AUTO-DOCUMENTATION: logical comments: src/api/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from .agents import router as agents_router
from .rag import router as rag_router
from .gateway import router as gateway_router
from .workflows import router as workflows_router
from .evaluations import router as eval_router
from .observability import router as obs_router
from .fine_tuning import router as ft_router
from .trading import router as trading_router
