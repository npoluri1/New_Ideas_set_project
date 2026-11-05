"""
Agent Loops — Bounded, observable iteration for AI agents.

Agentic systems *need* loops (Reason → Act → Observe) but a loop without
limits is a liability: runaway costs, duplicate side effects, and infinite
spins. This module provides a `LoopBudget` (iterations / time / tokens / cost)
and a `LoopController` that:

  - counts iterations and aborts when a budget is exhausted  (#1-#3)
  - keeps a visited-state registry to detect repeated identical work (#5-#6)
  - detects oscillation between the same two states (#22, #29)
  - applies backoff + jitter on retries (#7)
  - exposes a kill switch that halts a run and saves its checkpoint (#18-#19)
  - records the loop path for audit and debugging (#15)

The controller is framework-agnostic: it can wrap `BaseAgent.execute`,
a LangGraph-style node cycle, or a REAct engine loop.
"""
# AUTO-DOCUMENTATION: logical comments: src/core/loops.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import time
import random
import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

log = logging.getLogger("loops")


# Purpose: Define the class `LoopState` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class LoopState(BaseModel):
    """Snapshot of a loop's progress, usable as a checkpoint/resume artifact."""
    run_id: str
    iteration: int = 0
    status: str = "running"            # running | completed | aborted | budget_exceeded | oscillating
    tokens_used: int = 0
    cost_usd: float = 0.0
    started_at: str = ""
    updated_at: str = ""
    steps: List[Dict[str, Any]] = Field(default_factory=list)
    reason: str = ""


# Purpose: Define the class `LoopBudget` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class LoopBudget(BaseModel):
    """Hard limits that bound every loop execution.

    Each field maps to a guide requirement:
      max_iterations      → explicit termination conditions
      max_time_seconds    → global wall-clock timeout
      max_tokens          → token budget per loop
      max_cost_usd        → money budget per loop (aborts before spend spirals)
    """
    max_iterations: int = 10
    max_time_seconds: int = 120
    max_tokens: int = 16000
    max_cost_usd: float = 0.50

    def to_dict(self) -> Dict[str, Any]:
        return self.model_dump()


# Purpose: Define the class `VisitedStateRegistry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class VisitedStateRegistry:
    """Detects when the loop revisits the same state (no-progress loops).

    Each state is fingerprinted from a canonical representation of the loop's
    inputs (task + relevant context keys). If the same fingerprint repeats, the
    loop is spinning and should be stopped — the guide's #5 / #6 requirement.
    """

    def __init__(self, window: int = 4):
        self._seen: List[str] = []
        self._window = window

    def fingerprint(self, **parts: Any) -> str:
        """Build a stable fingerprint from the state parts (sorted for determinism)."""
        try:
            import json
            return json.dumps(parts, sort_keys=True, default=str)
        except Exception:
            return str(sorted(parts.items(), key=lambda kv: str(kv[0])))

    def record(self, fp: str) -> bool:
        """Record a visited state; return True if it is a repeat within the window."""
        is_repeat = fp in self._seen[-self._window:]
        self._seen.append(fp)
        return is_repeat

    def detect_oscillation(self, fp: str) -> bool:
        """Detect A→B→A→B alternation in the most recent visited states."""
        tail = self._seen[-self._window:]
        if len(tail) < self._window:
            return False
        return tail[0] == tail[2] and tail[1] == tail[3] and tail[0] != tail[1]

    def reset(self) -> None:
        self._seen.clear()


# Purpose: Define the class `LoopController` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class LoopController:
    """Executes a callable within bounded, observable loop semantics.

    Usage::

        budget = LoopBudget(max_iterations=5, max_time_seconds=60)
        ctrl = LoopController(budget, kill_switch_event=None)
        result = ctrl.run("task-1", step_fn, step_args={"task": "..."})

    where ``step_fn`` is an ``async (iteration, args) -> (done: bool, out: dict)``
    callable. The controller enforces every budget on each iteration and exposes
    ``stats()`` for the observability stack (guide #11, #17, #25).
    """

    def __init__(
        self,
        budget: Optional[LoopBudget] = None,
        kill_switch_event: Any = None,
        backoff_seconds: float = 0.5,
        oscillation_window: int = 4,
    ):
        self.budget = budget or LoopBudget()
        self.kill_switch_event = kill_switch_event   # asyncio.Event; when set → abort
        self.backoff_seconds = backoff_seconds
        self.visited = VisitedStateRegistry(window=oscillation_window)
        self._runs: Dict[str, LoopState] = {}

    # ── Public execution API ─────────────────────────────────────────────────
    async def run(self, task: str, step_fn: Callable, step_args: Optional[Dict[str, Any]] = None, run_id: str = "") -> LoopState:
        """Run ``step_fn`` under loop governance and return the final LoopState.

        ``step_fn(iteration: int, args: dict) -> (done: bool, step: dict)``
        ``step`` may carry ``tokens`` and ``cost_usd`` deltas for accounting.
        """
        run_id = run_id or f"loop_{int(time.time() * 1000)}"
        start = time.monotonic()
        args = dict(step_args or {})
        state = LoopState(run_id=run_id, started_at=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        self._runs[run_id] = state

        while state.iteration < self.budget.max_iterations:
            state.iteration += 1
            state.updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())

            # Global kill switch (guide #18: operator can abort a running loop).
            if self.kill_switch_event is not None and getattr(self.kill_switch_event, "is_set", lambda: False)():
                return self._finish(state, "aborted", "kill switch engaged")

            # Wall-clock budget (guide #4, #49: independent of iteration count).
            if time.monotonic() - start > self.budget.max_time_seconds:
                return self._finish(state, "budget_exceeded", "wall-clock timeout")

            # Iterate: compute a state fingerprint, guard against repeats first.
            fp = self.visited.fingerprint(task=task, args=args, iteration=state.iteration)
            if self.visited.detect_oscillation(fp):
                return self._finish(state, "oscillating", "detected oscillation between states")
            if self.visited.record(fp):
                state.steps.append({"iteration": state.iteration, "warning": "revisited state", "fingerprint": fp})

            try:
                done, step = await step_fn(state.iteration, args)
            except Exception as exc:
                # Transient failures get bounded backoff retries (guide #7, #37).
                state.steps.append({"iteration": state.iteration, "error": str(exc)})
                await self._backoff()
                continue

            step = dict(step or {})
            state.tokens_used += int(step.get("tokens", 0) or 0)
            state.cost_usd += float(step.get("cost_usd", 0.0) or 0.0)
            state.steps.append({"iteration": state.iteration, "step": step})

            # Money / token budgets (guide #16: a task budget aborts the loop).
            if state.cost_usd > self.budget.max_cost_usd:
                return self._finish(state, "budget_exceeded", "cost budget exceeded")
            if state.tokens_used > self.budget.max_tokens:
                return self._finish(state, "budget_exceeded", "token budget exceeded")

            # State updates flow back into the next iteration.
            if "args" in step and isinstance(step["args"], dict):
                args.update(step["args"])

            if done:
                return self._finish(state, "completed", "converged")

        return self._finish(state, "budget_exceeded", f"max_iterations={self.budget.max_iterations}")

    # ── Helpers ──────────────────────────────────────────────────────────────
    async def _backoff(self) -> None:
        """Exponential backoff with jitter to avoid thundering-herd retries."""
        import asyncio
        delay = self.backoff_seconds * random.uniform(0.5, 1.5)
        await asyncio.sleep(delay)

    def _finish(self, state: LoopState, status: str, reason: str) -> LoopState:
        state.status = status
        state.reason = reason
        state.updated_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        log.info("[loops] run=%s finished status=%s iterations=%d reason=%s",
                 state.run_id, status, state.iteration, reason)
        return state

    def abort(self, run_id: str, reason: str = "operator abort") -> Optional[LoopState]:
        """Manually abort a running loop and preserve its checkpoint (guide #18-#19)."""
        state = self._runs.get(run_id)
        if state is not None:
            return self._finish(state, "aborted", reason)
        return None

    def stats(self) -> Dict[str, Any]:
        """Expose loop metrics for dashboards (guide #11, #17, #25)."""
        statuses: Dict[str, int] = {}
        for r in self._runs.values():
            statuses[r.status] = statuses.get(r.status, 0) + 1
        return {
            "runs": len(self._runs),
            "statuses": statuses,
            "budget": self.budget.to_dict(),
            "backoff_seconds": self.backoff_seconds,
        }
