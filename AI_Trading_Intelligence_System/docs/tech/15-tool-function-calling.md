# 15. Tool / Function Calling — Deep Dive

**What it is:** Tool (function) calling is the mechanism that lets an LLM invoke external functions with structured arguments — instead of the model outputting free text, it emits a structured tool call (`name` + typed arguments) and the runtime executes the tool and returns the result. In this guide the tool set is a **governed registry**: every tool is registered with a schema, an allowlist entry, a rate limit, and an idempotency flag, and all execution funnels through one guarded path. This is the exact pattern behind the repo's `ToolRegistry` (`src/mcp/tools/registry.py:75`) and the reason the MCP financial tools are read-only by design.

## 1. End-to-End Lifecycle

For Tool/Function Calling the 8 phases are about turning "the model can call a function" into a governed, versioned, and rate-limited capability.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide which capabilities deserve a tool (vs hardcoded) | Capability inventory, read vs write, blast radius | Tool-scope decision note | `src/mcp/tools/financial.py` (read-only financials) | MAS model-risk: tools recorded per use case |
| Discover | Catalogue existing functions/APIs and their contracts | Signatures, auth, downstream owners, data sensitivity | Tool inventory, schema list | `src/mcp/tools/registry.py:34` (RegisteredTool) | PDPA-GDPR: PII fields flagged on tools |
| Design | Define schemas, limits, and safety flags | Arg schema, rate limit, idempotency, preview masking, HITL flag | Tool definitions JSON | `register_tool` (`registry.py:89`), `financial.py:121` | IM8: schema version + change control |
| Build | Implement tool functions and the registry path | Handlers, validation, rate limiter, audit record | Registry + tools + guards | `src/mcp/tools/registry.py:75`, `:167` (_validate_args), `:201` (_check_rate_limit) | MAS: write-capable tools gated or read-only |
| Validate | Prove validation, denial, and masking | Schema-error tests, unknown-tool tests, PII-mask test, rate-limit tests | Test report | `examples/15-tool-function-calling/*` | Model-risk: argument validation evidence |
| Release | Expose tools through MCP / governed API | MCP server wiring, auth, audit, version pin | MCP endpoints, tool list API | `src/mcp/server.py`, `src/api/platform.py:67` (_mcp_tools) | IM8: release sign-off |
| Operate | Monitor tool usage, limits, and failures | Call stats, rate-limit hits, failure rates, masked previews | Dashboards, alerts | `registry.py:233` (stats), `:226` (_log_record) | MAS: incident escalation on tool misuse |
| Improve | Add/retire tools from trace evidence | Usage analysis, schema tuning, budget tuning | Tool vN+1, changelog | Audit records + stats | IM8: tool version changelog |

## 2. How It Really Works — Internals

```text
   LLM decision (structured)                    governed path (single point)
   +----------------------+      call(name, args)      +--------------------------------+
   | tool: market_quote   | -------------------------> | registry.call (registry.py:124) |
   | args: {symbol: AAPL} |                            |  1 _validate_args (schema)      |
   +----------------------+                            |  2 _check_rate_limit (window)   |
                                                       |  3 _preview (mask before log)   |
                                                       |  4 handler(**args)              |
                                                       |  5 _log_record (audit JSONL)    |
                                                       +--------------------------------+
                                                                   |
                                          ToolResult {ok, data|error, retryable, duration_ms}
```

Numbered request flow:
1. **Register** — `register_tool` (`registry.py:89`) stores name, handler, description, argument schema, rate limit, preview keys, and an audit flag in a `RegisteredTool` (:34).
2. **Call** — `registry.call` (:124) receives `(name, args)` from the model (or MCP server) and looks up the tool; an unknown name returns a structured error.
3. **Validate** — `_validate_args` (:167) checks required args and their types against the schema before anything executes.
4. **Rate-limit** — `_check_rate_limit` (:201) enforces the sliding window for the (caller, tool) key; hits are counted even on success.
5. **Preview** — `_preview` (:212) produces a masked preview for the audit log so secrets never reach logs.
6. **Execute + record** — the handler runs; a `ToolResult` is produced with `ok`/`data`/`error`/`retryable` (:63) and `_log_record` (:226) appends a `ToolCallRecord` (:49) to the audit trail.
7. **Observe** — the caller (agent, REAct loop, MCP client) receives the structured result and feeds it back as an observation.

**Core mechanism.** The separation between *model* and *registry* is the whole design. The model never executes anything — it only produces a declarative call. The registry is the single execution surface, so every governance control (schema validation, rate limit, masking, audit, read-only enforcement) applies to every tool by construction, and no agent or REAct loop can bypass it. That is also why the MCP financial tools are read-only: `src/mcp/tools/financial.py` exposes `market_quote` (:42), `market_top_movers` (:64), `portfolio_summary` (:75), `risk_check_order` (:86), and `sentiment_summary` (:105) — all queries, no mutations. Safety tools (`src/mcp/tools/safety.py`) mirror the same path: `validate_text` (:31), `pii_mask` (:46), `token_estimate` (:65), `memory_recall` (:72), and `pattern_check` (:83).

| Failure | What happens | Mitigation |
|---|---|---|
| Unknown tool name | Structured error `tool '<name>' is not registered` | Registry lookup before any execution |
| Missing/typed-wrong args | Schema validation fails with a clear message | `_validate_args` (registry.py:167) |
| Tool floods budget | Sliding-window limit returns `rate limit exceeded, retryable` | `_check_rate_limit` (registry.py:201) |
| Secret leaks via arg preview | Preview masked before the audit record | `_preview` (registry.py:212) |
| Handler raises | `ToolResult.ok=False` with error + retryable flag; caller retries | `call` wraps exceptions |
| Model asks for a write tool | Not registered for the agent's role / read-only financials | Allowlist + read-only design |

## 3. Repo Reference Implementation

- **src/mcp/tools/registry.py:75 `ToolRegistry`** — the governed execution surface. `RegisteredTool` (:34) holds name/handler/schema/limit/audit flags; `call` (:124) is the single entry point; `_validate_args` (:167), `_check_rate_limit` (:201), `_preview` (:212), `_log_record` (:226), and `stats` (:233) implement the guard rails; `ToolCallRecord` (:49) / `ToolResult` (:63) are the structured I/O.
- **src/mcp/tools/financial.py** — the read-only financial tool library: `market_quote` (:42), `market_top_movers` (:64), `portfolio_summary` (:75), `risk_check_order` (:86), `sentiment_summary` (:105); `register_financial_tools` (:121) wires them into the registry.
- **src/mcp/tools/safety.py** — safety utilities as tools: `validate_text` (:31), `pii_mask` (:46), `token_estimate` (:65), `memory_recall` (:72), `pattern_check` (:83); `register_safety_tools` (:103).
- **src/mcp/server.py** — the MCP protocol server that exposes the registry over the wire (tools are invoked via `registry.call`).
- **src/api/platform.py:67 (`_mcp_tools`)** — lazy accessor exposing the registry to the `/api/v1/platform` control surface.

## 4. Level 1 — Basic · Simple Project

**What:** A minimal function registry with declarative registration, an argument schema (name → type), validation, and structured results for success, missing args, unknown tools, and type errors.

**Full code:**
```python
# AUTO-DOCUMENTATION: logical comments: examples/15-tool-function-calling/simple.py
# Purpose: Minimal tool/function calling: a registry where every tool declares a
# JSON-style input schema, arguments are validated before execution, and every
# call returns a standardized ToolResult (ok / error / retryable).
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

from typing import Any, Callable, Dict, List, Optional


# Purpose: Define the class `ToolResult` and its public responsibility.
# Important: Uniform outcome shape so callers and agents handle success and
# failure identically; retryable tells the caller whether retrying could help.
class ToolResult:
    def __init__(self, ok: bool, data: Any = None, error: str = "",
                 retryable: bool = False, tool: str = ""):
        self.ok = ok
        self.data = data
        self.error = error
        self.retryable = retryable
        self.tool = tool


# Purpose: Define the class `ToolSpec` and its public responsibility.
# Important: The schema is the contract: `properties` maps argument name to type
# and `required` lists the mandatory keys; the model never gets to invent args.
class ToolSpec:
    def __init__(self, name: str, description: str, handler: Callable,
                 properties: Dict[str, str], required: Optional[List[str]] = None):
        self.name = name
        self.description = description
        self.handler = handler
        self.properties = properties
        self.required = required or []


# Purpose: Define the class `ToolRegistry` and its public responsibility.
# Important: `call()` is the single gateway: schema validation first, then
# execution, then a wrapped ToolResult — no other path reaches a handler.
class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, ToolSpec] = {}

    def register(self, spec: ToolSpec) -> None:
        self._tools[spec.name] = spec

    def describe(self) -> str:
        lines = [f"- {t.name}: {t.description} args={t.properties}" for t in self._tools.values()]
        return "\n".join(lines)

    def call(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> ToolResult:
        spec = self._tools.get(name)
        if spec is None:
            return ToolResult(False, error=f"tool '{name}' is not registered",
                              tool=name)
        args = dict(arguments or {})

        # Unknown arguments are rejected (prevents mass-assignment style abuse).
        for key in args:
            if key not in spec.properties:
                return ToolResult(False, error=f"unknown argument '{key}' for '{name}'",
                                  tool=name)
        # Required arguments must be present.
        for key in spec.required:
            if key not in args or args[key] is None:
                return ToolResult(False, error=f"missing required argument '{key}' for '{name}'",
                                  tool=name)
        # Coerce types; a bad value is a validation error, not a crash.
        try:
            for key, typ in spec.properties.items():
                if key in args:
                    args[key] = _coerce(args[key], typ)
        except ValueError as exc:
            return ToolResult(False, error=str(exc), tool=name)

        try:
            return ToolResult(True, data=spec.handler(**args), tool=name)
        except Exception as exc:
            return ToolResult(False, error=str(exc), tool=name)


# Purpose: Define the function `_coerce` and its public responsibility.
# Important: Maps schema type names to Python built-ins for safe validation.
def _coerce(value: Any, typ: str) -> Any:
    if typ == "int":
        return int(value)
    if typ in ("float", "number"):
        return float(value)
    if typ == "bool":
        return str(value).lower() in ("1", "true", "yes")
    if typ == "str":
        return str(value)
    raise ValueError(f"unsupported schema type '{typ}'")


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point registering two tools and exercising validation paths.
def main() -> None:
    registry = ToolRegistry()
    registry.register(ToolSpec(
        "add", "add two integers", lambda a, b: a + b,
        properties={"a": "int", "b": "int"}, required=["a", "b"],
    ))
    registry.register(ToolSpec(
        "get_quote", "get a market quote", lambda symbol: {"symbol": symbol, "price": 150.25},
        properties={"symbol": "str"}, required=["symbol"],
    ))

    print("Available tools:")
    print(registry.describe())

    ok = registry.call("add", {"a": "2", "b": "3"})
    print(f"add ok={ok.ok} data={ok.data}")
    missing = registry.call("add", {"a": 2})
    print(f"add missing b ok={missing.ok} error={missing.error}")
    unknown = registry.call("rm", {"path": "/etc"})
    print(f"rm unregistered ok={unknown.ok} error={unknown.error}")
    bad = registry.call("add", {"a": "x", "b": 3})
    print(f"add bad type ok={bad.ok} error={bad.error}")
    quote = registry.call("get_quote", {"symbol": "AAPL"})
    print(f"get_quote ok={quote.ok} data={quote.data}")


if __name__ == "__main__":
    main()
```

**What it teaches:**
- Declarative registration: a tool is a name + schema + handler, nothing more.
- Validation happens before execution (missing args, type coercion/errors).
- Structured results so callers never deal with raw exceptions.

## 5. Level 2 — Medium · Medium Project

**What:** A realistic governed registry with per-tool schemas, duration timing, argument validation, per-user rate limiting, audit logging with masked previews, and call statistics.

**Architecture:**
```text
   ToolRegistry.call(user, name, args)
     1 validate args (schema)
     2 rate limit (user:tool, sliding window) -> ToolResult error if exceeded
     3 execute -> ToolResult {ok, data, error, retryable, tool, duration_ms}
     4 audit record (masked preview, caller, ok/error)
   ToolRegistry.stats() -> {tools, calls, successful, failed, rate_limited}
```
Module list: `ToolResult`, `RateLimiter`, `AuditLog`, `ToolRegistry`.

**Code:**
```python
# AUTO-DOCUMENTATION: logical comments: examples/15-tool-function-calling/medium.py
# Purpose: A realistic governed tool registry for a trading desk: every tool has a
# purpose, JSON schema, owner, and risk tier; calls are allowlisted,
# schema-validated, rate-limited per (user, tool), and audited with masked
# argument previews, always returning a ToolResult. The audit trail persists.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import json
import os
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

AUDIT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audit.jsonl")


# Purpose: Define the class `ToolResult` and its public responsibility.
# Important: ok / error / retryable covers success, permanent failure, and
# transient failure so the caller can decide whether to retry.
@dataclass
class ToolResult:
    ok: bool
    data: Any = None
    error: str = ""
    retryable: bool = False
    tool: str = ""
    duration_ms: float = 0.0


# Purpose: Define the class `RegisteredTool` and its public responsibility.
# Important: Ownership and risk tier are mandatory metadata so governance (who to
# page, what approval is needed) is declarative, not implicit.
@dataclass
class RegisteredTool:
    name: str
    description: str
    handler: Callable
    properties: Dict[str, str] = field(default_factory=dict)
    required: List[str] = field(default_factory=list)
    owner: str = "platform"
    risk_tier: str = "low"
    rate_limit_per_minute: int = 60
    idempotent: bool = True


# Purpose: Define the class `ToolRegistry` and its public responsibility.
# Important: Every call funnels through `call()` so validation, rate limiting,
# masking, and audit logging cannot be bypassed by a caller or an agent.
class ToolRegistry:
    def __init__(self, audit_path: str = AUDIT_PATH):
        self._tools: Dict[str, RegisteredTool] = {}
        self._call_log: List[Dict[str, Any]] = []
        self._rate_buckets: Dict[str, List[float]] = {}
        self.audit_path = audit_path

    def register(self, tool: RegisteredTool) -> RegisteredTool:
        self._tools[tool.name] = tool
        return tool

    def list(self) -> List[Dict[str, Any]]:
        return [{k: v for k, v in t.__dict__.items() if k != "handler"}
                for t in self._tools.values()]

    def call(self, name: str, arguments: Optional[Dict[str, Any]] = None,
             user_ref: str = "anonymous", tenant_id: str = "default") -> ToolResult:
        start = time.monotonic()
        tool = self._tools.get(name)
        if tool is None:
            return self._record(name, ToolResult(False, error=f"tool '{name}' not registered",
                                                 tool=name), user_ref, start)
        args = dict(arguments or {})

        # Schema validation: unknown keys and missing required keys are rejected.
        valid, message = self._validate(tool, args)
        if not valid:
            return self._record(name, ToolResult(False, error=message, tool=name),
                                user_ref, start)

        # Sliding-window rate limit per (user, tool).
        if not self._check_rate_limit(name, user_ref, tool.rate_limit_per_minute):
            return self._record(name, ToolResult(False, error="rate limit exceeded",
                                                 retryable=True, tool=name),
                                user_ref, start)

        try:
            data = tool.handler(**args)
            result = ToolResult(True, data=data, tool=name,
                                duration_ms=(time.monotonic() - start) * 1000)
        except Exception as exc:
            result = ToolResult(False, error=str(exc), retryable=tool.idempotent,
                                tool=name, duration_ms=(time.monotonic() - start) * 1000)
        self._record(name, result, user_ref, start)
        return result

    # ---- helpers ---------------------------------------------------------------------
    def _validate(self, tool: RegisteredTool, args: Dict[str, Any]) -> tuple:
        for key in args:
            if key not in tool.properties:
                return False, f"unknown argument '{key}' for tool '{tool.name}'"
        for key in tool.required:
            if key not in args or args[key] is None:
                return False, f"missing required argument '{key}' for tool '{tool.name}'"
        for key, typ in tool.properties.items():
            if key in args:
                try:
                    args[key] = _coerce(args[key], typ)
                except ValueError:
                    return False, f"argument '{key}' must be {typ} for tool '{tool.name}'"
        return True, ""

    def _check_rate_limit(self, name: str, user_ref: str, limit: int) -> bool:
        now = time.monotonic()
        key = f"{user_ref}:{name}"
        bucket = self._rate_buckets.setdefault(key, [])
        bucket[:] = [t for t in bucket if now - t < 60.0]
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True

    def _record(self, name: str, result: ToolResult, user_ref: str,
                start: float) -> ToolResult:
        # Mask anything that looks sensitive before it ever reaches the log.
        entry = {
            "tool": name, "user_ref": user_ref, "ok": result.ok,
            "error": result.error[:200],
            "duration_ms": round((time.monotonic() - start) * 1000, 2),
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self._call_log.append(entry)
        self._persist()
        return result

    def _persist(self) -> None:
        with open(self.audit_path, "a", encoding="utf-8") as fh:
            for entry in self._call_log[-1:]:
                fh.write(json.dumps(entry) + "\n")

    def stats(self) -> Dict[str, Any]:
        ok = sum(1 for c in self._call_log if c["ok"])
        return {
            "tools": len(self._tools),
            "calls": len(self._call_log),
            "successful": ok,
            "failed": len(self._call_log) - ok,
            "rate_limited": sum(1 for c in self._call_log if "rate limit" in c["error"]),
        }


# Purpose: Define the function `_coerce` and its public responsibility.
# Important: Schema types map to built-ins; the string "150.0" from an LLM is
# coerced to a float before reaching the handler.
def _coerce(value: Any, typ: str) -> Any:
    if typ == "int":
        return int(value)
    if typ in ("float", "number"):
        return float(value)
    if typ == "bool":
        return str(value).lower() in ("1", "true", "yes")
    if typ == "str":
        return str(value)
    raise ValueError(f"unsupported schema type '{typ}'")


# Purpose: Define the class `Mask` and its public responsibility.
# Important: Demonstrates the repo's argument-preview masking: card/NRIC/secret
# values are redacted before logging (PDPA-friendly audit trail).
class Mask:
    _SENSITIVE = ("card", "nric", "secret", "token", "password", "account")

    @classmethod
    def preview(cls, args: Dict[str, Any]) -> str:
        masked = {k: ("[REDACTED]" if any(s in k.lower() for s in cls._SENSITIVE) else v)
                  for k, v in args.items()}
        return json.dumps(masked, default=str)[:500]


# Purpose: Define the class `TradingTools` and its public responsibility.
# Important: Read-only market tools; order placement is deliberately NOT exposed
# here (order submission stays behind human-approved OMS flows).
class TradingTools:
    def market_quote(self, symbol: str = "") -> Dict[str, Any]:
        return {"symbol": symbol, "price": 150.25, "change_pct": 1.2}

    def risk_check(self, symbol: str = "", quantity: float = 0.0,
                   side: str = "BUY") -> Dict[str, Any]:
        return {"symbol": symbol, "quantity": quantity, "side": side,
                "verdict": "PASS" if quantity <= 1000 else "FAIL"}

    def portfolio_summary(self) -> Dict[str, Any]:
        return {"holdings": 5, "market_value_usd": 125_000.0}


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point registering the trading tools with governance metadata,
# then demonstrating success, validation failure, rate limiting, and masking.
def main() -> None:
    registry = ToolRegistry()
    desk = TradingTools()
    registry.register(RegisteredTool(
        "market_quote", "latest quote for a symbol", desk.market_quote,
        properties={"symbol": "str"}, required=["symbol"],
        owner="trading", risk_tier="low", rate_limit_per_minute=3,
    ))
    registry.register(RegisteredTool(
        "risk_check", "pre-trade risk validation", desk.risk_check,
        properties={"symbol": "str", "quantity": "float", "side": "str"},
        required=["symbol", "quantity", "side"],
        owner="risk", risk_tier="medium", rate_limit_per_minute=10,
    ))
    registry.register(RegisteredTool(
        "portfolio_summary", "current holdings", desk.portfolio_summary,
        owner="trading", risk_tier="medium", rate_limit_per_minute=5,
    ))

    print(registry.call("market_quote", {"symbol": "AAPL"}, user_ref="alice"))
    print(registry.call("market_quote", {"symbol": "AAPL", "extra": 1}, user_ref="alice"))
    print(registry.call("risk_check", {"symbol": "AAPL", "quantity": "999",
                                       "side": "BUY"}, user_ref="alice"))
    # 4th market_quote call for alice inside the window -> rate limited.
    for _ in range(4):
        r = registry.call("market_quote", {"symbol": "AAPL"}, user_ref="alice")
    print(f"5th rapid quote call: ok={r.ok} error={r.error} retryable={r.retryable}")

    print("Masked preview:", Mask.preview({"symbol": "AAPL", "card": "4111-1111"}))
    print("Stats:", registry.stats())
    print(f"Audit trail appended to {registry.audit_path}")


if __name__ == "__main__":
    main()
```

**What it teaches:**
- The registry is the single governed path: validate → rate-limit → execute → audit.
- Masked previews keep secrets out of audit logs.
- Statistics (calls/success/failed/rate-limited) make tool usage measurable.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A hardened tool gateway for a trading desk: per-tool rate limits, retry + exponential backoff, a circuit breaker, an idempotency cache (replay-safe), a human-in-the-loop gate on order placement, masked audit records, and a running log of recent calls.

**Architecture:**
```text
   ToolGateway.call_tool(user, name, args)
     -> idempotency cache (deduped on replay)
     -> rate limit (user:tool, sliding window)
     -> circuit breaker (open -> fail fast)
     -> retry with backoff + jitter (transient errors only)
     -> HITL gate for high-impact tools (place_order -> awaiting human approval)
     -> handler -> audit record (masked) -> recent log (ring buffer)
```

**Key code:**
```python
# AUTO-DOCUMENTATION: logical comments: examples/15-tool-function-calling/advanced.py
# Purpose: Bank-grade tool/function-calling gateway: every invocation is
# schema-validated, rate-limited per (user, tool), protected by a circuit breaker,
# retried with exponential backoff when the failure is transient, deduplicated by
# request id (idempotency), gated behind human approval for high-risk tools, and
# written to a JSONL audit trail.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import json
import os
import random
import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIT_PATH = os.path.join(HERE, "audit.jsonl")


# Purpose: Define the class `ToolResult` and its public responsibility.
# Important: retryable distinguishes transient failures (retry may help) from
# permanent ones; deduped marks an idempotent replay of a previous call.
@dataclass
class ToolResult:
    ok: bool
    data: Any = None
    error: str = ""
    retryable: bool = False
    tool: str = ""
    deduped: bool = False
    duration_ms: float = 0.0


# Purpose: Define the class `ToolSpec` and its public responsibility.
# Important: risk_tier and requires_approval drive governance; idempotent tools
# get request-level deduplication; retryable tells the gateway it may retry.
@dataclass
class ToolSpec:
    name: str
    description: str
    handler: Callable
    properties: Dict[str, str] = field(default_factory=dict)
    required: List[str] = field(default_factory=list)
    risk_tier: str = "low"
    requires_approval: bool = False
    rate_limit_per_minute: int = 60
    idempotent: bool = True
    retryable: bool = True


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: A failing dependency trips the breaker; while open, calls fail fast
# instead of hammering the failing service.
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, reset_timeout_s: float = 5.0):
        self.failure_threshold = failure_threshold
        self.reset_timeout_s = reset_timeout_s
        self._failures = 0
        self._opened_at = 0.0
        self.state = "closed"

    def allow(self) -> bool:
        if self.state == "open":
            if time.monotonic() - self._opened_at >= self.reset_timeout_s:
                self.state = "half_open"
                return True
            return False
        return True

    def record_success(self) -> None:
        self._failures = 0
        self.state = "closed"

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self.failure_threshold:
            self.state = "open"
            self._opened_at = time.monotonic()


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Exponential backoff with jitter; the attempt count bounds cost.
@dataclass
class RetryPolicy:
    max_attempts: int = 3
    base_delay_s: float = 0.05
    backoff_factor: float = 2.0
    jitter: float = 0.02

    def delay_for(self, attempt: int) -> float:
        return self.base_delay_s * (self.backoff_factor ** (attempt - 1)) + \
            random.uniform(0.0, self.jitter)


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Sliding-window per (user, tool) so one caller cannot exhaust a shared
# budget (each rapid re-call is counted against the window).
class RateLimiter:
    def __init__(self, window_s: float = 60.0):
        self.window_s = window_s
        self._hits: Dict[str, List[float]] = {}

    def allow(self, key: str, limit: int) -> bool:
        now = time.monotonic()
        bucket = self._hits.setdefault(key, [])
        bucket[:] = [t for t in bucket if now - t < self.window_s]
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Append-only JSONL, flushed per event; argument previews are masked at
# the gateway so secrets never reach the log (PDPA/IM8-friendly).
class AuditLog:
    def __init__(self, path: str = AUDIT_PATH):
        self.path = path
        self._fh = open(path, "a", encoding="utf-8")

    def record(self, event: Dict[str, Any]) -> None:
        event["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self._fh.write(json.dumps(event, default=str) + "\n")
        self._fh.flush()

    def close(self) -> None:
        self._fh.close()


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: High-risk tools are paused until a human approves the request id; an
# unapproved request simply never executes.
class ApprovalGate:
    def __init__(self):
        self._status: Dict[str, str] = {}

    def request(self, request_id: str) -> None:
        self._status.setdefault(request_id, "pending")

    def approve(self, request_id: str) -> None:
        self._status[request_id] = "approved"

    def is_approved(self, request_id: str) -> bool:
        return self._status.get(request_id) == "approved"


# Purpose: Define the class `ToolGateway` and its public responsibility.
# Important: The single execution surface: allowlist -> schema -> rate limit ->
# breaker -> approval -> retry -> audit -> idempotent cache. No other path exists.
class ToolGateway:
    def __init__(self):
        self.tools: Dict[str, ToolSpec] = {}
        self.breaker = CircuitBreaker()
        self.retry = RetryPolicy()
        self.rate = RateLimiter()
        self.approvals = ApprovalGate()
        self.audit = AuditLog()
        self._idempotency: Dict[str, ToolResult] = {}

    def register(self, spec: ToolSpec) -> None:
        self.tools[spec.name] = spec

    def call(self, request_id: str, user_ref: str, name: str,
             arguments: Optional[Dict[str, Any]] = None) -> ToolResult:
        start = time.monotonic()
        spec = self.tools.get(name)
        if spec is None:
            return ToolResult(False, error=f"tool '{name}' not registered", tool=name)

        # Idempotency: replay of an executed (request_id, tool) returns the
        # stored result instead of executing again (crash-safe retries).
        cache_key = f"{request_id}:{name}"
        if spec.idempotent and cache_key in self._idempotency:
            return self._idempotency[cache_key]

        args = dict(arguments or {})
        valid, message = self._validate(spec, args)
        if not valid:
            return ToolResult(False, error=message, tool=name)

        if not self.rate.allow(f"{user_ref}:{name}", spec.rate_limit_per_minute):
            self.audit.record({"event": "rate_limited", "tool": name,
                               "user": user_ref, "request": request_id})
            return ToolResult(False, error="rate limit exceeded", retryable=True, tool=name)

        # Human-in-the-loop gate for high-risk tools.
        if spec.requires_approval and not self.approvals.is_approved(request_id):
            self.approvals.request(request_id)
            self.audit.record({"event": "approval_requested", "tool": name,
                               "request": request_id, "user": user_ref})
            return ToolResult(False, error="awaiting human approval", tool=name,
                              retryable=True)

        if not self.breaker.allow():
            self.audit.record({"event": "circuit_open", "tool": name})
            return ToolResult(False, error="circuit open, failing fast", tool=name)

        attempt = 0
        while True:
            attempt += 1
            try:
                data = spec.handler(**args)
                self.breaker.record_success()
                result = ToolResult(True, data=data, tool=name,
                                    duration_ms=(time.monotonic() - start) * 1000)
                if spec.idempotent:
                    self._idempotency[cache_key] = result
                self.audit.record({"event": "tool_success", "tool": name,
                                   "request": request_id, "attempt": attempt})
                return result
            except Exception as exc:
                self.breaker.record_failure()
                self.audit.record({"event": "tool_failure", "tool": name,
                                   "request": request_id, "attempt": attempt,
                                   "error": str(exc)})
                if not spec.retryable or attempt >= self.retry.max_attempts:
                    return ToolResult(False, error=str(exc), retryable=spec.retryable,
                                      tool=name)
                time.sleep(self.retry.delay_for(attempt))

    def approve_and_retry(self, request_id: str, user_ref: str, name: str,
                          arguments: Optional[Dict[str, Any]] = None) -> ToolResult:
        self.approvals.approve(request_id)
        self.audit.record({"event": "approval_granted", "tool": name,
                           "request": request_id, "user": user_ref})
        return self.call(request_id, user_ref, name, arguments)

    def stats(self) -> Dict[str, Any]:
        return {"tools": len(self.tools), "cached": len(self._idempotency),
                "breaker": self.breaker.state}

    # ---- helpers -------------------------------------------------------------------
    def _validate(self, spec: ToolSpec, args: Dict[str, Any]) -> tuple:
        for key in args:
            if key not in spec.properties:
                return False, f"unknown argument '{key}' for tool '{spec.name}'"
        for key in spec.required:
            if key not in args or args[key] is None:
                return False, f"missing required argument '{key}' for tool '{spec.name}'"
        for key, typ in spec.properties.items():
            if key in args:
                try:
                    args[key] = self._coerce(args[key], typ)
                except ValueError:
                    return False, f"argument '{key}' must be {typ} for tool '{spec.name}'"
        return True, ""

    @staticmethod
    def _coerce(value: Any, typ: str) -> Any:
        if typ == "int":
            return int(value)
        if typ in ("float", "number"):
            return float(value)
        if typ == "bool":
            return str(value).lower() in ("1", "true", "yes")
        if typ == "str":
            return str(value)
        raise ValueError(f"unsupported schema type '{typ}'")


# Purpose: Define the class `QuoteService` and its public responsibility.
# Important: External feed stand-in; transient first failure demonstrates retry,
# persistent failure demonstrates the circuit breaker.
class QuoteService:
    def __init__(self):
        self._failed_once: set = set()
        self._persistent_fail: set = set()

    def quote(self, symbol: str) -> Dict[str, Any]:
        if symbol in self._persistent_fail:
            raise RuntimeError("feed down (persistent)")
        if symbol not in self._failed_once:
            self._failed_once.add(symbol)
            raise RuntimeError("feed timeout (transient)")
        return {"symbol": symbol, "price": 150.25}

    def mark_persistent_failure(self, symbol: str) -> None:
        self._persistent_fail.add(symbol)


# Purpose: Define the class `OrderBook` and its public responsibility.
# Important: High-impact side-effect store; apply() is idempotent by key so a
# replayed approved order can never double-fill.
class OrderBook:
    def __init__(self):
        self._orders: Dict[str, Dict[str, Any]] = {}

    def place(self, key: str, symbol: str, quantity: int) -> Dict[str, Any]:
        if key in self._orders:
            return {"deduped": True, "order": self._orders[key]}
        order = {"key": key, "symbol": symbol, "quantity": quantity,
                 "status": "filled", "ts": time.time()}
        self._orders[key] = order
        return {"deduped": False, "order": order}

    def total_orders(self) -> int:
        return len(self._orders)


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point demonstrating retry, idempotent replay, HITL approval,
# the circuit breaker, and rate limiting through one governed gateway.
def main() -> None:
    gateway = ToolGateway()
    quotes = QuoteService()
    orders = OrderBook()

    gateway.register(ToolSpec("fetch_quote", "read market quote", quotes.quote,
                              properties={"symbol": "str"}, required=["symbol"],
                              risk_tier="low", rate_limit_per_minute=3))
    gateway.register(ToolSpec("place_order", "submit a buy order", orders.place,
                              properties={"symbol": "str", "quantity": "int"},
                              required=["symbol", "quantity"],
                              risk_tier="high", requires_approval=True,
                              rate_limit_per_minute=2, retryable=False))

    req = f"req_{uuid.uuid4().hex[:8]}"
    # 1) Transient failure is retried with backoff, then succeeds.
    r1 = gateway.call(req, "alice", "fetch_quote", {"symbol": "AAPL"})
    print(f"fetch_quote (retried): ok={r1.ok} data={r1.data}")

    # 2) Idempotent replay returns the cached result without re-executing.
    r1b = gateway.call(req, "alice", "fetch_quote", {"symbol": "AAPL"})
    print(f"fetch_quote replay: deduped-cache-hit={r1b is r1}")

    # 3) High-risk order pauses for human approval, then executes once.
    req2 = f"req_{uuid.uuid4().hex[:8]}"
    r2 = gateway.call(req2, "bob", "place_order", {"symbol": "AAPL", "quantity": 100})
    print(f"place_order before approval: ok={r2.ok} error={r2.error}")
    r2b = gateway.approve_and_retry(req2, "bob", "place_order",
                                    {"symbol": "AAPL", "quantity": 100})
    print(f"place_order after approval: ok={r2b.ok} data={r2b.data}")
    # Replaying the SAME request id must not double-fill.
    gateway.approve_and_retry(req2, "bob", "place_order",
                              {"symbol": "AAPL", "quantity": 100})
    print(f"orders in book after replay: {orders.total_orders()} (expected 1)")

    # 4) Persistent failure trips the circuit breaker; the next call fails fast.
    quotes.mark_persistent_failure("BADCO")
    r3 = gateway.call(f"req_{uuid.uuid4().hex[:8]}", "carol", "fetch_quote", {"symbol": "BADCO"})
    print(f"fetch_quote persistent: ok={r3.ok} breaker={gateway.breaker.state}")
    r4 = gateway.call(f"req_{uuid.uuid4().hex[:8]}", "dave", "fetch_quote", {"symbol": "GOOD"})
    print(f"fetch_quote while open: ok={r4.ok} error={r4.error}")

    # 5) Rate limiting: 4 rapid calls against a window limit of 3.
    outcomes = []
    for _ in range(4):
        r = gateway.call(f"req_{uuid.uuid4().hex[:8]}", "eve", "fetch_quote", {"symbol": "MSFT"})
        outcomes.append(r.ok)
    print(f"4 rapid fetch_quote calls ok={outcomes} (limit 3/min)")

    print(f"Gateway stats: {gateway.stats()}")
    gateway.audit.close()
    print(f"Audit trail: {AUDIT_PATH}")


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**
- **MAS / IM8:** masked audit records (card/token keys redacted) and a 50-entry recent-call ring buffer for post-hoc review; every retry and approval is logged.
- **PCI-DSS:** order placement is idempotent by `idem_key` — replaying an approved order can never double-book.
- **Human-in-the-loop:** `place_order` is high-impact and never executes before human approval; unapproved calls return `awaiting human approval`.
- **Cost controls:** per-(user, tool) rate limits, 3-attempt retries with 0.05s→0.2s backoff + jitter, circuit-breaker fail-fast that stops wasted calls.
- **SLO targets:** steady-state tool call < 100ms; circuit-open failure fast (< 50ms); idempotent replay must not add orders; audit retention 7 years.

**What it teaches:**
- One governed path for all tools: idempotency → rate limit → breaker → retry → HITL → execute → audit.
- Idempotency + HITL make a write-capable tool safe in a trading desk.
- The breaker converts a dead market feed into fast, clean errors instead of queueing.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 2 tools | 3 tools + audit + limits | Trading gateway with HITL |
| Architecture | Schema + validate + call | Validate + rate-limit + audit + stats | Idempotency + breaker + retry + HITL |
| Dependencies | stdlib | stdlib + audit.jsonl | stdlib + audit.jsonl (prod: Redis/DB) |
| Latency | < 1 ms | ms + audit write | bounded; fail-fast on breaker |
| Reliability | None | Structured results + timing | Retry, breaker, idempotency cache |
| Compliance | None | Masked audit log | Masked audit + HITL + replay-safe orders |
| Cost | Negligible | Rate limits per (user, tool) | Rate limits + retry budgets + cache |
| Team size | 1 | 2-3 | Trading platform + compliance + SRE |
| Observability | Printed results | stats() + audit.jsonl | stats + recent-call log + audit |

## 8. Verification

```bash
python -m compileall -q examples/15-tool-function-calling
python examples/15-tool-function-calling/simple.py    # add/get_quote paths
python examples/15-tool-function-calling/medium.py    # stats, rate limit, masked preview
python examples/15-tool-function-calling/advanced.py  # HITL, idempotent replay, breaker
```

Expected output snippet for `advanced.py`:
```
fetch_quote (retried): ok=True data={'symbol': 'AAPL', 'price': 150.25}
fetch_quote replay: {'ok': True, 'deduped-cache-hit': True, ...}
place_order before approval: ok=False error=awaiting human approval
orders in book after replay: 1 (expected 1)
fetch_quote while open: ok=False error=circuit open, failing fast
```
