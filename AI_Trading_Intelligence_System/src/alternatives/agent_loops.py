"""
agent_loops.py — Five **alternative agentic loops** alongside the ReAct
loop in ``src/agents/base_agent.py``.

Each loop captures a different research / industry pattern:

* **Plan-and-Execute**: decompose once → execute steps in order (Wang+'23)
* **Reflexion**: verbal-self-reflection + memory of failures (Shinn+'23)
* **BabyAGI**: task list → prioritise → re-plan (Nakamura+'23)
* **AutoGPT-loop**: autonomous long-running execution with todo queue
* **ReWOO**: Reason Without Observation — separate plan from tool calls

All loops share a common shape (an ``async def run(task) -> dict`` method)
so callers can swap them in or run an A/B across them.
"""
# AUTO-DOCUMENTATION: logical comments: src/alternatives/agent_loops.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import json                                       # parsing LLM JSON output
import time                                       # latency tracking
import uuid                                       # stable IDs for traces
import logging                                    # structured logger
from collections import deque                     # FIFO task queue (BabyAGI)
from typing import Any, Awaitable, Callable, Dict, List, Optional

log = logging.getLogger("alt.agents")


# ════════════════════════════════════════════════════════════════════════════
# 1. PLAN-AND-EXECUTE
#    Generate the full plan up-front, then stream through it linearly.
#    Pros: fewer LLM calls, cheaper.  Cons: can't adapt mid-flight.
# ════════════════════════════════════════════════════════════════════════════
# Purpose: Define the class `PlanExecuteAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PlanExecuteAgent:
    """Plan-and-Execute agent — decompose once, execute each step.

    This class is **decorative** w.r.t. our existing ``BaseAgent``:
    callers can still register tools and reuse them.
    """

    def __init__(self, llm_caller=None, tools: Optional[Dict[str, Callable]] = None):
        self.llm = llm_caller                               # duck-typed LLM
        self.tools = tools or {}                            # named-tool registry

    async def _plan(self, task: str, tools_desc: str) -> List[Dict[str, Any]]:
        """Single LLM call → ordered list of {step, tool, input}."""
        if not self.llm:                                    # no LLM → single-step plan
            return [{"step": 1, "tool": "final_answer", "tool_input": {"answer": task}}]
        prompt = (
            f"Break the task into 3-6 ordered execution steps. Each step has a tool.\n"
            f"Available tools:\n{tools_desc}\n\n"
            f"Task: {task}\n\n"
            f"Output JSON list: [{{'step':1,'tool':'web_search','tool_input':{{'q':'...'}}}}, ...]\n"
        )
        try:
            raw = await self.llm(prompt)                    # call LLM
            content = raw.get("content", "") if isinstance(raw, dict) else str(raw)
            # try JSON parse; tolerate markdown-wrapped ```json ... ```
            content = content.strip().strip("```json").strip("```").strip()
            plan = json.loads(content)
            return plan if isinstance(plan, list) else [{"step": 1, "tool": "final_answer", "tool_input": {"answer": str(plan)}}]
        except Exception as e:                              # tolerant fallback
            log.warning(f"[PlanExec] plan parse failed: {e}")
            return [{"step": 1, "tool": "final_answer", "tool_input": {"answer": f"Plan failed: {e}"}}]

    async def _execute_step(self, step: Dict[str, Any]) -> Dict[str, Any]:
        """Execute one planned step by dispatching to the registered tool."""
        tool = self.tools.get(step.get("tool"))
        if not callable(tool):                              # unknown tool → record and skip
            return {"step": step.get("step"), "tool": step.get("tool"), "output": f"no_such_tool", "ok": False}
        try:
            if _is_async(tool):
                out = await tool(**step.get("tool_input", {}))
            else:
                out = tool(**step.get("tool_input", {}))
            return {"step": step.get("step"), "tool": step.get("tool"), "output": str(out)[:1500], "ok": True}
        except Exception as e:                              # never let a tool crash the loop
            return {"step": step.get("step"), "tool": step.get("tool"), "output": f"err:{e}", "ok": False}

    async def run(self, task: str, max_steps: int = 8) -> Dict[str, Any]:
        """Top-level entry: plan once, execute each step, accumulate results."""
        t0 = time.time()                                    # start latency counter
        tools_desc = "\n".join(f"- {n}: {getattr(f, '__doc__', '') or 'tool'}" for n, f in self.tools.items())
        plan = (await self._plan(task, tools_desc))[:max_steps]   # bounded plan length
        results: List[Dict[str, Any]] = []
        for step in plan:                                   # sequential execution
            results.append(await self._execute_step(step))
        return {
            "task": task, "plan": plan, "results": results,
            "strategy": "plan_execute",
            "latency_ms": round((time.time() - t0) * 1000, 2),
            "trace_id": f"plan_{uuid.uuid4().hex[:10]}",
        }


# Purpose: Define the function `_is_async` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _is_async(fn: Callable) -> bool:
    """Return True if `fn` is a coroutine function (async def)."""
    import inspect
    return inspect.iscoroutinefunction(fn)


# ════════════════════════════════════════════════════════════════════════════
# 2. REFLEXION
#    On failure, model reflects verbally and remembers the mistake.
#    Shinn et al. 2023 — NeurIPS.
# ════════════════════════════════════════════════════════════════════════════
# Purpose: Define the class `ReflexionAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ReflexionAgent:
    """Reflexion — generate → evaluate → on failure, write a reflection →
    re-attempt with that reflection in context. Bounded retries."""

    def __init__(self, llm_caller=None, max_retries: int = 3):
        self.llm = llm_caller
        self.max_retries = max_retries
        self._memory: List[str] = []                        # short reflection buffer

    async def _attempt(self, task: str, prior_reflections: List[str]) -> str:
        """Make one attempt, conditioned on past reflections."""
        if not self.llm:
            return f"fallback-answer:{task[:80]}"
        prompt = (
            f"Task: {task}\n"
            f"Prior reflections to AVOID repeating:\n"
            + "\n".join(f"- {r}" for r in prior_reflections) +
            "\n\nAnswer concisely:"
        )
        try:
            r = await self.llm(prompt)
            return r.get("content", "") if isinstance(r, dict) else str(r)
        except Exception as e:
            return f"LLM error: {e}"

    async def _reflect(self, task: str, answer: str) -> str:
        """Use the LLM to verbalise a lesson after each attempt (async)."""
        if not self.llm:
            return f"auto-reflect: failed on '{task[:60]}'"
        prompt = (
            f"Task: {task}\nAnswer: {answer}\n\n"
            f"Write ONE sentence about what went wrong, or what could be improved next time:"
        )
        try:
            r = await self.llm(prompt)                      # truly await so memory is updated before run() exits
            content = r.get("content", "") if isinstance(r, dict) else str(r)
            # NOTE: do NOT append to self._memory here — run() owns the
            # append so we never double-store the same reflection.
            return content[:300]
        except Exception as e:
            return f"reflect-error:{e}"

    async def run(self, task: str, evaluator: Optional[Callable[[str], bool]] = None) -> Dict[str, Any]:
        """Run a task with bounded self-reflective retries."""
        t0 = time.time()
        reflections = list(self._memory)                     # start with prior lessons
        for attempt in range(1, self.max_retries + 1):
            answer = await self._attempt(task, reflections)
            ok = evaluator(answer) if callable(evaluator) else True
            # _reflect is async so we await it — ensures self._memory is updated
            # before run() returns, matching the documented contract.
            self._memory.append(await self._reflect(task, answer))
            if ok:
                return {
                    "task": task, "answer": answer, "attempts": attempt,
                    "reflections": reflections[-3:],
                    "strategy": "reflexion_ok",
                    "latency_ms": round((time.time() - t0) * 1000, 2),
                }
        # All retries exhausted — surface best-effort answer
        return {
            "task": task, "answer": self._memory[-1] if self._memory else "",
            "attempts": self.max_retries, "reflections": reflections[-3:],
            "strategy": "reflexion_exhausted",
            "latency_ms": round((time.time() - t0) * 1000, 2),
        }


# ════════════════════════════════════════════════════════════════════════════
# 3. BABYAGI
#    Three controllers: TaskCreation → TaskPrioritisation → Execution.
# ════════════════════════════════════════════════════════════════════════════
# Purpose: Define the class `BabyAGILoop` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class BabyAGILoop:
    """BabyAGI-style autonomous loop with a prioritised task queue."""

    def __init__(self, llm_caller=None, execution_agent: Optional[Callable] = None, max_iterations: int = 5):
        self.llm = llm_caller
        self.execute_task = execution_agent or (lambda t: f"exec:{t}")  # default stub
        self.max_iterations = max_iterations

    async def _create_tasks(self, objective: str, last_result: str) -> List[str]:
        """Ask the LLM for 1-3 new sub-tasks given the latest result."""
        if not self.llm:
            return [f"follow-up:{objective[:40]}"]
        prompt = (
            f"Objective: {objective}\nLast result: {last_result[:500]}\n\n"
            f"List 1-3 next sub-tasks (one per line, no bullets):"
        )
        try:
            r = await self.llm(prompt)
            content = r.get("content", "") if isinstance(r, dict) else str(r)
            return [line.strip("-• ").strip() for line in content.split("\n") if line.strip()][:3]
        except Exception:
            return []

    async def _prioritise(self, objective: str, task_list: deque) -> List[Dict[str, Any]]:
        """Re-rank the task queue (LLM returns ordered id list)."""
        if not self.llm or not task_list:
            return list(task_list)
        ids = [t["id"] for t in task_list]
        prompt = (
            f"Objective: {objective}\nTask IDs: {ids}\n\n"
            f"Reorder by priority (comma-separated ids, most-important first):"
        )
        try:
            r = await self.llm(prompt)
            order = r.get("content", "") if isinstance(r, dict) else str(r)
            parsed = [s.strip() for s in order.split(",") if s.strip() in ids]
            lookup = {t["id"]: t for t in task_list}
            return [lookup[i] for i in parsed if i in lookup]
        except Exception:
            return list(task_list)

    async def run(self, objective: str) -> Dict[str, Any]:
        outer: List[Dict[str, Any]] = []                       # full audit log
        queue: deque = deque([{"id": "t0", "task": objective}])  # initial task
        seen_results: List[str] = []                          # recent results for context
        for it in range(self.max_iterations):
            if not queue:
                break                                          # done if no more tasks
            ordered = await self._prioritise(objective, queue)
            top = ordered[0]                                   # take most-important task
            queue.remove(top)
            # ── Execute ─────────────────────────────────────────────────
            try:
                result = (await self.execute_task(top["task"])) if _is_async(self.execute_task) \
                          else self.execute_task(top["task"])
            except Exception as e:
                result = f"err:{e}"
            seen_results.append(str(result)[:400])
            outer.append({"iter": it, "task": top["task"], "result": str(result)[:400]})
            # ── Spawn new tasks based on latest result ────────────────
            new_tasks = await self._create_tasks(objective, str(result))
            for i, t in enumerate(new_tasks):
                queue.append({"id": f"t{it}_{i}", "task": t})
        return {
            "objective": objective, "iterations": len(outer),
            "results": outer, "completed": not queue,
            "strategy": "babyagi", "trace_id": f"bby_{uuid.uuid4().hex[:10]}",
        }


# ════════════════════════════════════════════════════════════════════════════
# 4. AUTOGPT-STYLE LOOP
#    Long-running autonomous execution with named commands + memory write.
# ════════════════════════════════════════════════════════════════════════════
# Purpose: Define the class `AutoGPTLoopAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AutoGPTLoopAgent:
    """AutoGPT-style autonomous loop.

    Loop: goal → next_command → execute → store_result → repeat.
    Commands are typed (search, write, think, finish) so the executable
    surface is explicit and auditable.
    """

    COMMANDS = ("search", "write", "think", "finish")        # whitelisted commands

    def __init__(self, llm_caller=None, tools: Optional[Dict[str, Callable]] = None, max_iters: int = 6):
        self.llm = llm_caller
        self.tools = tools or {}
        self.max_iters = max_iters
        self._results: List[str] = []                        # in-session memory

    async def _next_command(self, goal: str, memory: List[str]) -> Dict[str, Any]:
        """Ask the LLM which command to fire next (typed)."""
        if not self.llm:
            return {"cmd": "finish", "arg": "no-llm"}
        prompt = (
            f"Goal: {goal}\nRecent memory:\n" + "\n".join(memory[-5:]) +
            "\n\nChoose the next COMMAND and its ARG. Output JSON like "
            '{"cmd":"search","arg":"AAPL news"} or {"cmd":"finish","arg":"summary"}'
        )
        try:
            r = await self.llm(prompt)
            content = r.get("content", "") if isinstance(r, dict) else str(r)
            content = content.strip().strip("```json").strip("```").strip()
            data = json.loads(content)
            if data.get("cmd") not in self.COMMANDS:         # guard: only allow whitelisted
                data = {"cmd": "think", "arg": "unknown-command"}
            return data
        except Exception:
            return {"cmd": "think", "arg": "command-parse-failed"}

    async def _dispatch(self, cmd: str, arg: str) -> str:
        """Route a typed command to its handler + tool (if any)."""
        if cmd == "search":
            tool = self.tools.get("web_search", lambda q="": f"[mock-search]{q}")
            return tool(arg) if not _is_async(tool) else await tool(arg)
        if cmd == "write":
            self._results.append(arg)                        # store result in memory
            return f"wrote:{arg[:80]}"
        if cmd == "think":
            return f"thought:{arg[:200]}"                   # pure reasoning step (no side effect)
        if cmd == "finish":
            return f"finish:{arg[:200]}"
        return "unknown-cmd"

    async def run(self, goal: str) -> Dict[str, Any]:
        memory: List[str] = []
        trace: List[Dict[str, Any]] = []
        for i in range(self.max_iters):
            cmd = await self._next_command(goal, memory)
            out = await self._dispatch(cmd["cmd"], cmd.get("arg", ""))
            memory.append(f"{cmd['cmd']} -> {out[:120]}")
            trace.append({"iter": i, **cmd, "output": out[:300]})
            if cmd["cmd"] == "finish":
                break
        return {"goal": goal, "iterations": len(trace), "trace": trace,
                "memory": memory, "strategy": "autogpt_loop"}


# ════════════════════════════════════════════════════════════════════════════
# 5. ReWOO (Reasoning Without Observation)
#    Separate PLAN from OBSERVATION: generates a full plan of (thought, tool,
#    arg) up front, then executes the tool calls in parallel batches.
# ════════════════════════════════════════════════════════════════════════════
# Purpose: Define the class `ReWOOAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ReWOOAgent:
    """ReWOO agent — decouples planning from execution to minimise LLM calls.

    Phase 1 — single LLM call produces a full plan with `E#` placeholders.
    Phase 2 — execute tools in parallel via asyncio.gather.
    Phase 3 — LLM call to assemble the final answer from all observations.
    """

    def __init__(self, llm_caller=None, tools: Optional[Dict[str, Callable]] = None):
        self.llm = llm_caller
        self.tools = tools or {}
        import asyncio as _aio
        self._aio = _aio                                # alias for gather usage

    async def _plan(self, task: str) -> List[Dict[str, str]]:
        """Phase 1 — produce a list of (Plan, Tool, #E) steps."""
        if not self.llm:
            return [{"plan": "answer", "tool": "final", "arg": task}]
        prompt = (
            f"Task: {task}\n"
            f"For each step, output JSON with keys 'plan','tool','arg'. "
            f"Use '#E1','#E2' to refer to prior tool outputs."
        )
        try:
            r = await self.llm(prompt)
            content = r.get("content", "") if isinstance(r, dict) else str(r)
            content = content.strip().strip("```json").strip("```").strip()
            steps = json.loads(content)
            return steps if isinstance(steps, list) else []
        except Exception as e:
            log.warning(f"[ReWOO] plan failed: {e}")
            return []

    async def _execute_step(self, step: Dict[str, str], evidence: Dict[str, str]) -> str:
        """Execute one step; substitute '#E#' placeholders with evidence."""
        tool = self.tools.get(step.get("tool"))
        arg = step.get("arg", "")
        for k, v in evidence.items():                   # 1-pass substitution of placeholders
            arg = arg.replace(k, v)
        if not callable(tool):                          # unknown tool → record and skip
            return f"[no-tool:{step.get('tool')}]"
        try:
            return str(await tool(arg)) if _is_async(tool) else str(tool(arg))
        except Exception as e:
            return f"[err:{e}]"

    async def run(self, task: str) -> Dict[str, Any]:
        plan = await self._plan(task)                   # Phase 1
        evidence: Dict[str, str] = {}                   # #E1 → "..." mapping
        for i, step in enumerate(plan):
            out = await self._execute_step(step, evidence)
            evidence[f"#E{i}"] = out[:500]              # store for later steps
        # Phase 3 — assemble final answer
        if not self.llm:
            answer = " | ".join(evidence.values())
        else:
            prompt = f"Task: {task}\nPlan:\n{plan}\nEvidence:\n{evidence}\n\nFinal answer:"
            try:
                r = await self.llm(prompt)
                answer = r.get("content", "") if isinstance(r, dict) else str(r)
            except Exception:
                answer = " | ".join(evidence.values())
        return {"task": task, "plan": plan, "evidence": evidence,
                "answer": answer, "strategy": "rewoo"}
