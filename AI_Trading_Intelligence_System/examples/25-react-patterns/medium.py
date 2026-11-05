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
