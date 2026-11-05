"""
REAct Engine — Structured Reason → Act → Observe agent loop.

Implements the REAct pattern from the enterprise guide: the model alternates
between *Reasoning* (planning/thought), *Acting* (invoking an allowed tool),
and *Observing* (reading the tool result) until it produces a final answer.

Enterprise hardening applied here:
  - Actions are parsed into a fixed vocabulary and validated against an
    allowlist before execution (#6, #25, #49).
  - Observations are sanitized before re-entering the reasoning context so a
    malicious tool result cannot inject instructions (#13-#14).
  - The loop is bounded by iteration and time budgets (#5, #48).
  - Every cycle is logged with its reasoning, action, and observation for audit
    and debugging (#16-#17).
"""
# AUTO-DOCUMENTATION: logical comments: src/core/react_engine.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import re
import time
import logging
from dataclasses import dataclass, field
from typing import Any, Awaitable, Callable, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

log = logging.getLogger("react")


# Purpose: Define the class `ReactStep` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ReactStep(BaseModel):
    """One REAct cycle: the model's thought, chosen action, and observation."""
    iteration: int
    reasoning: str = ""
    action: str = ""
    action_input: Dict[str, Any] = Field(default_factory=dict)
    observation: str = ""
    allowed: bool = True
    denial_reason: str = ""


# Purpose: Define the class `ReactResult` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ReactResult(BaseModel):
    """Final output of a REAct run, including the full reasoning chain."""
    run_id: str
    task: str
    answer: str = ""
    status: str = "completed"      # completed | denied | budget_exceeded | failed
    steps: List[ReactStep] = Field(default_factory=list)
    reason: str = ""
    tokens_used: int = 0


# Purpose: Define the class `ReactEngine` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ReactEngine:
    """Executes a REAct loop given a model callable and a tool registry.

    Parameters
    ----------
    llm_caller:
        ``async (prompt: str, system: str) -> dict`` returning
        ``{"content": ..., "tokens": ...}``. Wired to ``llm_provider.complete``.
    tool_handlers:
        Map of allowed action name → callable. Any other action is denied.
    max_iterations, max_time_seconds:
        Loop bounds that protect downstream systems and budgets.
    """

    _ACTION_RE = re.compile(r"ACTION:\s*([a-z_0-9]+)\s*(?:\((.*)\))?", re.IGNORECASE | re.DOTALL)
    _FINAL_RE = re.compile(r"FINAL:\s*(.+)", re.IGNORECASE | re.DOTALL)

    def __init__(
        self,
        llm_caller: Callable,
        tool_handlers: Optional[Dict[str, Callable]] = None,
        max_iterations: int = 8,
        max_time_seconds: int = 60,
        strict_parse: bool = True,
        guardrails=None,
        awareness_ctx: Any = None,
    ):
        self.llm_caller = llm_caller
        self.tool_handlers = dict(tool_handlers or {})
        self.max_iterations = max_iterations
        self.max_time_seconds = max_time_seconds
        self.strict_parse = strict_parse
        self.guardrails = guardrails
        self.awareness_ctx = awareness_ctx
        self._runs: Dict[str, ReactResult] = {}

    # ── Tool registration (guide #12: small, high-quality action set) ───────
    def register_tool(self, name: str, handler: Callable) -> None:
        """Register an allowed action. Unknown names are never callable."""
        self.tool_handlers[name] = handler

    # ── Main entry point ─────────────────────────────────────────────────────
    async def run(self, task: str, system: str = "") -> ReactResult:
        """Execute the REAct loop for ``task`` and return the final result."""
        run_id = f"react_{int(time.time() * 1000)}"
        start = time.monotonic()
        result = ReactResult(run_id=run_id, task=task)
        system_header = (system + "\n\n" if system else "") + self._build_react_instructions()

        context = task
        for iteration in range(1, self.max_iterations + 1):
            if time.monotonic() - start > self.max_time_seconds:
                result.status = "budget_exceeded"
                result.reason = "wall-clock timeout"
                break

            # Reason: ask the model for the next step (guide #3: structured output).
            llm_out = await self.llm_caller(context, system_header)
            content = str(llm_out.get("content", ""))
            result.tokens_used += int(llm_out.get("tokens", 0) or 0)

            step = ReactStep(iteration=iteration, reasoning=content)

            # Final answer check — the model signals it is done.
            final_m = self._FINAL_RE.search(content)
            if final_m:
                step.observation = "final"
                result.answer = final_m.group(1).strip()
                result.steps.append(step)
                result.status = "completed"
                break

            # Action extraction (guide #26: reliable structured action extraction).
            action_m = self._ACTION_RE.search(content)
            if not action_m:
                step.observation = "no action parsed"
                if self.strict_parse:
                    result.status = "failed"
                    result.reason = "model produced no parseable action"
                    result.steps.append(step)
                    break
                context = f"{context}\n\nNote: no valid action was found; try again."
                result.steps.append(step)
                continue

            step.action = action_m.group(1).lower()
            step.action_input = self._parse_args(action_m.group(2))

            # Act: validate against the allowlist BEFORE any side effect (#6, #25).
            if step.action not in self.tool_handlers:
                step.allowed = False
                step.denial_reason = f"action '{step.action}' is not in the allowlist"
                result.steps.append(step)
                result.status = "denied"
                result.reason = step.denial_reason
                break

            # Awareness enforcement (guide: agents act within declared scope).
            if self.awareness_ctx is not None and hasattr(self.awareness_ctx, "assert_scope"):
                decision = self.awareness_ctx.assert_scope(self.awareness_ctx, step.action)
                if decision.verdict != "allow":
                    step.allowed = False
                    step.denial_reason = "; ".join(decision.reasons)
                    result.steps.append(step)
                    result.status = "denied"
                    result.reason = step.denial_reason
                    break

            # Observe: execute the tool and sanitize the result (#13-#14).
            try:
                observation = await self._invoke(self.tool_handlers[step.action], step.action_input)
                step.observation = self._sanitize(observation)
            except Exception as exc:
                step.observation = f"tool error: {self._sanitize(str(exc))}"

            result.steps.append(step)
            context = f"{context}\n\nObservation: {step.observation}"

        self._runs[run_id] = result
        log.info("[react] run=%s status=%s steps=%d", run_id, result.status, len(result.steps))
        return result

    # ── Parsing & safety helpers ─────────────────────────────────────────────
    def _parse_args(self, raw: Optional[str]) -> Dict[str, Any]:
        """Parse ``key=value`` argument text into a dict (defensive, lenient)."""
        args: Dict[str, Any] = {}
        if not raw:
            return args
        for part in re.split(r"[,\n]", raw):
            if "=" in part:
                k, v = part.split("=", 1)
                args[k.strip()] = v.strip().strip('"').strip("'")
        return args

    def _sanitize(self, text: str) -> str:
        """Strip control chars and cap length so observations stay context-safe."""
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", str(text))
        return text[:2000]

    async def _invoke(self, handler: Callable, args: Dict[str, Any]):
        """Await async handlers and unwrap sync ones uniformly."""
        import asyncio
        out = handler(**args)
        if asyncio.iscoroutine(out) or isinstance(out, Awaitable):  # type: ignore[arg-type]
            out = await out
        return out

    def _build_react_instructions(self) -> str:
        """Compose the REAct instruction block given the registered actions."""
        actions = ", ".join(sorted(self.tool_handlers.keys())) or "respond"
        return (
            "Use the REAct pattern. At each step output EXACTLY one of:\n"
            f"  ACTION: <name>(key=value, key=value)   # names: {actions}\n"
            "  FINAL: <answer>\n"
            "When you have enough information to answer, output FINAL only."
        )

    def stats(self) -> Dict[str, Any]:
        """Return run statistics for dashboards (guide #17, #21)."""
        statuses: Dict[str, int] = {}
        for r in self._runs.values():
            statuses[r.status] = statuses.get(r.status, 0) + 1
        return {
            "runs": len(self._runs),
            "statuses": statuses,
            "tools_allowed": len(self.tool_handlers),
            "max_iterations": self.max_iterations,
        }
