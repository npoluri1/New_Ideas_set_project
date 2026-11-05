# AUTO-DOCUMENTATION: logical comments: examples/10-mcp/medium.py
# Purpose: MCP protocol with a governed tool registry: schema validation,
#          rate limiting, and a durable audit log over JSON-RPC-ish messages.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


# Purpose: Define the class `RegisteredTool` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RegisteredTool:
    """Metadata + handler for one tool with a declared JSON-ish schema."""

    def __init__(self, name: str, description: str, handler: Callable,
                 input_schema: Dict[str, Any], rate_limit_per_minute: int = 60):
        self.name = name
        self.description = description
        self.handler = handler
        self.input_schema = input_schema          # {"properties": {name: type}, "required": [...]}
        self.rate_limit_per_minute = rate_limit_per_minute

    def to_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "description": self.description,
                "inputSchema": self.input_schema}


# Purpose: Define the class `GovernedRegistry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GovernedRegistry:
    """Tool registry that validates args, rate-limits, and logs every call."""

    def __init__(self, audit_path: str = "mcp_audit.jsonl"):
        self.audit_path = Path(audit_path)
        self._tools: Dict[str, RegisteredTool] = {}
        self._rate_buckets: Dict[str, List[float]] = {}

    def register(self, tool: RegisteredTool) -> None:
        self._tools[tool.name] = tool

    def list(self) -> List[Dict[str, Any]]:
        return [t.to_dict() for t in self._tools.values()]

    def call(self, name: str, arguments: Dict[str, Any], user_ref: str = "anonymous") -> Dict[str, Any]:
        tool = self._tools.get(name)
        if tool is None:
            return {"ok": False, "error": f"tool '{name}' is not registered"}
        valid, err = self._validate(tool, arguments)
        if not valid:
            self._log(name, user_ref, False, err)
            return {"ok": False, "error": err}
        if not self._rate_allow(name, user_ref, tool.rate_limit_per_minute):
            self._log(name, user_ref, False, "rate limit exceeded")
            return {"ok": False, "error": "rate limit exceeded", "retryable": True}
        try:
            result = tool.handler(**arguments)
        except Exception as exc:
            self._log(name, user_ref, False, str(exc))
            return {"ok": False, "error": str(exc)}
        self._log(name, user_ref, True, "")
        return {"ok": True, "data": result}

    def _validate(self, tool: RegisteredTool, arguments: Dict[str, Any]) -> tuple:
        properties = tool.input_schema.get("properties", {})
        required = tool.input_schema.get("required", [])
        for key in arguments:
            if key not in properties:
                return False, f"unknown argument '{key}' for tool '{tool.name}'"
        for key in required:
            if key not in arguments or arguments[key] is None:
                return False, f"missing required argument '{key}'"
        return True, ""

    def _rate_allow(self, name: str, user_ref: str, limit: int) -> bool:
        now = time.monotonic()
        key = f"{user_ref}:{name}"
        bucket = self._rate_buckets.setdefault(key, [])
        bucket[:] = [t for t in bucket if now - t < 60.0]
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True

    def _log(self, name: str, user_ref: str, ok: bool, error: str) -> None:
        record = {"tool": name, "user_ref": user_ref, "ok": ok, "error": error,
                  "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        with open(self.audit_path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")

    def stats(self) -> Dict[str, Any]:
        return {"tools_registered": len(self._tools),
                "rate_limited_calls": sum(1 for _ in self._rate_buckets)}


# Purpose: Define the class `MCPMessageServer` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MCPMessageServer:
    """JSON-RPC-ish message handler built on top of the governed registry."""

    def __init__(self, registry: GovernedRegistry):
        self.registry = registry

    def handle(self, message: Dict[str, Any]) -> Dict[str, Any]:
        method = message.get("method")
        request_id = message.get("id")
        params = message.get("params", {})
        if method == "initialize":
            return {"jsonrpc": "2.0", "id": request_id, "result": {
                "protocolVersion": "1.0",
                "capabilities": {"tools": {}, "resources": {}},
                "serverInfo": {"name": "governed-mcp", "version": "1.0.0"}}}
        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": request_id,
                    "result": {"tools": self.registry.list()}}
        if method == "tools/call":
            result = self.registry.call(params.get("name", ""),
                                        params.get("arguments", {}),
                                        params.get("user_ref", "anonymous"))
            return {"jsonrpc": "2.0", "id": request_id, "result": result}
        return {"jsonrpc": "2.0", "id": request_id,
                "error": {"code": -32601, "message": f"method {method} not found"}}


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    audit_path = "mcp_audit_demo.jsonl"
    registry = GovernedRegistry(audit_path)

    def market_quote(symbol: str = "AAPL") -> Dict[str, Any]:
        return {"symbol": symbol, "price": 212.4}

    registry.register(RegisteredTool(
        name="market_quote", description="Get the latest market snapshot",
        handler=market_quote,
        input_schema={"properties": {"symbol": "str"}, "required": ["symbol"]},
    ))

    server = MCPMessageServer(registry)
    for message in [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "market_quote", "arguments": {"symbol": "TSLA"},
                    "user_ref": "alice"}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "market_quote", "arguments": {"symbol": "TSLA", "extra": 1},
                    "user_ref": "alice"}},
    ]:
        print(json.dumps(server.handle(message)))

    print("audit lines:", len(Path(audit_path).read_text(encoding="utf-8").splitlines()))
    Path(audit_path).unlink(missing_ok=True)


if __name__ == "__main__":
    main()
