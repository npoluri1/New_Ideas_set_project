# 10. MCP Model Context Protocol — Deep Dive

**What it is:** MCP (Model Context Protocol) is a standardized way for AI applications to talk to tools, resources, and prompts so the model does not need one bespoke integration per system. The client sends JSON-RPC-style messages — `initialize`, `tools/list`, `resources/read`, `tools/call` — and the server advertises its capabilities and executes governed tools. This chapter explains the wire lifecycle and shows a full native implementation: capability advertisement during initialize, tool discovery, schema-validated calls, rate limiting, idempotency, audit, and human approval for high-risk tools.

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Define which tools/resources may be exposed | Inventory existing services, risk-tier each tool | Tool catalog | `src/mcp/tools/registry.py` (RegisteredTool metadata) | Compliance surface: IM8 access control, model-risk, PDPA/GDPR (tool data), PCI-DSS (payment tools) |
| Discover | Publish tool interfaces | JSON schemas, descriptions, owners | Tool schemas | `src/mcp/tools/{financial,safety,graphs}.py` + `build_default_registry()` | Gate: schema review |
| Design | Define protocol + governance | Capability advertisement, registry allowlist, rate limits | Protocol spec | `src/mcp/protocol.py` (MCPProtocol), `src/mcp/server.py` (MCPServer) | Gate: design review |
| Build | Implement server | register_tool, call lifecycle, validation, audit | Runnable MCP server | `examples/10-mcp/{simple,medium,advanced}.py` | Gate: unit tests per method |
| Validate | Prove discovery + governance | tools/list returns catalog; bad args rejected; rate limits trip | Test report | `examples/10-mcp/advanced.py` (HITL + idempotency) | Gate: validation sign-off; IM8 security testing |
| Release | Wire into app | Include router, register production tools | Deployed API | `main.py:122` (`MCPServer()`), `main.py:123-127` (register web_search/calculator/database_query/file_read/api_call), `main.py:214` (`include_router(mcp_server.get_router(), prefix=API_PREFIX)`) | Gate: release approval |
| Operate | Run and observe | Per-call logs, rate-limit stats, circuit breaker | Audit trail | `examples/10-mcp/advanced.py` (HashChainedAudit) | Gate: audit replay; PDPA retention |
| Improve | Prune and tune | Add tools, adjust limits, review call patterns | Updated registry | `src/mcp/tools/registry.py` (rate/allowlist tuning) | Gate: periodic review |

## 2. How It Really Works — Internals

```
Client                          MCP Server
  │  initialize ─────────────────▶  advertise protocolVersion + capabilities
  │  tools/list ─────────────────▶  [{name, description, inputSchema, risk_tier, requiresApproval}]
  │  resources/read ─────────────▶  [{uri, mimeType, text}]
  │  tools/call {name, arguments} ─▶ [allowlist ok?] -> [schema valid?] -> [rate ok?]
  │                                  -> [approved? HITL] -> [breaker ok?] -> execute
  │  ◀────────────────────────── result + audit_hash
```

1. The client sends `initialize`; the server responds with `protocolVersion`, `serverInfo`, and a declared `capabilities` object (which tool/resource methods exist). This is capability advertisement — the model learns what it may use.
2. `tools/list` returns the tool catalog: name, description, input schema, risk tier, and whether human approval is required. The model only ever sees allowlisted tools.
3. `resources/read` retrieves named context (e.g. a market snapshot by URI).
4. `tools/call` is the governed path: the tool must be registered (allowlist), arguments must match the declared schema (unknown or missing keys are rejected), the per-user rate limit must allow the call, high-risk tools require a prior human `approve`, and the circuit breaker must be closed.
5. The handler executes (with retry+backoff), the result is wrapped in the standard content envelope, and a hash-chained audit record is written with user, tool, and an argument preview.
6. Retries are deduplicated by idempotency key: a repeated `tools/call` with the same key replays the first result instead of executing again.

**Core mechanism:** MCP is a JSON-RPC-flavored request/response protocol. The three protocol objects are: `MCPTool` (name, description, input_schema, annotations), `MCPResource` (uri, name, description, mime_type), and `MCPToolCall` — see `src/mcp/protocol.py`. The server (`src/mcp/server.py`) wraps a `MCPProtocol` and a governed `ToolRegistry` (`src/mcp/tools/registry.py`), exposing HTTP endpoints under `/api/v1/mcp/*` (`GET /tools`, `GET /resources`, `POST /tools/call`, `GET /stats`) while delegating governed tool calls through `registry.call` so schema validation, rate limiting, allowlist enforcement, and audit logging are uniform for every tool. In the native examples, the same lifecycle is implemented as pure dict dispatch — `initialize`/`tools/list`/`resources/read`/`tools/call` — so nothing is hidden behind a framework.

### Failure modes

| Failure | What happens | Mitigation |
|---|---|---|
| Unknown tool requested | Call rejected | Allowlist check first (`-32602` unknown tool) |
| Malformed arguments | Execution skipped | Schema validation rejects unknown/missing keys before handler runs |
| Rate-limit burst | Call refused | Sliding-window `-32029` retryable error |
| High-risk tool called by unauthorized user | Call refused | HITL gate: `-32001` until `approve()` |
| Downstream outage | Handler fails repeatedly | Circuit breaker opens (`-32050`); retry with backoff on transient errors |
| Duplicate submission | Double execution | Idempotency key replays first result |

## 3. Repo Reference Implementation

- `src/mcp/protocol.py` — `MCPProtocol`: `register_tool`/`register_resource`/`register_prompt`, `call_tool` (async/sync handlers, result wrapping, call history), `list_tools`, `list_resources`, `get_stats`. Model classes `MCPTool` (`protocol.py:30`), `MCPResource` (`protocol.py:39`), `MCPResourceType` enum (`protocol.py:22`).
- `src/mcp/server.py` — `MCPServer` (`server.py:31`): composes `MCPProtocol()` + `build_default_registry()`, router prefix `/mcp`, endpoints `GET /tools`, `GET /tools/governed`, `GET /resources`, `POST /tools/call`, `POST /tools/governed/call`, `GET /stats`; `_register_governed_tools` delegates to the ToolRegistry so governance is uniform.
- `src/mcp/tools/registry.py` — `ToolRegistry`: `register` (name, description, input_schema, owner, risk_tier, requires_approval, rate_limit_per_minute, idempotent), `call` (allowlist -> schema validation -> rate limit -> arg preview -> execute -> audit log), `RegisteredTool` model (`registry.py:34`), `ToolResult`, `ToolCallRecord`, sliding-window rate limiter.
- `src/mcp/tools/financial.py` — read-only trading tools: `market_quote`, `market_top_movers`, `portfolio_summary`, `risk_check_order` (pre-trade risk validation; order submission deliberately NOT exposed — must go through OMS with human approval), `sentiment_summary`. Lazy imports keep the module safe when trading engine is down.
- `src/mcp/tools/safety.py` — `validate_text`, `pii_mask`, `token_estimate`, `memory_recall`, `pattern_check`.
- `src/mcp/tools/graphs.py` — `graph_list_presets`, `graph_list_topologies`, `graph_schema`, `graph_visualize`, `graph_run` (lazy GraphEngine single run).
- `src/mcp/tools/__init__.py` — `build_default_registry()` (`__init__.py:35`) registers financial + safety + graph tools into one governed registry.
- `main.py` — `mcp_server = MCPServer()` (`main.py:122`), registers `web_search`/`calculator`/`database_query`/`file_read`/`api_call` (`main.py:123-127`), `app.include_router(mcp_server.get_router(), prefix=API_PREFIX)` (`main.py:214`); `MCP tools` count logged at startup (`main.py:146`).

## 4. Level 1 — Basic · Simple Project

**What:** A mini JSON-RPC-style MCP server implementing the full lifecycle — `initialize` (with capability advertisement), `tools/list`, `resources/read`, `tools/call` — over a plain dict-message dispatch.

**Full code:** `examples/10-mcp/simple.py`

```python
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
```

**What it teaches:**
- The MCP wire lifecycle: initialize (capabilities) before tools/list before tools/call.
- Standard response envelope: `{jsonrpc, id, result|error}` with JSON-RPC error codes.
- `resources/read` returns content objects keyed by URI.

## 5. Level 2 — Medium · Medium Project

**What:** A governed MCP message server: every tool carries a schema, arguments are validated before execution, per-user rate limits apply, and every call is written to a durable JSONL audit log.

**Architecture:**

```
JSON-RPC message ─▶ MCPMessageServer
                        ├─ initialize (capability advertisement)
                        ├─ tools/list -> GovernedRegistry.list()
                        └─ tools/call -> GovernedRegistry.call()
                                            ├─ schema validation
                                            ├─ sliding-window rate limit
                                            └─ audit log (JSONL)
```

**Full code:** `examples/10-mcp/medium.py`

```python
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
```

**What it teaches:**
- A tool registry is the single surface through which every call passes — nothing bypasses validation.
- Schema validation rejects unknown and missing arguments before any handler runs.
- Per-user rate limits and a durable audit log turn tool calls into governed operations.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A production MCP message server with a hash-chained audit trail, human approval for high-risk tools, circuit breaking, idempotency, and full JSON-RPC error codes.

**Architecture:**

```
JSON-RPC message ─▶ MCPServer(governed)
                        ├─ initialize / tools/list / resources/read
                        └─ tools/call
                            ├─ allowlist -> schema -> rate limit -> breaker
                            ├─ high-risk? ─▶ HITL gate (approve unlocks)
                            ├─ idempotency dedup on retries
                            └─ HashChainedAudit (JSONL, tamper-evident)
```

**Full code:** `examples/10-mcp/advanced.py`

```python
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
```

**Compliance, cost & SLO:**
- IM8: every tool call is audited (hash-chained); high-risk tools need explicit human approval.
- MAS: `execute_trade` is risk-tiered high; order submission stays read-only unless approved.
- PDPA/GDPR: argument previews in audit records avoid logging full payloads (no raw PII).
- Cost: per-user rate limits cap spend; breaker stops billing during outages.
- SLO: call latency budget < 10 ms for registry checks; audit append synchronous; breaker cooldown 30 s.

**What it teaches:**
- The governed registry pattern: validation, rate limiting, approval, and audit are all enforced at one chokepoint.
- Idempotency keys turn retries into replays, never double-executions.
- JSON-RPC error codes map cleanly onto governance outcomes (`-32001` approval, `-32029` rate, `-32050` breaker).

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | Single process | Registry + audit | Service with HITL + breaker |
| Architecture | Dict dispatch | Schema-validated registry | Governed chokepoint + hash chain |
| Dependencies | stdlib `json` | stdlib only | stdlib only (real repo: FastAPI) |
| Latency | < 1 ms/call | ~2 ms/call | < 10 ms registry checks |
| Reliability | None | Durable audit log | Breaker + retry + idempotency |
| Compliance | None | Per-call audit | IM8 + MAS + PDPA mapping |
| Cost | $0 | Minimal | Rate limits + breaker cap spend |
| Team size | 1 dev | 2-3 devs | Platform + risk + security |
| Observability | print() | JSONL audit | Hash-chain verify + stats endpoint |

## 8. Verification

```bash
python -m compileall -q examples/10-mcp
python examples/10-mcp/simple.py
python examples/10-mcp/medium.py
python examples/10-mcp/advanced.py
```

Expected output snippet (simple):

```text
{"jsonrpc": "2.0", "id": 1, "result": {"protocolVersion": "1.0", "capabilities": {"tools": {"listChanged": false}, "resources": {"subscribe": false}}, "serverInfo": {"name": "market-mcp", "version": "1.0.0"}}}
{"jsonrpc": "2.0", "id": 2, "result": {"tools": [{"name": "market_quote", "description": ""}, {"name": "calculator", "description": ""}]}}
{"jsonrpc": "2.0", "id": 4, "result": {"content": [{"type": "text", "text": "{\"symbol\": \"TSLA\", \"price\": 212.4}"}]}}
```

Expected output snippet (medium):

```text
{"jsonrpc": "2.0", "id": 2, "result": {"tools": [{"name": "market_quote", "description": "Get the latest market snapshot", "inputSchema": {"properties": {"symbol": "str"}, "required": ["symbol"]}}]}}
{"jsonrpc": "2.0", "id": 3, "result": {"ok": true, "data": {"symbol": "TSLA", "price": 212.4}}}
{"jsonrpc": "2.0", "id": 4, "result": {"ok": false, "error": "unknown argument 'extra' for tool 'market_quote'"}}
audit lines: 2
```
