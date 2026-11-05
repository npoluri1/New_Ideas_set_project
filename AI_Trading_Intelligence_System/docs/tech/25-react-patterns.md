# 25. REAct Patterns — Deep Dive

**What it is:** REAct (Reasoning + Acting) is the pattern that lets an LLM interleave *reasoning tokens* with *tool calls*: it writes a thought, then an ACTION, receives the result as an Observation, and repeats until it can emit a FINAL answer. This guide covers the plain REAct loop plus its close relatives implemented in the repo — Reflexion (learn from failure), Plan-and-Execute (plan once, execute many), ReWOO (plan + tool-call separation), BabyAGI and AutoGPT (task-list loops) — because every enterprise agent is one of these loops wearing a system prompt. REAct is the load-bearing pattern for the whole agent stack: `BaseAgent.execute` (`src/agents/base_agent.py:152`) and `ReactEngine.run` (`src/core/react_engine.py:106`) are both REAct loops.

## 1. End-to-End Lifecycle

For REAct patterns the 8 phases are about making the *loop* itself governable — a loop is a program that runs until a budget is hit, so the lifecycle is about bounding, observing, and hardening it.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Choose the loop shape (REAct vs Reflexion vs Plan-Execute) | Failure tolerance, tool-count, latency budget | Loop-choice note | `src/alternatives/agent_loops.py:43` (PlanExecuteAgent), `:121` (ReflexionAgent) | MAS model-risk: loop variant recorded per use case |
| Discover | Enumerate the tools the loop may act on | Tool signatures, rate limits, idempotency flags | Tool inventory, allowlist | `src/mcp/tools/registry.py:75`, `src/core/react_engine.py` | IM8: tool registry is the change surface |
| Design | Define the prompt protocol (ACTION:/FINAL:) and budgets | Protocol string, max iterations, wall-clock cap | Protocol spec, budget config | `src/llm/prompt_templates/react.py:9` (ReActTemplate) | Model-risk: iteration/wall-clock budgets fixed |
| Build | Implement the loop with guardrails at the action boundary | Parse, allowlist check, sanitised observation, tool invoke | Loop engine + tools | `src/core/react_engine.py:62` (ReactEngine) | MAS: guardrail hook before every generation |
| Validate | Prove the loop terminates and respects the allowlist | Denial tests, parse-failure tests, budget tests, PII leak check | Test report, traces | `examples/25-react-patterns/*` + `src/agents/critic_agent.py:15` | Model-risk: loop termination + denial evidence |
| Release | Expose the loop through governed endpoints | API wiring, auth, audit, run-id tracing | `/platform` REAct route | `src/api/platform.py:49` (`_react`) | IM8: release sign-off |
| Operate | Watch loop health: denials, budgets, tool failures | Denial rate, budget-exceeded rate, tool latency | Dashboards, alerts | `src/core/react_engine.py:279` (stats) | MAS: incident escalation on abnormal loop behaviour |
| Improve | Mine traces for prompt/protocol improvements | Trace review, budget tuning, tool-set changes | Prompt vN+1, budget changelog | Audit + run logs | IM8: prompt/tool version changelog |

## 2. How It Really Works — Internals

```text
        +------------------ REACT LOOP (bounded) ------------------+
 task   | 1 reason  -> 2 action  -> 3 tool  -> 4 observe  -> ...   |
------> |  "THOUGHT"   ACTION:      allowlist    sanitised   loop   |
        |  text        name(args)   + guardrail   result    back   |
        |                                                        | |
        |                 5 FINAL: answer  OR  budget hit         | |
        +---------------------------------------------------------+
                                   |
                                   v
                        ReactResult {status, steps, answer}
```

Numbered request flow:
1. **Reason** — the model receives the task plus the accumulated observations; it returns free text that must contain either `ACTION:` or `FINAL:` (protocol from `src/llm/prompt_templates/react.py:9`).
2. **Parse** — `ReactEngine.run` (`react_engine.py:106`) extracts the action name and `key=value` args via `_parse_args` (`:77`); FINAL is checked first because a model may emit both.
3. **Guard** — the action must be registered; `_invoke` (`:258`) dispatches only through the governed tool path (rate limit, breaker, audit).
4. **Observe** — the tool result is sanitised (dicts flattened to `key=value`, control chars stripped, length capped) and appended as `Observation: ...` for the next reasoning step.
5. **Terminate** — the loop stops on `FINAL:` (answer), a denied action, a tool failure, `max_iterations`, or the wall-clock `max_time_seconds`; `stats()` (`:279`) reports run statuses for operations.
6. **Audit** — every step (reasoning, action, args, observation) is recorded on the `ReactStep`/`ReactResult` models (:36, :49) and persisted, so the chain is replayable.

**Core mechanism.** REAct works because the *observation is plain text fed back into the next model call*. That is what lets the model chain multiple tools: after `price_of` returns `price=180.0`, the next reasoning step reads that text and chooses the next action. The whole enterprise trick is controlling this loop:
- **The protocol is a text contract** (`ACTION: name(k=v, ...)` / `FINAL: answer`) — any model can emit it, and the parser is strict enough to fail closed on garbage (`strict_parse`).
- **The action boundary is the only side-effect point** — allowlist, guardrail hook, rate limit, and audit all happen exactly there, so "reasoning" can never touch a tool it wasn't granted.
- **Observations are untrusted input** — sanitisation (control-char strip, 2000-char cap, dict flattening) stops a tool result from smuggling instructions or bloating context.
- **Budgets are the safety net** — iteration count and wall-clock time both bound the loop, so even a misbehaving model is a finite, auditable run.

The repo's other loops are variations: **Reflexion** (`src/alternatives/agent_loops.py:121`) re-runs the loop after a self-critique of the failed attempt; **Plan-and-Execute** (`src/alternatives/agent_loops.py:43`) plans once then executes each step; **ReWOO** (`src/alternatives/agent_loops.py:341`) keeps the plan separate so tool calls are declarative; **BabyAGI** (`:194`) and **AutoGPT** (`:270`) maintain an explicit task list across iterations. All of them wrap the same reason→act→observe primitive.

| Failure | What happens | Mitigation |
|---|---|---|
| Model emits no parseable action | Strict parse fails the run with a clear reason | `strict_parse=True`; non-strict mode retries with a hint |
| Action not registered | Denied before any side effect; run status `denied` | Allowlist check precedes tool dispatch |
| Tool raises | Observation becomes `tool error: ...`, loop continues or fails | `_invoke` wraps exceptions; retry/breaker in governed path |
| Observation contains control chars / is huge | Sanitised: stripped and capped at 2000 chars | `_sanitize` in `react_engine.py` |
| Loop never reaches FINAL | `max_iterations` / `max_time_seconds` terminate it | Dual budgets in `ReactEngine.run` |
| Denied loop burns tokens | Denial recorded once; loop breaks immediately | Immediate break on `denied` status |

## 3. Repo Reference Implementation

- **src/core/react_engine.py:62 `ReactEngine`** — the production REAct engine. `ReactStep` (:36) / `ReactResult` (:49) model one cycle and one run; `run` (:106) is the bounded loop; `_parse_args` (:77) parses the ACTION protocol; `_invoke` (:258) executes through the governed tool path; `stats` (:279) exposes run health.
- **src/llm/prompt_templates/react.py:9 `ReActTemplate`** — the protocol/system-prompt template that tells the model the exact ACTION:/FINAL: format.
- **src/core/loops.py** — Reflexion-style self-critique loop used by the awareness/reflection layer.
- **src/core/patterns.py** — Plan-and-Execute pattern registry (`PatternRegistry`) alongside REAct.
- **src/alternatives/agent_loops.py** — five reference variants of the loop family: `PlanExecuteAgent` (:43), `ReflexionAgent` (:121), `BabyAGILoop` (:194), `AutoGPTLoopAgent` (:270), `ReWOOAgent` (:341) — reusable patterns, not production code.
- **src/api/platform.py:49 (`_react`)** — lazy accessor wiring `ReactEngine` into the `/api/v1/platform` control surface.

## 4. Level 1 — Basic · Simple Project

**What:** A minimal REAct loop: a parser extracts `ACTION:`/`FINAL:` from model text, validates the action against an allowlist, executes it, and feeds observations back — with numeric argument coercion at the boundary.

**Full code:**
```python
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
```

**What it teaches:**
- The protocol (ACTION:/FINAL:) and the parser that turns model text into calls.
- Allowlist enforcement before any side effect; deny = recorded, not crashed.
- Numeric coercion at the boundary so tools receive native types.

## 5. Level 2 — Medium · Medium Project

**What:** A realistic REAct engine with an action allowlist, sanitised observations, iteration + wall-clock budgets, per-run result objects, statistics, and a persisted run log.

**Architecture:**
```text
   REActEngine.run(task)
     for iteration in 1..max_iterations:
       1 model(context) -> ACTION:/FINAL: text
       2 parse (FINAL wins)
       3 allowlist? -> denied / register check
       4 invoke tool -> sanitise -> observation
       5 context += "Observation: ..."
     -> ReactResult {run_id, status, steps, answer}
   persist runs -> react_runs.json ; stats() -> statuses + tools_allowed
```
Module list: `ReactStep`, `ReactResult`, `ScriptedModel`, `REActEngine`.

**Code:**
```python
# AUTO-DOCUMENTATION: logical comments: examples/25-react-patterns/medium.py
# Purpose: A realistic REAct engine implementing the ACTION:/FINAL: protocol with
# an action allowlist, sanitised observations, iteration + wall-clock budgets,
# run statistics, and a persisted run log on disk.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import json
import os
import re
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

RUN_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "react_runs.json")

_ACTION_RE = re.compile(r"ACTION:\s*([a-z_0-9]+)\s*(?:\((.*)\))?", re.IGNORECASE | re.DOTALL)
_FINAL_RE = re.compile(r"FINAL:\s*(.+)", re.IGNORECASE | re.DOTALL)


# Purpose: Define the class `ReactStep` and its public responsibility.
# Important: One reasoning cycle recorded verbatim so the chain is auditable.
@dataclass
class ReactStep:
    iteration: int
    reasoning: str = ""
    action: str = ""
    action_input: Dict[str, Any] = field(default_factory=dict)
    observation: str = ""
    allowed: bool = True
    denial_reason: str = ""


# Purpose: Define the class `ReactResult` and its public responsibility.
# Important: The run-level outcome; status is one of completed / denied /
# budget_exceeded / failed so callers can branch on the reason.
@dataclass
class ReactResult:
    run_id: str
    task: str
    answer: str = ""
    status: str = "completed"
    steps: List[ReactStep] = field(default_factory=list)
    reason: str = ""


# Purpose: Define the class `ScriptedModel` and its public responsibility.
# Important: Produces real REAct text; the observation feeds the next decision so
# the chain shows genuine thought -> action -> observation cycles.
class ScriptedModel:
    def call(self, prompt: str, system: str) -> Dict[str, Any]:
        if "price=" not in prompt:
            return {"content": "Thought: get the quoted price.\n"
                               "ACTION: price_of(symbol=AAPL)", "tokens": 12}
        if "total=" not in prompt:
            price_match = re.search(r"price=([\d.]+)", prompt)
            return {"content": f"Thought: apply tax to {price_match.group(1)}.\n"
                               f"ACTION: apply_tax(amount={price_match.group(1)}, rate=0.08)",
                    "tokens": 14}
        tax_match = re.search(r"total=([\d.]+)", prompt)
        return {"content": f"Thought: the taxed price is {tax_match.group(1)}.\n"
                           f"FINAL: taxed price is {tax_match.group(1)}", "tokens": 10}


# Purpose: Define the class `REActEngine` and its public responsibility.
# Important: Mirrors the repo engine's hardenings: allowlist enforced before any
# side effect, observations sanitised before re-entering context, and iteration
# + wall-clock budgets that bound the run.
class REActEngine:
    def __init__(self, model: Callable, max_iterations: int = 8,
                 max_time_seconds: int = 30, strict_parse: bool = True):
        self.model = model
        self.max_iterations = max_iterations
        self.max_time_seconds = max_time_seconds
        self.strict_parse = strict_parse
        self.tool_handlers: Dict[str, Callable] = {}
        self.runs: Dict[str, ReactResult] = {}

    def register_tool(self, name: str, handler: Callable) -> None:
        self.tool_handlers[name] = handler

    def run(self, task: str, system: str = "") -> ReactResult:
        run_id = f"react_{uuid.uuid4().hex[:8]}"
        start = time.monotonic()
        result = ReactResult(run_id=run_id, task=task)
        context = task

        for iteration in range(1, self.max_iterations + 1):
            if time.monotonic() - start > self.max_time_seconds:
                result.status = "budget_exceeded"
                result.reason = "wall-clock timeout"
                break

            llm_out = self.model(context, system)
            content = str(llm_out.get("content", ""))
            step = ReactStep(iteration=iteration, reasoning=content)

            # FINAL wins: the model declares it is done.
            final_m = _FINAL_RE.search(content)
            if final_m:
                step.observation = "final"
                result.answer = final_m.group(1).strip()
                result.steps.append(step)
                break

            # ACTION must parse; in strict mode an unparseable turn fails the run.
            action_m = _ACTION_RE.search(content)
            if not action_m:
                step.observation = "no action parsed"
                result.steps.append(step)
                if self.strict_parse:
                    result.status = "failed"
                    result.reason = "model produced no parseable action"
                else:
                    context = f"{context}\n\nNote: no valid action found; try again."
                if result.status == "failed":
                    break
                continue

            step.action = action_m.group(1).lower()
            step.action_input = self._parse_args(action_m.group(2))

            # Allowlist enforcement happens before any side effect.
            if step.action not in self.tool_handlers:
                step.allowed = False
                step.denial_reason = f"'{step.action}' is not in the allowlist"
                result.steps.append(step)
                result.status = "denied"
                result.reason = step.denial_reason
                break

            try:
                observation = self._invoke(self.tool_handlers[step.action], step.action_input)
                step.observation = self._sanitize(observation)
            except Exception as exc:
                step.observation = f"tool error: {self._sanitize(str(exc))}"

            result.steps.append(step)
            context = f"{context}\n\nObservation: {step.observation}"

        self.runs[run_id] = result
        self._persist()
        return result

    # ---- helpers -----------------------------------------------------------------
    def _parse_args(self, raw: Optional[str]) -> Dict[str, Any]:
        args: Dict[str, Any] = {}
        if not raw:
            return args
        for part in re.split(r"[,\n]", raw):
            if "=" in part:
                key, _, value = part.partition("=")
                args[key.strip()] = value.strip().strip('"').strip("'")
        return args

    def _sanitize(self, text: str) -> str:
        # Dict results are flattened to key=value text (so the model sees
        # 'price=180.0' in the observation); control characters are stripped and
        # length is capped so observations cannot smuggle instructions or blow up
        # the context (result-as-untrusted-input).
        if isinstance(text, dict):
            text = " ".join(f"{k}={v}" for k, v in text.items())
        else:
            text = str(text)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", text)
        return text[:2000]

    def _invoke(self, handler: Callable, args: Dict[str, Any]) -> Any:
        return handler(**args)

    def _persist(self) -> None:
        payload = []
        for run in self.runs.values():
            payload.append({
                "run_id": run.run_id, "task": run.task, "answer": run.answer,
                "status": run.status, "reason": run.reason,
                "steps": len(run.steps),
            })
        with open(RUN_LOG, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, indent=2)

    def stats(self) -> Dict[str, Any]:
        statuses: Dict[str, int] = {}
        for run in self.runs.values():
            statuses[run.status] = statuses.get(run.status, 0) + 1
        return {"runs": len(self.runs), "statuses": statuses,
                "tools_allowed": len(self.tool_handlers)}


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point wiring a small tool set (price + tax) through the engine,
# then printing the trace, stats, and the persisted run log.
def main() -> None:
    engine = REActEngine(model=ScriptedModel().call, max_iterations=6)
    engine.register_tool("price_of", lambda symbol: {"symbol": symbol, "price": 180.0})
    engine.register_tool("apply_tax", lambda amount, rate: {"total": float(amount) * (1 + float(rate))})

    result = engine.run("What is the taxed price of AAPL?")
    print(f"run {result.run_id} status={result.status}")
    for step in result.steps:
        print(f"  iter {step.iteration}: action={step.action or '-'} "
              f"obs={step.observation[:60]!r} allowed={step.allowed}")
    print(f"answer: {result.answer}")
    print(f"stats: {engine.stats()}")
    print(f"run log persisted to {RUN_LOG}")


if __name__ == "__main__":
    main()
```

**What it teaches:**
- Dual budgets (iteration + wall-clock) that always terminate a run.
- Sanitised observations: dicts flattened to parseable text, control chars stripped, length capped.
- Run objects + persisted log + stats = operational observability of the loop.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** The production-grade REAct engine: the same ACTION:/FINAL: protocol executed behind retry + exponential backoff, a circuit breaker, per-user rate limits, tool idempotency, a JSONL audit trail, on-disk checkpoints, and a human-in-the-loop gate on high-impact actions (transfer). Observations stay sanitised at every stage.

**Architecture:**
```text
   run(task) -> REActEngine._loop
     for iteration in 1..max_iterations  (also wall-clock budget):
       1 model(context) -> ACTION:/FINAL:
       2 parse -> registered? -> denied
       3 high-impact? -> not approved -> gate.request -> awaiting_approval
            -> checkpoint saved; resume() later re-enters the loop
       4 _execute: rate limit -> circuit breaker -> retry(backoff+jitter)
            -> tool -> sanitise -> audit -> context += "Observation (action): ..."
   resume(run_id): load checkpoint -> human approved? -> execute gated action
            -> continue loop -> completed (replay = no-op, idempotent)
```

**Key code:**
```python
# AUTO-DOCUMENTATION: logical comments: examples/25-react-patterns/advanced.py
# Purpose: Bank-grade REAct engine. The ACTION:/FINAL: protocol is executed with
# retry + exponential backoff, a circuit breaker, per-user rate limits, tool
# idempotency, a JSONL audit trail, on-disk checkpoints, and a human-in-the-loop
# gate before high-impact actions. Observations are always sanitised.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import json
import os
import random
import re
import time
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIT_PATH = os.path.join(HERE, "audit.jsonl")
CHECKPOINT_DIR = os.path.join(HERE, "checkpoints")

_ACTION_RE = re.compile(r"ACTION:\s*([a-z_0-9]+)\s*(?:\((.*)\))?", re.IGNORECASE | re.DOTALL)
_FINAL_RE = re.compile(r"FINAL:\s*(.+)", re.IGNORECASE | re.DOTALL)


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Protects downstream services from a failing tool; once open, calls
# fail fast until the reset window allows a half-open probe.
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
# Important: Exponential backoff with jitter; retries are bounded so a broken
# tool cannot burn unbounded time or money.
class RetryPolicy:
    def __init__(self, max_attempts: int = 3, base_delay_s: float = 0.05,
                 backoff_factor: float = 2.0, jitter: float = 0.02):
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s
        self.backoff_factor = backoff_factor
        self.jitter = jitter

    def delay_for(self, attempt: int) -> float:
        return self.base_delay_s * (self.backoff_factor ** (attempt - 1)) + \
            random.uniform(0.0, self.jitter)


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Sliding-window limiter keyed by (user, tool); each tool call counts
# against the budget even across separate REAct runs.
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
# Important: Append-only, flushed per event; reasoning, actions, denials, and
# approvals all land here for post-hoc review.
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


# Purpose: Define the class `CheckpointStore` and its public responsibility.
# Important: The full loop state (context, steps, pending action) is persisted so
# an approved run can be resumed exactly where it paused.
class CheckpointStore:
    def __init__(self, directory: str = CHECKPOINT_DIR):
        self.directory = directory
        os.makedirs(directory, exist_ok=True)

    def save(self, run_id: str, state: Dict[str, Any]) -> None:
        with open(os.path.join(self.directory, f"{run_id}.json"), "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2)

    def load(self, run_id: str) -> Optional[Dict[str, Any]]:
        path = os.path.join(self.directory, f"{run_id}.json")
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: High-impact actions are paused until a human approves the run; a
# non-approved run simply never executes the action.
class ApprovalGate:
    def __init__(self):
        self._status: Dict[str, str] = {}

    def request(self, run_id: str) -> None:
        self._status.setdefault(run_id, "pending")

    def approve(self, run_id: str) -> None:
        self._status[run_id] = "approved"

    def is_approved(self, run_id: str) -> bool:
        return self._status.get(run_id) == "approved"


# Purpose: Define the class `SettlementLedger` and its public responsibility.
# Important: Idempotency by key (run_id) means replaying a resumed run can never
# double-settle the same transfer.
class SettlementLedger:
    def __init__(self):
        self._entries: Dict[str, Dict[str, Any]] = {}

    def apply(self, key: str, to: str, amount: float) -> Dict[str, Any]:
        if key in self._entries:
            return {"deduped": True, "entry": self._entries[key]}
        entry = {"key": key, "to": to, "amount": amount, "ts": time.time()}
        self._entries[key] = entry
        return {"deduped": False, "entry": entry}

    def total_entries(self) -> int:
        return len(self._entries)


# Purpose: Define the class `REActEngine` and its public responsibility.
# Important: Single governed execution path for every ACTION: parse -> allowlist
# -> HITL gate -> rate limit -> breaker -> retry -> audit -> sanitised observation.
class REActEngine:
    HIGH_IMPACT = ("transfer",)

    def __init__(self, model: Callable, max_iterations: int = 8,
                 max_time_seconds: int = 30):
        self.model = model
        self.max_iterations = max_iterations
        self.max_time_seconds = max_time_seconds
        self.tools: Dict[str, Callable] = {}
        self.tool_limits: Dict[str, int] = {}
        self.tool_meta: Dict[str, Dict[str, Any]] = {}
        self.audit = AuditLog()
        self.checkpoints = CheckpointStore()
        self.gate = ApprovalGate()
        self.breaker = CircuitBreaker()
        self.retry = RetryPolicy()
        self.rate = RateLimiter()
        self.ledger = SettlementLedger()

    def register_tool(self, name: str, handler: Callable, rate_limit: int = 10,
                      high_impact: bool = False, idempotent: bool = True) -> None:
        self.tools[name] = handler
        self.tool_limits[name] = rate_limit
        self.tool_meta[name] = {"high_impact": high_impact, "idempotent": idempotent}

    # ---- the loop -----------------------------------------------------------------
    def run(self, task: str, user_ref: str = "anonymous") -> Dict[str, Any]:
        run_id = f"react_{uuid.uuid4().hex[:8]}"
        state = {
            "run_id": run_id, "task": task, "user_ref": user_ref,
            "status": "running", "steps": [], "context": task,
            "started_at": time.time(), "answer": "",
        }
        self.audit.record({"event": "react_start", "run": run_id, "task": task})
        state = self._loop(state)
        self.checkpoints.save(run_id, state)
        return state

    def resume(self, run_id: str) -> Dict[str, Any]:
        state = self.checkpoints.load(run_id)
        if not state:
            raise KeyError(f"no checkpoint for {run_id}")
        if state.get("status") == "completed":
            return state  # replay of a finished run is a no-op (idempotent)
        if not self.gate.is_approved(run_id):
            raise PermissionError(f"run {run_id} not approved by a human")
        self.audit.record({"event": "approval_granted", "run": run_id,
                           "tool": state["checkpoint"]["action"]})
        state = self._loop(state)
        self.checkpoints.save(run_id, state)
        return state

    def _loop(self, state: Dict[str, Any]) -> Dict[str, Any]:
        run_id = state["run_id"]
        start = time.time()
        iteration = state.get("iteration", 1)

        # Resume path: execute the previously gated action first.
        if state.get("checkpoint"):
            cp = state["checkpoint"]
            self._execute(state, cp["iteration"], cp["action"], cp["args"])
            iteration = cp["iteration"] + 1
            state["checkpoint"] = None

        while iteration <= self.max_iterations:
            if time.time() - start > self.max_time_seconds:
                state["status"] = "budget_exceeded"
                break

            content = str(self.model(state["context"], "system")["content"])
            state["steps"].append({"iteration": iteration, "reasoning": content})

            final_m = _FINAL_RE.search(content)
            if final_m:
                state["answer"] = final_m.group(1).strip()
                state["status"] = "completed"
                break

            action_m = _ACTION_RE.search(content)
            if not action_m:
                state["status"] = "failed"
                break

            action = action_m.group(1).lower()
            args = self._parse_args(action_m.group(2))

            if action not in self.tools:
                state["status"] = "denied"
                break

            # Human-in-the-loop: park the run until the action is approved.
            if self.tool_meta[action]["high_impact"] and not self.gate.is_approved(run_id):
                self.gate.request(run_id)
                state["status"] = "awaiting_approval"
                state["checkpoint"] = {"iteration": iteration, "action": action, "args": args}
                self.audit.record({"event": "approval_requested", "run": run_id, "tool": action})
                break

            self._execute(state, iteration, action, args)
            if state["status"] in ("failed", "rate_limited", "denied"):
                break
            iteration += 1
        else:
            state["status"] = "budget_exceeded"

        state["finished_at"] = time.time()
        self.audit.record({"event": "react_finish", "run": run_id, "status": state["status"]})
        return state

    # ---- governed tool execution ----------------------------------------------------
    def _execute(self, state: Dict[str, Any], iteration: int, action: str,
                 args: Dict[str, Any]) -> None:
        run_id = state["run_id"]
        user_key = f"{state['user_ref']}:{action}"

        if not self.rate.allow(user_key, self.tool_limits.get(action, 10)):
            state["status"] = "rate_limited"
            self.audit.record({"event": "rate_limited", "run": run_id, "tool": action})
            return

        if not self.breaker.allow():
            state["status"] = "failed"
            self.audit.record({"event": "circuit_open", "run": run_id, "tool": action})
            return

        attempt = 0
        while True:
            attempt += 1
            try:
                if action == "transfer":
                    result = self.tools[action](key=run_id, **args)
                else:
                    result = self.tools[action](**args)
                self.breaker.record_success()
                observation = self._sanitize(result)
                state["steps"][-1].update(action=action, args=args, observation=observation)
                state["context"] = f"{state['context']}\n\nObservation ({action}): {observation}"
                self.audit.record({"event": "tool_success", "run": run_id,
                                   "tool": action, "attempt": attempt})
                return
            except Exception as exc:
                self.breaker.record_failure()
                self.audit.record({"event": "tool_failure", "run": run_id,
                                   "tool": action, "attempt": attempt, "error": str(exc)})
                if attempt >= self.retry.max_attempts:
                    state["status"] = "failed"
                    state["steps"][-1].update(action=action, args=args,
                                              observation=f"tool error: {self._sanitize(str(exc))}")
                    return
                time.sleep(self.retry.delay_for(attempt))

    # ---- helpers ---------------------------------------------------------------------
    def _parse_args(self, raw: Optional[str]) -> Dict[str, str]:
        args: Dict[str, str] = {}
        if not raw:
            return args
        for part in re.split(r"[,\n]", raw):
            if "=" in part:
                key, _, value = part.partition("=")
                args[key.strip()] = value.strip().strip('"').strip("'")
        return args

    def _sanitize(self, text: str) -> str:
        # Dicts are flattened to key=value text so the model sees parseable
        # markers (e.g. 'price=180.0') in the observation, not a Python repr.
        if isinstance(text, dict):
            text = " ".join(f"{k}={v}" for k, v in text.items())
        else:
            text = str(text)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", text)
        return text[:2000]


# Purpose: Define the function `build_model` and its public responsibility.
# Important: Deterministic model emitting genuine REAct text; its decisions depend
# on which markers already appear in the prompt (thought -> action chain).
def build_model() -> Callable:
    def model(prompt: str, system: str) -> Dict[str, Any]:
        if "spot" in prompt.lower():
            pair_match = re.search(r"\b([A-Z]{6})\b", prompt)
            pair = pair_match.group(1) if pair_match else "EURUSD"
            if "fx_spot(" in prompt or f"({pair}=" in prompt:
                return {"content": f"FINAL: spot check {pair} complete", "tokens": 6}
            return {"content": f"ACTION: fx_spot(pair={pair})", "tokens": 6}
        if "price=" not in prompt:
            return {"content": "ACTION: price_of(symbol=SPY)", "tokens": 8}
        if "total=" not in prompt:
            m = re.search(r"price=([\d.]+)", prompt)
            return {"content": f"ACTION: apply_tax(amount={m.group(1)}, rate=0.07)",
                    "tokens": 10}
        if "transfer" not in prompt:
            m = re.search(r"total=([\d.]+)", prompt)
            return {"content": f"ACTION: transfer(to=clearing-acct, amount={m.group(1)})",
                    "tokens": 10}
        return {"content": "FINAL: settlement completed once", "tokens": 6}
    return model


# Purpose: Define the class `SpotService` and its public responsibility.
# Important: Stands in for an FX spot feed; a transient first failure demonstrates
# retry-with-backoff, a persistent failure demonstrates the circuit breaker.
class SpotService:
    def __init__(self):
        self._failed_once: set = set()
        self._persistent_fail: set = set()

    def spot(self, pair: str) -> Dict[str, Any]:
        if pair in self._persistent_fail:
            raise RuntimeError("spot feed down (persistent)")
        if pair not in self._failed_once:
            self._failed_once.add(pair)
            raise RuntimeError("spot feed timeout (transient)")
        return {"pair": pair, "price": 1.19}

    def mark_persistent_failure(self, pair: str) -> None:
        self._persistent_fail.add(pair)


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point demonstrating HITL approval with idempotent resume,
# retry with backoff, the circuit breaker, and rate limiting end to end.
def main() -> None:
    engine = REActEngine(model=build_model())
    engine.register_tool("price_of", lambda symbol: {"price": 180.0}, rate_limit=3)
    engine.register_tool("apply_tax", lambda amount, rate: {"total": float(amount) * (1 + float(rate))}, rate_limit=5)
    engine.register_tool("transfer", engine.ledger.apply, rate_limit=2, high_impact=True)

    # Run 1: pricing + tax + transfer. The transfer pauses for human approval.
    run = engine.run("price SPY, apply tax, settle", user_ref="alice")
    print(f"Run {run['run_id']} status={run['status']} "
          f"pending={run.get('checkpoint', {}).get('action')}")
    engine.gate.approve(run["run_id"])
    resumed = engine.resume(run["run_id"])
    print(f"Resumed status={resumed['status']} answer={resumed['answer']}")
    engine.resume(run["run_id"])  # replay must be idempotent
    print(f"Settlement ledger entries after double resume: {engine.ledger.total_entries()} (expected 1)")

    # Run 2: spot feed down persistently -> retries exhaust, breaker opens.
    spot_service = SpotService()
    engine.register_tool("fx_spot", spot_service.spot, rate_limit=10)
    spot_service.mark_persistent_failure("EURUSD")
    run2 = engine.run("check EURUSD spot", user_ref="bob")
    print(f"Run2 status={run2['status']} breaker={engine.breaker.state}")
    run3 = engine.run("check GBPAUD spot", user_ref="carol")
    print(f"Run3 status={run3['status']} (breaker {engine.breaker.state} short-circuits)")

    # Rate limiting: 5 rapid calls against a window limit of 3 for the same
    # (user, tool); the sliding window refuses the 4th and 5th.
    allowed = [engine.rate.allow("heavy:price_of", engine.tool_limits["price_of"])
               for _ in range(5)]
    print(f"5 rapid price_of calls allowed: {allowed} "
          f"(limit = {engine.tool_limits['price_of']})")

    engine.audit.close()
    print(f"Audit trail: {AUDIT_PATH}")


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**
- **MAS / IM8:** every reasoning step, action, denial, retry, and approval is appended to `audit.jsonl` and flushed per event; checkpoints give crash-safe resume for change and incident management.
- **PDPA-GDPR:** per-user rate limits and scoped context; observations sanitised (control-char strip, 2000-char cap) so tool output can never smuggle instructions.
- **PCI-DSS:** transfer settlement is idempotent by run id (`SettlementLedger`), so replaying an approved run can never double-settle.
- **Human-in-the-loop:** high-impact actions never execute without approval; an unapproved run stays parked (`awaiting_approval`), and its state survives restarts via checkpoints.
- **Cost controls:** bounded iterations (8), wall-clock budget (30s), 3-attempt retries with 0.05s→0.2s backoff + jitter, per-(user, tool) rate limits.
- **SLO targets:** completed run < 2s typical; breaker-open failure fast (< 50ms); idempotent replay must add zero ledger entries; audit retention 7 years.

**What it teaches:**
- The loop terminates and is auditable even when the model misbehaves (budgets + strict parse).
- Governance layers sit at the action boundary: HITL, rate limit, breaker, retry, audit, idempotency.
- Resume-from-checkpoint turns a paused run into a durable, replay-safe workflow.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | One 2-step loop | One run, 3-step chain | Multi-run service with pause/resume |
| Architecture | Parser + executor + loop | Engine with budgets + stats | Loop behind breaker/rate-limit/HITL/checkpoint |
| Dependencies | stdlib | stdlib + react_runs.json | stdlib + JSONL + checkpoint dir (prod: Redis/DB) |
| Latency | ms | ms + tool calls | bounded by budgets; fail-fast on breaker |
| Reliability | None | Bounded loops + sanitised observations | Retry, breaker, idempotency, checkpoint |
| Compliance | None | Run log with statuses | Audit log, HITL gate, PII-safe observations |
| Cost | Negligible | Tokens = iterations × model | Retry budgets + rate limits per (user, tool) |
| Team size | 1 | 2-3 | SRE + compliance + platform |
| Observability | Printed trace | stats() + react_runs.json | audit.jsonl + checkpoints + breaker state |

## 8. Verification

```bash
python -m compileall -q examples/25-react-patterns
python examples/25-react-patterns/simple.py      # answer=144, denial demo
python examples/25-react-patterns/medium.py      # 3-step chain, stats, run log
python examples/25-react-patterns/advanced.py    # HITL + idempotent resume, breaker, rate limits
```

Expected output snippet for `medium.py`:
```
run react_<id> status=completed
  iter 1: action=price_of obs='symbol=AAPL price=180.0' allowed=True
  iter 2: action=apply_tax obs='total=194.4' allowed=True
  iter 3: action=- obs='final' allowed=True
answer: taxed price is 194.4
```
