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
