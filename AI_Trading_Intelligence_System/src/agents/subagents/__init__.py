"""Sub-agents for specialized tasks."""
# AUTO-DOCUMENTATION: logical comments: src/agents/subagents/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from .code_agent import CodeAgent
from .data_agent import DataAgent
from .validation_agent import ValidationAgent
