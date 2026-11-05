# AUTO-DOCUMENTATION: logical comments: examples/10-mcp/simple.py
# Purpose: Mini JSON-RPC-style MCP server: initialize -> tools/list ->
#          resources/read -> tools/call, with capability advertisement.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
from typing import Any, Callable, Dict, List


# Purpose: Define the class `MCPResponse` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MCPResponse:
    """Standard response envelope: JSON-RPC-ish (jsonrpc, id, result|error)."""

    def __init__(self, request_id, result=None, error=None):
        self.jsonrpc = "2.0"
        self.id = request_id
        self.result = result
        self.error = error

    def to_dict(self) -> Dict[str, Any]:
        payload = {"jsonrpc": self.jsonrpc, "id": self.id}
        if self.error is not None:
            payload["error"] = self.error
        else:
            payload["result"] = self.result
        return payload


# Purpose: Define the class `MiniMCPServer` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MiniMCPServer:
    """The smallest useful MCP host: register capabilities, serve discovery + calls."""

    def __init__(self, name: str = "mini-mcp", version: str = "0.1.0"):
        self.name = name
        self.version = version
        self._tools: Dict[str, Callable] = {}
        self._resources: Dict[str, Dict[str, str]] = {}

    def register_tool(self, name: str, handler: Callable) -> None:
        self._tools[name] = handler

    def register_resource(self, uri: str, name: str, description: str = "") -> None:
        self._resources[uri] = {"name": name, "description": description,
                                "mime_type": "text/plain"}

    def handle(self, message: Dict[str, Any]) -> MCPResponse:
        """Dispatch a single JSON-RPC-ish request."""
        method = message.get("method")
        request_id = message.get("id")
        params = message.get("params", {})

        if method == "initialize":
            # Capability advertisement: tell the client what this server offers.
            return MCPResponse(request_id, {
                "protocolVersion": "1.0",
                "capabilities": {
                    "tools": {"listChanged": False},
                    "resources": {"subscribe": False},
                },
                "serverInfo": {"name": self.name, "version": self.version},
            })

        if method == "tools/list":
            return MCPResponse(request_id, {
                "tools": [{"name": name, "description": getattr(handler, "__doc__", "") or ""}
                          for name, handler in self._tools.items()],
            })

        if method == "resources/read":
            uri = params.get("uri")
            if uri not in self._resources:
                return MCPResponse(request_id, error={"code": -32002, "message": f"resource {uri} not found"})
            return MCPResponse(request_id, {"contents": [
                {"uri": uri, "mimeType": "text/plain", "text": json.dumps(self._resources[uri])},
            ]})

        if method == "tools/call":
            name = params.get("name")
            arguments = params.get("arguments", {})
            handler = self._tools.get(name)
            if handler is None:
                return MCPResponse(request_id, error={"code": -32602, "message": f"tool {name} not found"})
            try:
                result = handler(**arguments)
            except Exception as exc:
                return MCPResponse(request_id, error={"code": -32603, "message": str(exc)})
            return MCPResponse(request_id, {"content": [{"type": "text", "text": json.dumps(result)}]})

        return MCPResponse(request_id, error={"code": -32601, "message": f"method {method} not found"})


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    server = MiniMCPServer(name="market-mcp", version="1.0.0")
    server.register_tool("market_quote", lambda symbol="AAPL": {"symbol": symbol, "price": 212.4})
    server.register_tool("calculator", lambda expression="1+1": {"result": eval(expression) if expression else 0})
    server.register_resource("market://aapl", "AAPL snapshot", "Live market snapshot")

    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "id": 3, "method": "resources/read", "params": {"uri": "market://aapl"}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "market_quote", "arguments": {"symbol": "TSLA"}}},
    ]
    for message in messages:
        print(json.dumps(server.handle(message).to_dict()))


if __name__ == "__main__":
    main()
