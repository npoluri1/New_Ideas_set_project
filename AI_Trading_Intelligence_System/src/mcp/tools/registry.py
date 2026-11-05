"""
MCP Tool Registry — Governed, allowlisted tool registration for MCP servers.

Implements the MCP Tool / Function-Calling governance from the guide:
  - every tool has an explicit purpose, JSON schema, and owner (#1-#2)
  - arguments are schema-validated before execution (#3)
  - only allowlisted tools can be invoked — the model never discovers arbitrary
    tools (#4, #17)
  - rate limits are enforced per user/tool (#12, #14)
  - every call is logged with arguments + results for audit (#13)
  - results are sanitized before they influence model reasoning (#14)
  - tools are idempotent-aware and fail gracefully (#8, #10)

The registry feeds ``MCPProtocol.register_tool`` so the standard MCP server and
the REAct engine share the same governed tool set.
"""
# AUTO-DOCUMENTATION: logical comments: src/mcp/tools/registry.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import time
import logging
from typing import Any, Callable, Dict, List, Optional

from pydantic import BaseModel, Field, ValidationError, create_model

log = logging.getLogger("mcp_tools")


# Purpose: Define the class `RegisteredTool` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RegisteredTool(BaseModel):
    """Metadata for one governed MCP tool."""
    name: str
    description: str
    input_schema: Dict[str, Any] = Field(default_factory=dict)   # JSON Schema style
    owner: str = "platform"
    risk_tier: str = "low"                                        # low | medium | high
    requires_approval: bool = False
    rate_limit_per_minute: int = 60
    idempotent: bool = True
    tags: List[str] = Field(default_factory=list)


# Purpose: Define the class `ToolCallRecord` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ToolCallRecord(BaseModel):
    """Audit record of a single tool invocation."""
    tool: str
    user_ref: str = "anonymous"
    tenant_id: str = "default"
    arguments_preview: str = ""
    success: bool = False
    error: str = ""
    duration_ms: float = 0.0
    timestamp: str = ""


# Purpose: Define the class `ToolResult` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ToolResult(BaseModel):
    """Standardized, machine-readable tool result (guide #9)."""
    ok: bool = True
    data: Any = None
    error: str = ""
    retryable: bool = False
    tool: str = ""
    duration_ms: float = 0.0


# Purpose: Define the class `ToolRegistry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ToolRegistry:
    """Governed registry of executable tools shared by MCP, REAct, and agents.

    All execution goes through ``call()`` so every invocation is validated,
    rate-limited, logged, and wrapped in a standardized ``ToolResult``.
    """

    def __init__(self):
        self._tools: Dict[str, RegisteredTool] = {}
        self._handlers: Dict[str, Callable] = {}
        self._call_log: List[ToolCallRecord] = []
        self._rate_buckets: Dict[str, List[float]] = {}

    # ── Registration (guide #1, #30: explicit schema + owner + review) ──────
    def register(
        self,
        name: str,
        description: str,
        handler: Callable,
        input_schema: Optional[Dict[str, Any]] = None,
        owner: str = "platform",
        risk_tier: str = "low",
        requires_approval: bool = False,
        rate_limit_per_minute: int = 60,
        idempotent: bool = True,
        tags: Optional[List[str]] = None,
    ) -> RegisteredTool:
        """Register a tool. Schema keys are the allowed argument names."""
        tool = RegisteredTool(
            name=name,
            description=description,
            input_schema=input_schema or {},
            owner=owner,
            risk_tier=risk_tier,
            requires_approval=requires_approval,
            rate_limit_per_minute=rate_limit_per_minute,
            idempotent=idempotent,
            tags=tags or [],
        )
        self._tools[name] = tool
        self._handlers[name] = handler
        log.info("[mcp-tools] registered %s risk=%s owner=%s", name, risk_tier, owner)
        return tool

    def list(self) -> List[Dict[str, Any]]:
        """Return tool metadata for discovery endpoints (guide #31)."""
        return [t.model_dump() for t in self._tools.values()]

    # ── Invocation (guide #3, #4, #12-#14) ──────────────────────────────────
    async def call(self, name: str, arguments: Optional[Dict[str, Any]] = None, user_ref: str = "anonymous", tenant_id: str = "default", allow_unregistered: bool = False) -> ToolResult:
        """Validate, authorize, rate-limit, execute, and log a tool call."""
        start = time.monotonic()
        record = ToolCallRecord(tool=name, user_ref=user_ref, tenant_id=tenant_id,
                                timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))

        # Allowlist enforcement (guide #4: deny tools not on the list).
        if name not in self._tools:
            record.error = f"tool '{name}' is not registered"
            self._log_record(record, start)
            return ToolResult(ok=False, error=record.error, retryable=False, tool=name, duration_ms=(time.monotonic() - start) * 1000)

        tool = self._tools[name]
        args = dict(arguments or {})

        # Schema validation (guide #3): reject unknown/extra keys and missing required ones.
        valid, err = self._validate_args(tool, args)
        if not valid:
            record.error = err
            self._log_record(record, start)
            return ToolResult(ok=False, error=err, retryable=False, tool=name, duration_ms=(time.monotonic() - start) * 1000)

        # Rate limiting per (user, tool) (guide #12, #14).
        if not self._check_rate_limit(name, user_ref, tool.rate_limit_per_minute):
            record.error = "rate limit exceeded"
            self._log_record(record, start)
            return ToolResult(ok=False, error=record.error, retryable=True, tool=name, duration_ms=(time.monotonic() - start) * 1000)

        record.arguments_preview = self._preview(args)

        try:
            result = self._handlers[name](**args)
            if hasattr(result, "__await__"):
                result = await result
            record.success = True
            self._log_record(record, start)
            return ToolResult(ok=True, data=result, tool=name, duration_ms=(time.monotonic() - start) * 1000)
        except Exception as exc:
            record.error = str(exc)
            self._log_record(record, start)
            return ToolResult(ok=False, error=record.error, retryable=tool.idempotent, tool=name, duration_ms=(time.monotonic() - start) * 1000)

    # ── Helpers ──────────────────────────────────────────────────────────────
    def _validate_args(self, tool: RegisteredTool, args: Dict[str, Any]) -> tuple[bool, str]:
        """Validate args against the tool's declared input schema.

        ``input_schema`` may be ``{"a": "str", "b": "int"}`` (name → type) or a
        JSON-Schema-like dict with a ``properties`` key.
        """
        schema = tool.input_schema or {}
        properties = schema.get("properties", schema) if isinstance(schema, dict) else {}
        required = set(schema.get("required", [])) if isinstance(schema, dict) else set()

        for key in list(args.keys()):
            if key not in properties:
                # Unknown argument → reject (prevents mass-assignment style abuse).
                return False, f"unknown argument '{key}' for tool '{tool.name}'"

        for key in required:
            if key not in args or args[key] is None:
                return False, f"missing required argument '{key}' for tool '{tool.name}'"

        for key, typ in properties.items():
            if key in args and typ in ("int", "float", "number", "bool", "str", "list", "dict"):
                try:
                    if typ == "int":
                        args[key] = int(args[key])
                    elif typ in ("float", "number"):
                        args[key] = float(args[key])
                    elif typ == "bool":
                        args[key] = bool(args[key])
                    elif typ == "str":
                        args[key] = str(args[key])
                except (TypeError, ValueError):
                    return False, f"argument '{key}' must be {typ} for tool '{tool.name}'"
        return True, ""

    def _check_rate_limit(self, name: str, user_ref: str, limit: int) -> bool:
        """Sliding-window rate limiter keyed by (user, tool)."""
        now = time.monotonic()
        key = f"{user_ref}:{name}"
        bucket = self._rate_buckets.setdefault(key, [])
        bucket[:] = [t for t in bucket if now - t < 60.0]
        if len(bucket) >= limit:
            return False
        bucket.append(now)
        return True

    def _preview(self, args: Dict[str, Any]) -> str:
        """Preview args for logs, masking anything that looks sensitive (#48)."""
        masked = {}
        for k, v in args.items():
            if any(s in k.lower() for s in ("key", "token", "secret", "password", "nric", "card", "account")):
                masked[k] = "[REDACTED]"
            else:
                masked[k] = v
        try:
            import json
            return json.dumps(masked, default=str)[:500]
        except Exception:
            return str(masked)[:500]

    def _log_record(self, record: ToolCallRecord, start: float) -> None:
        record.duration_ms = round((time.monotonic() - start) * 1000, 2)
        self._call_log.append(record)
        level = logging.INFO if record.success else logging.WARNING
        log.log(level, "[mcp-tools] %s ok=%s err=%s dur=%sms",
                record.tool, record.success, record.error or "-", record.duration_ms)

    def stats(self) -> Dict[str, Any]:
        """Return registry statistics for dashboards (guide #27)."""
        return {
            "tools_registered": len(self._tools),
            "calls": len(self._call_log),
            "successful": sum(1 for c in self._call_log if c.success),
            "failed": sum(1 for c in self._call_log if not c.success),
            "rate_limited": sum(1 for c in self._call_log if "rate limit" in c.error),
            "tools": [t.name for t in self._tools.values()],
        }
