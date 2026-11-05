"""
MCP Protocol — Model Context Protocol implementation.
Provides standardized tool/resource interfaces for AI applications to access
databases, APIs, files, browsers, and business services.
"""
# AUTO-DOCUMENTATION: logical comments: src/mcp/protocol.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
import logging
from typing import Any, Dict, List, Optional
from enum import Enum

from pydantic import BaseModel, Field

log = logging.getLogger("mcp_protocol")


# Purpose: Define the class `MCPResourceType` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MCPResourceType(str, Enum):
    TOOL = "tool"
    RESOURCE = "resource"
    PROMPT = "prompt"


# Purpose: Define the class `MCPTool` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MCPTool(BaseModel):
    name: str
    description: str
    input_schema: Dict[str, Any] = {}
    annotations: Dict[str, Any] = {}


# Purpose: Define the class `MCPResource` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MCPResource(BaseModel):
    uri: str
    name: str
    description: str = ""
    mime_type: str = "text/plain"


# Purpose: Define the class `MCPToolCall` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MCPToolCall(BaseModel):
    name: str
    arguments: Dict[str, Any] = {}


# Purpose: Define the class `MCPToolResult` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MCPToolResult(BaseModel):
    content: List[Dict[str, Any]] = []
    is_error: bool = False


# Purpose: Define the class `MCPProtocol` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MCPProtocol:
    """
    Model Context Protocol implementation.
    Enables AI models to access external tools and resources through a standardized interface.
    """

    def __init__(self):
        self._tools: Dict[str, MCPTool] = {}
        self._resources: Dict[str, MCPResource] = {}
        self._tool_handlers: Dict[str, callable] = {}
        self._call_history: List[Dict] = []

    def register_tool(self, name: str, description: str, handler: callable,
                      input_schema: Dict[str, Any] = None):
        tool = MCPTool(name=name, description=description, input_schema=input_schema or {})
        self._tools[name] = tool
        self._tool_handlers[name] = handler
        log.info(f"[MCP] Registered tool: {name}")

    def register_resource(self, uri: str, name: str, description: str = "", mime_type: str = "text/plain"):
        resource = MCPResource(uri=uri, name=name, description=description, mime_type=mime_type)
        self._resources[uri] = resource
        log.info(f"[MCP] Registered resource: {uri}")

    async def call_tool(self, name: str, arguments: Dict[str, Any] = None) -> MCPToolResult:
        if name not in self._tool_handlers:
            return MCPToolResult(
                content=[{"type": "text", "text": f"Error: Tool '{name}' not found"}],
                is_error=True,
            )

        handler = self._tool_handlers[name]
        try:
            import inspect
            if inspect.iscoroutinefunction(handler):
                result = await handler(**(arguments or {}))
            else:
                result = handler(**(arguments or {}))

            self._call_history.append({
                "tool": name, "arguments": arguments, "success": True,
                "result_preview": str(result)[:200],
            })

            if isinstance(result, str):
                result = {"text": result}
            elif not isinstance(result, dict):
                result = {"text": str(result)}

            return MCPToolResult(content=[{"type": "text", "text": json.dumps(result, default=str)[:2000]}])

        except Exception as e:
            self._call_history.append({"tool": name, "arguments": arguments, "success": False, "error": str(e)})
            return MCPToolResult(
                content=[{"type": "text", "text": f"Error executing tool '{name}': {str(e)}"}],
                is_error=True,
            )

    def list_tools(self) -> List[Dict]:
        return [t.model_dump() for t in self._tools.values()]

    def list_resources(self) -> List[Dict]:
        return [r.model_dump() for r in self._resources.values()]

    def get_stats(self) -> Dict[str, Any]:
        return {
            "tools_registered": len(self._tools),
            "resources_registered": len(self._resources),
            "total_calls": len(self._call_history),
            "successful_calls": sum(1 for c in self._call_history if c.get("success")),
            "failed_calls": sum(1 for c in self._call_history if not c.get("success")),
        }
