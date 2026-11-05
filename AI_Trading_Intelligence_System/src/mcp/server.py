"""
MCP Server — Hosts MCP tools and exposes them as an HTTP API.
Implements the MCP server-side protocol for tool discovery and execution.
"""
# AUTO-DOCUMENTATION: logical comments: src/mcp/server.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from .protocol import MCPProtocol
from .tools import build_default_registry

log = logging.getLogger("mcp_server")


# Purpose: Define the class `MCPToolCallRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MCPToolCallRequest(BaseModel):
    tool: str
    arguments: Dict[str, Any] = {}


# Purpose: Define the class `MCPServer` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MCPServer:
    """MCP Server — exposes tools via HTTP and manages tool lifecycle."""

    def __init__(self):
        self.protocol = MCPProtocol()
        self.registry = build_default_registry()
        self.router = APIRouter(prefix="/mcp", tags=["mcp"])
        self._setup_routes()
        self._register_governed_tools()

    def _register_governed_tools(self):
        """Expose every governed ToolRegistry tool through the MCP protocol.

        Handlers delegate to ``self.registry.call`` so schema validation, rate
        limiting, allowlist enforcement, and audit logging apply uniformly.
        """
        for t in self.registry.list():
            tool_name = t["name"]

            async def _handler(_tool_name=tool_name, **kwargs):
                return await self.registry.call(_tool_name, kwargs or {})

            self.protocol.register_tool(
                name=tool_name,
                description=t["description"],
                input_schema=t.get("input_schema") or {},
                handler=_handler,
            )

    def _setup_routes(self):
        @self.router.get("/tools")
        async def list_tools():
            return {"tools": self.protocol.list_tools(), "count": len(self.protocol._tools)}

        @self.router.get("/tools/governed")
        async def list_governed_tools():
            return {
                "tools": self.registry.list(),
                "count": len(self.registry._tools),
                "stats": self.registry.stats(),
            }

        @self.router.get("/resources")
        async def list_resources():
            return {"resources": self.protocol.list_resources()}

        @self.router.post("/tools/call")
        async def call_tool(req: MCPToolCallRequest):
            result = await self.protocol.call_tool(req.tool, req.arguments)
            return result.model_dump()

        @self.router.post("/tools/governed/call")
        async def call_governed_tool(req: MCPToolCallRequest):
            return (await self.registry.call(req.tool, req.arguments)).model_dump()

        @self.router.get("/stats")
        async def mcp_stats():
            stats = self.protocol.get_stats()
            stats["governed"] = self.registry.stats()
            return stats

    def register_tool(self, name: str, description: str, handler, input_schema: Dict = None):
        self.protocol.register_tool(name, description, handler, input_schema)

    def register_resource(self, uri: str, name: str, description: str = ""):
        self.protocol.register_resource(uri, name, description)

    def get_router(self):
        return self.router
