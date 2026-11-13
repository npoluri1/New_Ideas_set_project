import json
import logging
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class MCPTool:
    def __init__(
        self,
        name: str,
        description: str,
        handler: Callable,
        input_schema: Optional[dict] = None,
    ):
        self.name = name
        self.description = description
        self.handler = handler
        self.input_schema = input_schema or {"type": "object", "properties": {}}

    def to_manifest(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": self.input_schema,
        }


class MCPBridge:
    def __init__(self):
        self.tools: dict[str, MCPTool] = {}
        self._initialized = False

    async def initialize(self):
        self._initialized = True
        logger.info("MCPBridge initialized with %d tools", len(self.tools))

    def register_tool(
        self,
        name: str,
        description: str,
        handler: Callable,
        input_schema: Optional[dict] = None,
    ):
        tool = MCPTool(name, description, handler, input_schema)
        self.tools[name] = tool
        logger.debug("MCP tool registered: %s", name)

    async def call_tool(self, tool_name: str, arguments: dict) -> dict:
        tool = self.tools.get(tool_name)
        if not tool:
            raise ValueError(f"Unknown MCP tool: {tool_name}")
        try:
            result = await tool.handler(**arguments)
            return {"content": [{"type": "text", "text": json.dumps(result, default=str)}]}
        except Exception as e:
            logger.error("MCP tool %s failed: %s", tool_name, e)
            return {"isError": True, "content": [{"type": "text", "text": str(e)}]}

    def get_manifest(self) -> dict:
        return {
            "protocol": "mcp",
            "version": "1.0",
            "tools": [t.to_manifest() for t in self.tools.values()],
        }

    async def shutdown(self):
        self.tools.clear()
        self._initialized = False
        logger.info("MCPBridge shut down")
