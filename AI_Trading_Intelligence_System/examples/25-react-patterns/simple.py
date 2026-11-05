# AUTO-DOCUMENTATION: logical comments: examples/25-react-patterns/simple.py
# Purpose: Minimal REAct demonstration: a parser that extracts the structured
# ACTION:/FINAL: protocol from model text, validates actions against an
# allowlist, and executes them, feeding observations back into the loop.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import re
from typing import Any, Dict, Optional, Tuple

# The REAct protocol is deliberately textual and regex-parseable so any model can
# emit it; ACTION carries a tool name plus key=value arguments, FINAL carries the
# answer that ends the loop.
_ACTION_RE = re.compile(r"ACTION:\s*([a-z_0-9]+)\s*(?:\((.*)\))?", re.IGNORECASE | re.DOTALL)
_FINAL_RE = re.compile(r"FINAL:\s*(.+)", re.IGNORECASE | re.DOTALL)


# Purpose: Define the class `ToolResult` and its public responsibility.
# Important: Uniform result shape (ok/error/retryable) so the loop and callers
# handle success and failure the same way.
class ToolResult:
    def __init__(self, ok: bool, data: Any = None, error: str = "",
                 retryable: bool = False):
        self.ok = ok
        self.data = data
        self.error = error
        self.retryable = retryable


# Purpose: Define the function `parse_react` and its public responsibility.
# Important: Extraction is tolerant of surrounding prose; FINAL is checked first
# because a model may emit both markers in the same turn.
def parse_react(text: str) -> Dict[str, Any]:
    final_m = _FINAL_RE.search(text)
    if final_m:
        return {"kind": "final", "answer": final_m.group(1).strip()}
    action_m = _ACTION_RE.search(text)
    if action_m:
        return {"kind": "action", "name": action_m.group(1).lower(),
                "args": _parse_args(action_m.group(2))}
    return {"kind": "none"}


# Purpose: Define the function `_parse_args` and its public responsibility.
# Important: Defensive key=value parser; values are stripped of quotes and numbers
# are coerced so both ACTION: tool(a=1) and ACTION: tool(a="1") work.
def _parse_args(raw: Optional[str]) -> Dict[str, Any]:
    args: Dict[str, Any] = {}
    if not raw:
        return args
    for part in re.split(r"[,\n]", raw):
        if "=" in part:
            key, _, value = part.partition("=")
            value = value.strip().strip('"').strip("'")
            args[key.strip()] = _coerce(value)
    return args


# Purpose: Define the function `_coerce` and its public responsibility.
# Important: Ints, floats, and booleans arrive from the protocol as text; they are
# converted once at the boundary so tools receive native types.
def _coerce(value: str) -> Any:
    low = value.lower()
    if low in ("true", "false"):
        return low == "true"
    try:
        return int(value)
    except ValueError:
        pass
    try:
        return float(value)
    except ValueError:
        return value


# Purpose: Define the class `ReactExecutor` and its public responsibility.
# Important: The allowlist is enforced BEFORE any side effect; an action that is
# not registered is denied even if it is well-formed.
class ReactExecutor:
    """Executes allowlisted actions and returns structured ToolResults."""

    ALLOWLIST = ("multiply", "square")

    def __init__(self):
        self._tools: Dict[str, Any] = {
            "multiply": lambda a, b: a * b,
            "square": lambda a: a * a,
        }

    def execute(self, name: str, args: Dict[str, str]) -> ToolResult:
        if name not in self.ALLOWLIST:
            return ToolResult(False, error=f"'{name}' is not in the allowlist")
        handler = self._tools.get(name)
        if handler is None:
            return ToolResult(False, error=f"tool '{name}' not registered")
        try:
            return ToolResult(True, data=handler(**args))
        except Exception as exc:
            return ToolResult(False, error=str(exc))


# Purpose: Define the class `ScriptedLLM` and its public responsibility.
# Important: Deterministic stand-in for a hosted model; its text output is what
# the parser consumes, so it exercises the real protocol end to end.
class ScriptedLLM:
    def call(self, step: int, observation: str) -> str:
        if step == 0:
            return "Thought: multiply first.\nACTION: multiply(a=3, b=4)"
        if step == 1:
            return f"Thought: square the result ({observation}).\nACTION: square(a={observation})"
        return f"Thought: all steps done, answer is {observation}.\nFINAL: {observation}"


# Purpose: Define the class `ReactLoop` and its public responsibility.
# Important: The core loop is think -> act -> observe -> repeat, bounded by
# max_steps; the answer arrives only via the FINAL marker.
class ReactLoop:
    def __init__(self, llm: ScriptedLLM, executor: ReactExecutor, max_steps: int = 6):
        self.llm = llm
        self.executor = executor
        self.max_steps = max_steps
        self.trace: list = []

    def run(self, task: str) -> Tuple[Any, int]:
        observation = ""
        for step in range(self.max_steps):
            content = self.llm.call(step, observation)
            parsed = parse_react(content)
            if parsed["kind"] == "final":
                return parsed["answer"], len(self.trace)
            if parsed["kind"] != "action":
                raise RuntimeError("model produced no parseable action")

            result = self.executor.execute(parsed["name"], parsed["args"])
            self.trace.append({"step": step, "action": parsed["name"],
                               "args": parsed["args"], "ok": result.ok,
                               "observation": result.data if result.ok else result.error})
            if not result.ok:
                raise RuntimeError(result.error)
            observation = str(result.data)
        raise RuntimeError("max steps reached without FINAL")


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point running a successful loop plus a denial demo showing
# the allowlist blocking an out-of-scope action.
def main() -> None:
    loop = ReactLoop(ScriptedLLM(), ReactExecutor())
    answer, steps = loop.run("compute square of 3 times 4")
    print(f"REAct loop completed in {steps} steps, answer={answer}")
    for entry in loop.trace:
        print(f"  ACTION {entry['action']}({entry['args']}) -> {entry['observation']}")

    denied = ReactExecutor().execute("rm", {"path": "/etc"})
    print(f"Denial demo: rm allowed={denied.ok} error={denied.error}")


if __name__ == "__main__":
    main()
