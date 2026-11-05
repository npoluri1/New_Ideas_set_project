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
