# AUTO-DOCUMENTATION: logical comments: examples/10-mcp/advanced.py
# Purpose: Bank-grade MCP server: capability advertisement, governed tool
#          registry (allowlist, schema, rate limit, idempotency), hash-chained
#          audit, HITL approval for high-risk tools, retry + circuit breaker.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


# ── Resilience primitives ─────────────────────────────────────────────────────
# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CircuitBreaker:
    """Trips after N consecutive failures; half-opens after cooldown."""

    def __init__(self, failure_threshold: int = 4, cooldown_seconds: float = 15.0):
        self.failure_threshold = failure_threshold
        self.cooldown = cooldown_seconds
        self._failures = 0
        self._opened_at: Optional[float] = None

    def allow(self) -> bool:
        if self._opened_at is None:
            return True
        if time.monotonic() - self._opened_at >= self.cooldown:
            self._failures = 0
            self._opened_at = None
            return True
        return False

    def record_success(self) -> None:
        self._failures = 0
        self._opened_at = None

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self.failure_threshold:
            self._opened_at = self._opened_at or time.monotonic()


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RetryPolicy:
    def __init__(self, max_attempts: int = 3, base_delay: float = 0.05):
        self.max_attempts = max_attempts
        self.base_delay = base_delay

    def run(self, fn: Callable, *args, **kwargs):
        attempt = 0
        while True:
            try:
                return fn(*args, **kwargs)
            except Exception:
                attempt += 1
                if attempt >= self.max_attempts:
                    raise
                time.sleep(self.base_delay * attempt)


# Purpose: Define the class `HashChainedAudit` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class HashChainedAudit:
    """Append-only, tamper-evident call log (IM8 audit requirement)."""

    def __init__(self, path: str):
        self.path = Path(path)
        self._chain = self._load_tail()

    def _load_tail(self) -> str:
        """Resume the chain from the last record so appends stay linked."""
        if not self.path.exists():
            return "GENESIS"
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return json.loads(lines[-1]).get("_hash", "GENESIS") if lines else "GENESIS"

    def write(self, record: Dict[str, Any]) -> str:
        record["_prev_hash"] = self._chain
        payload = json.dumps(record, default=str, sort_keys=True)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        record["_hash"] = digest
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, default=str) + "\n")
        self._chain = digest
        return digest

    def verify(self) -> bool:
        prev = "GENESIS"
        if not self.path.exists():
            return True
        for line in self.path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            stored = record.pop("_hash")
            payload = json.dumps(record, default=str, sort_keys=True)
            if record.pop("_prev_hash") != prev:
                return False
            if hashlib.sha256(payload.encode("utf-8")).hexdigest() != stored:
                return False
            prev = stored
        return True


# Purpose: Define the class `GovernedTool` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GovernedTool:
    """A tool with full governance metadata: schema, risk tier, approval, idempotency."""

    def __init__(self, name: str, description: str, handler: Callable,
                 input_schema: Dict[str, Any], risk_tier: str = "low",
                 requires_approval: bool = False, idempotent: bool = True,
                 rate_limit_per_minute: int = 60):
        self.name = name
        self.description = description
        self.handler = handler
        self.input_schema = input_schema
        self.risk_tier = risk_tier
        self.requires_approval = requires_approval
        self.idempotent = idempotent
        self.rate_limit_per_minute = rate_limit_per_minute

    def to_dict(self) -> Dict[str, Any]:
        return {"name": self.name, "description": self.description,
                "inputSchema": self.input_schema, "risk_tier": self.risk_tier,
                "requiresApproval": self.requires_approval}


# Purpose: Define the class `GovernedMCPServer` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GovernedMCPServer:
    """Production MCP host: every tool call is validated, gated, audited, and resilient."""

    def __init__(self, name: str = "governed-mcp", version: str = "1.0.0",
                 audit_path: str = "mcp_advanced_audit.jsonl"):
        self.name = name
        self.version = version
        self.audit = HashChainedAudit(audit_path)
        self.breaker = CircuitBreaker()
        self.retry = RetryPolicy()
        self._tools: Dict[str, GovernedTool] = {}
        self._resources: Dict[str, Dict[str, str]] = {}
        self._rate_buckets: Dict[str, List[float]] = {}
        self._idempotency: Dict[str, Any] = {}
        self._approvals: Dict[str, bool] = {}

    def register_tool(self, tool: GovernedTool) -> None:
        self._tools[tool.name] = tool

    def register_resource(self, uri: str, name: str, description: str = "") -> None:
        self._resources[uri] = {"name": name, "description": description}

    def handle(self, message: Dict[str, Any]) -> Dict[str, Any]:
        """JSON-RPC-ish dispatch with per-method governance."""
        method = message.get("method")
        request_id = message.get("id")
        params = message.get("params", {})

        if method == "initialize":
            return {"jsonrpc": "2.0", "id": request_id, "result": {
                "protocolVersion": "1.0",
                "capabilities": {"tools": {"listChanged": False},
                                 "resources": {"subscribe": False}},
                "serverInfo": {"name": self.name, "version": self.version}}}

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": request_id,
                    "result": {"tools": [t.to_dict() for t in self._tools.values()]}}

        if method == "resources/read":
            uri = params.get("uri")
            if uri not in self._resources:
                return {"jsonrpc": "2.0", "id": request_id,
                        "error": {"code": -32002, "message": f"resource {uri} not found"}}
            return {"jsonrpc": "2.0", "id": request_id, "result": {"contents": [
                {"uri": uri, "mimeType": "text/plain", "text": json.dumps(self._resources[uri])}]}}

        if method == "tools/call":
            return self._call_tool(request_id, params.get("name", ""),
                                   params.get("arguments", {}),
                                   params.get("user_ref", "anonymous"),
                                   params.get("idempotency_key", ""))

        return {"jsonrpc": "2.0", "id": request_id,
                "error": {"code": -32601, "message": f"method {method} not found"}}

    def _call_tool(self, request_id: Any, name: str, arguments: Dict[str, Any],
                   user_ref: str, idempotency_key: str) -> Dict[str, Any]:
        tool = self._tools.get(name)
        if tool is None:
            return {"jsonrpc": "2.0", "id": request_id,
                    "error": {"code": -32602, "message": f"tool '{name}' not registered"}}

        if idempotency_key in self._idempotency:
            return {"jsonrpc": "2.0", "id": request_id,
                    "result": {"replayed": True, "data": self._idempotency[idempotency_key]}}

        valid, err = self._validate(tool, arguments)
        if not valid:
            return self._error(request_id, -32602, err)

        if tool.requires_approval and not self._approvals.get(user_ref):
            self.audit.write({"user_ref": user_ref, "tool": name, "event": "awaiting_approval"})
            return self._error(request_id, -32001,
                               f"tool '{name}' requires human approval for {user_ref}")

        if not self._rate_allow(name, user_ref, tool.rate_limit_per_minute):
            return self._error(request_id, -32029, "rate limit exceeded")

        if not self.breaker.allow():
            return self._error(request_id, -32050, "circuit breaker open")

        try:
            result = self.retry.run(tool.handler, **arguments)
            self.breaker.record_success()
        except Exception as exc:
            self.breaker.record_failure()
            return self._error(request_id, -32603, str(exc))

        if idempotency_key:
            self._idempotency[idempotency_key] = result
        digest = self.audit.write({"user_ref": user_ref, "tool": name, "ok": True,
                                   "args_preview": str(arguments)[:120]})
        return {"jsonrpc": "2.0", "id": request_id,
                "result": {"content": [{"type": "text", "text": json.dumps(result)}],
                           "audit_hash": digest}}

    def approve(self, user_ref: str, tool_name: str) -> Dict[str, Any]:
        """HITL gate: an authorized approver unlocks a high-risk tool for a user."""
        self._approvals[user_ref] = True
        self.audit.write({"event": "approved", "user_ref": user_ref, "tool": tool_name,
                          "approver": "compliance-officer"})
        return {"approved": True, "user_ref": user_ref, "tool": tool_name}

    def _validate(self, tool: GovernedTool, arguments: Dict[str, Any]) -> tuple:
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

    def _error(self, request_id: Any, code: int, message: str) -> Dict[str, Any]:
        return {"jsonrpc": "2.0", "id": request_id,
                "error": {"code": code, "message": message}}


# Purpose: Define the function `_remove` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _remove(path: str) -> None:
    """Best-effort delete with retries (Windows AV may briefly lock files)."""
    for _ in range(5):
        try:
            Path(path).unlink(missing_ok=True)
            return
        except PermissionError:
            time.sleep(0.1)


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    path = "mcp_advanced_audit.jsonl"
    server = GovernedMCPServer(audit_path=path)

    def market_quote(symbol: str = "AAPL") -> Dict[str, Any]:
        return {"symbol": symbol, "price": 212.4}

    def execute_trade(symbol: str = "", quantity: float = 0.0) -> Dict[str, Any]:
        return {"status": "queued", "symbol": symbol, "quantity": quantity}

    server.register_tool(GovernedTool("market_quote", "Get a market snapshot", market_quote,
                                      {"properties": {"symbol": "str"}, "required": ["symbol"]},
                                      risk_tier="low"))
    server.register_tool(GovernedTool("execute_trade", "Place a trade", execute_trade,
                                      {"properties": {"symbol": "str", "quantity": "float"},
                                       "required": ["symbol", "quantity"]},
                                      risk_tier="high", requires_approval=True, idempotent=True,
                                      rate_limit_per_minute=5))

    calls = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
         "params": {"name": "market_quote", "arguments": {"symbol": "TSLA"},
                    "user_ref": "alice"}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call",
         "params": {"name": "execute_trade", "arguments": {"symbol": "TSLA", "quantity": 100},
                    "user_ref": "trader-7"}},
    ]
    for message in calls:
        print(json.dumps(server.handle(message)))

    print(json.dumps(server.approve("trader-7", "execute_trade")))
    print(json.dumps(server.handle({
        "jsonrpc": "2.0", "id": 5, "method": "tools/call",
        "params": {"name": "execute_trade", "arguments": {"symbol": "TSLA", "quantity": 100},
                   "user_ref": "trader-7", "idempotency_key": "trade-001"}})))
    print(json.dumps(server.handle({
        "jsonrpc": "2.0", "id": 6, "method": "tools/call",
        "params": {"name": "execute_trade", "arguments": {"symbol": "TSLA", "quantity": 100},
                   "user_ref": "trader-7", "idempotency_key": "trade-001"}})))

    print("audit chain valid:", server.audit.verify())
    _remove(path)


if __name__ == "__main__":
    main()
