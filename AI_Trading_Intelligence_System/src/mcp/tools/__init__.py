"""MCP Tools — Built-in tool implementations for the MCP server.

The tool library is governed by ``ToolRegistry`` (allowlist + schema validation
+ rate limiting + audit logging) and split by domain:

  - ``registry``   : the governed registry and execution surface
  - ``financial``  : read-only market/portfolio/risk tools
  - ``safety``     : guardrail-aware safety and governance tools

All tools are READ-ONLY by design; order execution stays behind the OMS API
with human approval (guide: human-in-the-loop for high-impact actions).
"""
# AUTO-DOCUMENTATION: logical comments: src/mcp/tools/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from .registry import ToolRegistry, RegisteredTool, ToolCallRecord, ToolResult
from .financial import register_financial_tools
from .safety import register_safety_tools
from .graphs import register_graph_tools

__all__ = [
    "ToolRegistry",
    "RegisteredTool",
    "ToolCallRecord",
    "ToolResult",
    "register_financial_tools",
    "register_safety_tools",
    "register_graph_tools",
]


# Purpose: Define the function `build_default_registry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_default_registry() -> ToolRegistry:
    """Build a fully-populated, governed tool registry for the whole platform.

    Registers the financial, safety, and graph-engineering tool sets so agents,
    the REAct engine, and the MCP server all share one governed tool surface.
    """
    registry = ToolRegistry()
    register_financial_tools(registry)
    register_safety_tools(registry)
    register_graph_tools(registry)
    return registry
