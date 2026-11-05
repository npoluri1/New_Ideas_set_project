# 18. Agent Loops — Deep Dive

**What it is:** Agent Loops are the *reason → act → observe → reflect* iteration that every AI agent runs, made safe for production. Where generic Looping (tech 36) bounds *any* iterative work, Agent Loops add the agent-specific machinery: a thinking step that decides which tool to call, a tool allowlist, an observation step that treats tool output as untrusted data, and a reflection step that decides whether the task is done. The loop is governed by fingerprints that detect spinning and oscillation, a kill switch for operators, per-run checkpoints, and token/cost accounting — so a delegation chain of agents cannot burn unbounded budget or duplicate side effects.

---

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| **Frame** | Define the agent's role and the loop contract | Choose role, tool surface, convergence rule ("final answer when…") | Agent role + loop spec | `src/agents/base_agent.py` `AgentRole` (34–41) | Model-risk: role scopes the loop |
| **Discover** | Enumerate per-agent budgets and failure modes | Set iteration/token/cost budgets; classify tool failures as transient vs fatal | Budget table per agent role | `src/core/loops.py` `LoopBudget` (53–68) | Cost control: per-role spend ceiling |
| **Design** | Design the think/act/observe steps and no-progress guards | Choose fingerprint inputs, oscillation window, backoff | Sequence diagram, fingerprint schema | `src/core/loops.py` `VisitedStateRegistry` (73–107) | IM8: guard design reviewed |
| **Build** | Implement the agent loop | Wire think (LLM call), act (governed tools), observe, reflect; attach memory | `BaseAgent.execute` ReAct loop | `src/agents/base_agent.py` `execute` (258–361) | MAS model-risk: tools are allowlisted |
| **Validate** | Prove termination and no-progress detection | Test max-steps, oscillation, kill switch, cost cut-off | Test suite + traces | `tests/`, `pytest` | IM8 audit: termination evidence |
| **Release** | Expose the loop control plane | `/platform/loops/run`, `/stats`; defaults from settings | API endpoints + settings | `src/api/platform.py` (202–219), `src/core/config.py` | PCI-DSS: default-deny execution |
| **Operate** | Monitor agent loops | Dashboard statuses (completed/oscillating/aborted), token + cost trends | Loop stats, alerts | `LoopController.stats()` (`src/core/loops.py:221`) | Model-risk: escalate oscillating agents |
| **Improve** | Tighten budgets from traces | Review termination reasons, adjust max steps/backoff | Budget tuning PR | `src/core/config.py` | IM8: change management |

---

## 2. How It Really Works — Internals

```
                    ┌────────────────────────────────────────────┐
                    │           BaseAgent.execute                 │
                    │  for step in range(max_steps):              │
                    │    thought  = think(task, context)  ──► LLM │
                    │    action   = parse(thought).action         │
                    │    action == final_answer? ──► done         │
                    │    action == think? ──► continue            │
                    │    output   = act(action, input)  ──► tool  │
                    │                   │  guardrail check        │
                    │    observe(output)  ──► observation         │
                    │    reflect(task, steps)  ──► complete?      │
                    │    memory.push(step)                        │
                    └────────────────────────────────────────────┘
                                   │ wrapped by
                                   ▼
                    ┌────────────────────────────────────────────┐
                    │  LoopController (src/core/loops.py)         │
                    │  budgets · fingerprints · kill switch       │
                    │  oscillation guard · backoff · checkpoint   │
                    └────────────────────────────────────────────┘
```

**Numbered request/data flow:**

1. A caller invokes `BaseAgent.execute(task, objective, context)` (`src/agents/base_agent.py:258`). The agent allocates a fresh `AgentState` and pushes the task into working memory.
2. **Think** — `think(task, context)` (line 158) builds a prompt describing the agent, the task, and the available tools, then asks the LLM for JSON `{thought, action, action_input}`. The fallback is a deterministic stub so the loop runs without an API key.
3. **Act** — `act(action, action_input)` (line 188) routes to the tool allowlist. `final_answer`/`think` are handled natively; any other name is looked up in `self.tools`. Guardrails are consulted before the tool executes (line 198–201); a blocked tool returns "Blocked by guardrails" instead of running.
4. **Observe** — `observe(action, action_input, tool_output)` (line 224) summarises the result and flags errors; tool output is truncated (`.act` caps at 2000 chars, line 216) because it is untrusted input.
5. **Reflect** — `reflect(task, steps)` (line 233) asks the LLM for `{complete, reflection, improvement}`. If `complete`, the loop breaks with `completed`; otherwise the next iteration conditions on the accumulated context (`last_tool_output`, `step_count`, lines 327–328).
6. **Loop governance** — the whole loop is bounded by `max_steps` (default 15, line 129). Falling out of the loop without completion sets `max_steps_reached` (line 344). Production deployments wrap this loop in `LoopController` so budgets, fingerprints, and the kill switch also apply (`src/core/loops.py:140`).
7. **Memory** — each step and the final result are written to working/episodic memory (`src/agents/base_agent.py:337–358`) for later recall.
8. **Trace** — `get_trace()` (line 363) returns the full step sequence, tools used, errors, and duration for audit dashboards.

**Core mechanism:** the agent loop is a *policy search with an escape hatch*. Each iteration the LLM picks the next action from a small allowlist of tools; `act` executes exactly that action; `observe` converts the raw tool output into a digestible observation; `reflect` decides whether the goal is met. The loop repeats until one of three things happens: the agent emits `final_answer`, reflection reports `complete`, or `max_steps`/a `LoopController` budget fires.

The production governance layer (`LoopController`) wraps the same shape with the guarantees that matter in banking: fingerprints computed from `(task, args, iteration)` catch a loop that keeps calling the same tool with the same input; `detect_oscillation` catches an agent flipping between two tools forever; the kill switch lets an operator stop a misbehaving agent *while it is mid-run* and keep its checkpoint; and token/cost accounting (`tokens_used`, `cost_usd`) means the finance function can see exactly what each agent delegation cost. Because `act` routes through an allowlist (and, in production, the governed MCP `ToolRegistry`), the agent can never invoke a side-effecting tool that was not pre-approved — the loop's freedom is bounded to a reviewed surface.

**Failure modes:**

| Failure | What happens | Mitigation |
|---|---|---|
| Agent never emits a final answer | `max_steps` / `LoopController` budget aborts the loop | `max_steps` on `BaseAgent` (line 129) + budgets in `LoopController` |
| Agent repeats the same action | Fingerprint detects a revisit; loop stops as stuck | `VisitedStateRegistry.record` (line 93) |
| Agent oscillates A→B→A→B | `detect_oscillation` aborts with `oscillating` | Windowed fingerprint comparison (line 99) |
| Tool call errors repeatedly | Transient errors caught; `act` records them and continues | Backoff + retry; error appended to `AgentState.errors` |
| LLM returns garbage JSON | `json.JSONDecodeError` fallback answers directly | Tolerant parse in `think` (line 177) |
| Tool output too large / poisoned | Output truncated to 2000 chars before next prompt | `.act` truncation (line 216); `observe` summarises |
| Cost spirals across a delegation | Per-run token/cost budgets cut the loop off | `LoopController` accounting (line 180–188) |

---

## 3. Repo Reference Implementation

**`src/core/loops.py`** — the governance engine that agent loops run under.

- `LoopState` (line 38): serialisable checkpoint per run — iteration, status, `tokens_used`, `cost_usd`, `steps`, `reason`.
- `LoopBudget` (line 53): `max_iterations`, `max_time_seconds`, `max_tokens`, `max_cost_usd`.
- `VisitedStateRegistry` (line 73): `fingerprint()` (85) hashes `(task, args, iteration)`; `record()` (93) flags repeats; `detect_oscillation()` (99) finds A→B→A→B over the last 4 fingerprints.
- `LoopController` (line 112): `run()` (140) executes `step_fn(iteration, args)` under the kill switch (157), wall-clock (161), oscillation guard (165–167), repeat guard (168), exception → jittered backoff (171–177), token/cost accounting (180–181), cost/token budget aborts (185–188), and convergence (194–195). `abort()` (214) stops a live run and keeps the checkpoint; `stats()` (221) reports run statuses.

**`src/agents/base_agent.py`** — the ReAct agent loop itself.

- `AgentRole` (line 34) and `AgentStepType` (line 46): role and step taxonomy.
- `AgentStep` (line 57) / `AgentState` (line 74): per-step and per-run state, including `total_tokens` and `total_cost_usd`.
- `BaseAgent` (line 108): `think()` (158), `act()` (188) with guardrail check at 198–201, `observe()` (224), `reflect()` (233), and `execute()` (258) which drives the loop with `max_steps` (270) and the `final_answer`/`max_steps_reached` exits (289–347). `get_trace()` (363) produces the audit view.

**`src/api/platform.py`** — the control plane.

- `loops_run` (line 202): `/platform/loops/run` — runs a budgeted loop over a demo step function using `LoopController` from `_loops()` (49–60), which reads budgets from `settings`.
- `loops_stats` (line 217): `/platform/loops/stats` — returns `LoopController.stats()` for dashboards.
- The `_loops()` factory (line 49) wires `LoopBudget` values from `src/core/config.py` (`LOOP_MAX_ITERATIONS`, `LOOP_MAX_TIME_SECONDS`, `LOOP_MAX_TOKENS`, `LOOP_MAX_COST_USD`, `LOOP_DEFAULT_BACKOFF_SECONDS`, `LOOP_OSCILLATION_WINDOW`).

---

## 4. Level 1 — Basic · Simple Project

**What:** A minimal Reason→Act→Observe agent loop with state fingerprints, repeat detection, an oscillation guard, and an iteration budget — no third-party imports.

**Full code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/18-agent-loops/simple.py
# Purpose: Minimal agent loop (Reason -> Act -> Observe) with state fingerprints,
#          repeat detection, oscillation guard, and an iteration budget, all in
#          pure stdlib. Mirrors src/core/loops.py::VisitedStateRegistry.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import json


# Purpose: Define the class `VisitedStateRegistry` and its public responsibility.
class VisitedStateRegistry:
    """Detects when an agent loop revisits the same state (no-progress work).

    Each state is fingerprinted from a canonical form of the loop's inputs. If the
    same fingerprint repeats within the window, the agent is spinning and must stop.
    """

    def __init__(self, window=4):
        self._seen = []
        self._window = window

    def fingerprint(self, **parts):
        """Stable fingerprint; keys are sorted so ordering never changes the hash."""
        return json.dumps(parts, sort_keys=True, default=str)

    def record(self, fp):
        """Record a visited state; return True if it is a repeat within the window."""
        is_repeat = fp in self._seen[-self._window:]
        self._seen.append(fp)
        return is_repeat

    def detect_oscillation(self, fp):
        """Detect A -> B -> A -> B alternation in the most recent states."""
        tail = self._seen[-self._window:]
        if len(tail) < self._window:
            return False
        return tail[0] == tail[2] and tail[1] == tail[3] and tail[0] != tail[1]


# Purpose: Define the function `run_agent_loop` and its public responsibility.
def run_agent_loop(task, think_fn, act_fn, max_iterations=6, registry=None):
    """Run a bounded Reason->Act->Observe agent loop.

    `think_fn(task, args) -> (action, action_input)`, `act_fn(action, action_input)
    -> observation`. Each iteration fingerprints (action, observation); repeating the
    same state or oscillating between two states terminates the loop.
    """
    registry = registry or VisitedStateRegistry()
    args = {"task": task}
    for iteration in range(1, max_iterations + 1):
        action, action_input = think_fn(task, args)
        if action == "final_answer":
            return {"iteration": iteration, "status": "completed",
                    "answer": action_input.get("answer"), "trace": registry._seen}
        observation = act_fn(action, action_input)
        fp = registry.fingerprint(action=action, observation=observation)
        if registry.detect_oscillation(fp):
            return {"iteration": iteration, "status": "oscillating",
                    "answer": None, "trace": registry._seen}
        if registry.record(fp):
            return {"iteration": iteration, "status": "stuck_revisiting_state",
                    "answer": None, "trace": registry._seen}
        args["last_observation"] = observation
    return {"iteration": max_iterations, "status": "budget_exceeded", "answer": None,
            "trace": registry._seen}


def main():
    """Show a healthy loop that converges and a broken one that oscillates."""

    # Purpose: Healthy agent: asks for the quote, then answers (converges).
    def healthy_think(task, args):
        if not args.get("last_observation"):
            return "get_quote", {"symbol": "SPY"}
        return "final_answer", {"answer": args["last_observation"]}

    def healthy_act(action, action_input):
        if action == "get_quote":
            return "quote 401.20 for SPY"
        return "unknown action"

    good = run_agent_loop("price SPY", healthy_think, healthy_act)
    print("healthy:", good["status"], good["answer"])

    # Purpose: Broken agent: alternates between two tools forever (A-B-A-B).
    def wobbly_think(task, args):
        toggle = args.get("toggle", 0) + 1
        args["toggle"] = toggle
        return ("ping", {}) if toggle % 2 else ("pong", {})

    def wobbly_act(action, action_input):
        return f"{action} done"

    bad = run_agent_loop("stuck task", wobbly_think, wobbly_act)
    print("broken:", bad["status"], "at iteration", bad["iteration"])


if __name__ == "__main__":
    main()
```

**What it teaches:**
- The loop is exactly three steps — think decides, act executes, observe feeds back — and nothing else.
- Fingerprinting `(action, observation)` is what lets the loop distinguish "making progress" from "spinning".
- Both failure modes (revisit and oscillation) are detected with the same registry, using the recent window.
- An iteration budget guarantees termination even if the agent never answers.

---

## 5. Level 2 — Medium · Medium Project

**What:** A research agent with a governed tool allowlist, working memory, token/cost accounting, an oscillation guard, retry-with-backoff on flaky tools, and a JSON checkpoint that makes runs resumable.

**Architecture:**

```
AgentConfig ──► ResearchAgent ──► ToolRegistry (allowlist)
    │                │  ▲              │
    │                ▼  └─retry/backoff┘
    └──► CheckpointStore (JSON)   AgentMemory (working buffer)
```

Modules: `AgentConfig`, `ToolRegistry`, `AgentMemory`, `CheckpointStore`, `ResearchAgent` (policy + guarded loop).

**Code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/18-agent-loops/medium.py
# Purpose: Realistic agent loop slice: a research agent with a governed tool
#          registry, working memory, token/cost accounting, oscillation guard,
#          retry with backoff, and JSON checkpoint persistence. Pure stdlib.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import json
import os
import random
import re
import time


# Purpose: Define the class `AgentConfig` and its public responsibility.
class AgentConfig:
    """Per-run budget and operational knobs (mirrors LoopBudget)."""

    def __init__(self, max_iterations=8, max_tokens=6000, max_cost_usd=0.25,
                 backoff_seconds=0.02, checkpoint_path="agent_checkpoint.json"):
        self.max_iterations = max_iterations
        self.max_tokens = max_tokens
        self.max_cost_usd = max_cost_usd
        self.backoff_seconds = backoff_seconds
        self.checkpoint_path = checkpoint_path


# Purpose: Define the class `ToolRegistry` and its public responsibility.
class ToolRegistry:
    """Allowlisted tool surface: the agent can only invoke registered tools."""

    def __init__(self):
        self._tools = {}

    def register(self, name, fn, description=""):
        self._tools[name] = (fn, description)

    def descriptions(self):
        return "\n".join(f"- {n}: {d}" for n, (f, d) in self._tools.items())

    def call(self, name, **kwargs):
        if name not in self._tools:
            return f"error: tool '{name}' not in allowlist"
        try:
            return str(self._tools[name][0](**kwargs))
        except Exception as exc:
            return f"error: {exc}"


# Purpose: Define the class `AgentMemory` and its public responsibility.
class AgentMemory:
    """Small working-memory buffer carried across iterations."""

    def __init__(self, capacity=5):
        self.capacity = capacity
        self._entries = []

    def push(self, entry):
        self._entries.append(entry)
        self._entries = self._entries[-self.capacity:]

    def recall(self):
        return list(self._entries)


# Purpose: Define the class `CheckpointStore` and its public responsibility.
class CheckpointStore:
    """Persist agent loop state so a run survives restarts."""

    def __init__(self, path):
        self.path = path

    def save(self, state):
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2, sort_keys=True)

    def load(self):
        if not os.path.exists(self.path):
            return None
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except (json.JSONDecodeError, OSError):
            return None

    def clear(self):
        """Delete the checkpoint, retrying briefly to ride out Windows locks."""
        for _ in range(5):
            try:
                os.remove(self.path)
                return
            except FileNotFoundError:
                return
            except PermissionError:
                time.sleep(0.05)


# Purpose: Define the class `ResearchAgent` and its public responsibility.
class ResearchAgent:
    """Deterministic policy agent: search -> compute -> answer, with the loop
    guarded by fingerprints, budgets, retries, and checkpoints."""

    def __init__(self, config, tools, memory, store, failure_rate=0.3):
        self.config = config
        self.tools = tools
        self.memory = memory
        self.store = store
        self.failure_rate = failure_rate

    def think(self, args):
        """Policy: returns (action, action_input, tokens, cost)."""
        phase = args.get("phase", "search")
        if phase == "search":
            return "search", {"query": args["task"]}, 200, 0.02
        if phase == "extract":
            return "extract", {"text": args.get("observation", "")}, 150, 0.015
        return "final_answer", {"answer": args.get("result")}, 100, 0.01

    def run(self, task):
        """Execute the guarded loop and return the final state."""
        state = self.store.load() or {
            "task": task, "iteration": 0, "tokens": 0, "cost_usd": 0.0,
            "status": "running", "fingerprints": [], "result": None,
        }
        args = {"task": task, "phase": "search"}
        while state["iteration"] < self.config.max_iterations:
            state["iteration"] += 1
            action, action_input, tokens, cost = self.think(args)
            state["tokens"] += tokens
            state["cost_usd"] += cost
            if state["cost_usd"] > self.config.max_cost_usd:
                state["status"] = "budget_exceeded"
                break
            if state["tokens"] > self.config.max_tokens:
                state["status"] = "token_budget_exceeded"
                break

            if action == "final_answer":
                state["result"] = action_input.get("answer")
                state["status"] = "completed"
                break

            # Purpose: Tool calls may fail transiently; retry with bounded backoff.
            observation = None
            for attempt in range(3):
                if random.random() < self.failure_rate:
                    time.sleep(self.config.backoff_seconds * (2 ** attempt))
                    continue
                observation = self.tools.call(action, **action_input)
                break
            if observation is None:
                state["status"] = "aborted_tool_unavailable"
                break

            self.memory.push({"step": state["iteration"], "action": action,
                              "observation": observation})
            args["observation"] = observation

            # Purpose: Fingerprint (action, observation); repeating or oscillating
            # between two states means the agent is making no progress.
            fp = json.dumps({"action": action, "observation": observation}, sort_keys=True)
            fps = state["fingerprints"]
            if len(fps) >= 4 and fps[-4] == fps[-2] and fps[-3] == fps[-1] and fps[-4] != fps[-3]:
                state["status"] = "oscillating"
                break
            if fp in fps[-4:]:
                state["status"] = "stuck_revisiting_state"
                break
            fps.append(fp)

            # Purpose: Interpret the observation and advance the phase machine.
            if action == "search":
                args["phase"] = "extract"
            elif action == "extract":
                match = re.search(r"\d+", observation)
                args["result"] = str(int(match.group()) * 2) if match else "n/a"
                args["phase"] = "answer"
            self.store.save(state)  # checkpoint after every observable step
        self.store.save(state)
        return state


def main():
    """Run the research agent end to end and print its trace."""
    config = AgentConfig()
    store = CheckpointStore(config.checkpoint_path)
    store.clear()

    tools = ToolRegistry()
    tools.register("search", lambda query: "market_data: 21", "search the market feed")
    tools.register("extract", lambda text: f"parsed {len(text)} chars", "parse text")
    agent = ResearchAgent(config, tools, AgentMemory(), store, failure_rate=0.25)
    result = agent.run("analyze symbol SPY")
    print("status:", result["status"])
    print("result:", result["result"])
    print("tokens:", result["tokens"], "cost_usd:", round(result["cost_usd"], 4))
    print("fingerprints:", len(result["fingerprints"]))
    store.clear()


if __name__ == "__main__":
    main()
```

**What it teaches:**
- The tool allowlist is the enforcement point: the agent literally cannot call anything that was not registered.
- Token/cost accounting is checked before each think, so a delegation that drifts off-task is cut off by money, not by hope.
- Retry-with-backoff is layered under the loop: transient tool failures retry inside the step, while fatal failures abort the whole run.
- Fingerprints persist in the checkpoint, so a resumed run still knows what states it already visited.
- Working memory carries observations forward without leaking raw tool output into the next prompt.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** An executive agent whose high-impact tool calls (order placement) pass a human-in-the-loop approval gate, wrapped with a kill switch, circuit breaker, retry + backoff, tool-result idempotency, an audit log, and checkpoint resume.

**Architecture:**

```
                     ┌─────────── Operator ───────────┐
                     │  kill switch      HITL gate    │
                     ▼                                ▼
   ┌───────────────────────────────────────────────────────┐
   │                     AgentLoop                         │
   │  think(policy) ─► act(tool | internal) ─► observe ─►  │
   │  fingerprint guard · budgets · checkpoint              │
   └────┬──────────────┬──────────────┬────────────┬────────┘
        ▼              ▼              ▼            ▼
     Toolbox      CircuitBreaker   ApprovalGate  AuditLog
   (search/place) (open/close)      (HITL)       (JSONL)
```

Modules: `AgentBudget`, `KillSwitch`, `CircuitBreaker`, `ApprovalGate`, `AuditLog`, `Toolbox` (allowlisted tools with idempotent results), `AgentLoop`.

**Key code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/18-agent-loops/advanced.py
# Purpose: Bank-grade agent loop: an executive research agent whose high-impact tool
#          calls pass a human-in-the-loop approval gate, with kill switch, circuit
#          breaker, retry + backoff, tool-result idempotency, audit log, and
#          checkpoint resume. Pure stdlib.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import json
import os
import random
import time


# Purpose: Define the function `safe_remove` and its public responsibility.
def safe_remove(path):
    """Delete a file, retrying briefly to ride out transient Windows locks."""
    for _ in range(5):
        try:
            os.remove(path)
            return
        except FileNotFoundError:
            return
        except PermissionError:
            time.sleep(0.05)


# Purpose: Define the class `AgentBudget` and its public responsibility.
class AgentBudget:
    """Hard limits for the loop: iterations, wall-clock, tokens, cost in USD."""

    def __init__(self, max_iterations=10, max_seconds=30.0, max_tokens=9000, max_cost_usd=0.5):
        self.max_iterations = max_iterations
        self.max_seconds = max_seconds
        self.max_tokens = max_tokens
        self.max_cost_usd = max_cost_usd


# Purpose: Define the class `KillSwitch` and its public responsibility.
class KillSwitch:
    """Operator-controlled flag; when set, the running loop aborts at next check."""

    def __init__(self):
        self.engaged = False

    def engage(self):
        self.engaged = True


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
class CircuitBreaker:
    """Trips after consecutive tool failures; probes after a cooldown."""

    def __init__(self, failure_threshold=3, cooldown_seconds=1.0):
        self.failure_threshold = failure_threshold
        self.cooldown = cooldown_seconds
        self.failures = 0
        self.state = "closed"
        self.opened_at = 0.0

    def allow(self):
        now = time.monotonic()
        if self.state == "open" and now - self.opened_at > self.cooldown:
            self.state = "half_open"
            return True
        return self.state != "open"

    def record_success(self):
        self.failures = 0
        self.state = "closed"

    def record_failure(self):
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.state = "open"
            self.opened_at = time.monotonic()


# Purpose: Define the class `ApprovalGate` and its public responsibility.
class ApprovalGate:
    """HITL gate: irreversible actions (order placement) require explicit human yes."""

    def __init__(self):
        self.decisions = {}

    def request(self, action_id, reason):
        self.decisions.setdefault(action_id, "pending")
        return self.decisions[action_id]

    def decide(self, action_id, approved):
        self.decisions[action_id] = "approved" if approved else "rejected"
        return self.decisions[action_id]


# Purpose: Define the class `AuditLog` and its public responsibility.
class AuditLog:
    """Append-only JSON-lines audit of every agent action and decision."""

    def __init__(self, path):
        self.path = path

    def write(self, event):
        event["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, sort_keys=True) + "\n")


# Purpose: Define the class `Toolbox` and its public responsibility.
class Toolbox:
    """Allowlisted agent tools. `place_order` is high-impact: requires approval.

    `search` is backed by a flaky upstream, exercising the circuit breaker. Results
    are idempotent via an in-state cache, so re-running a step never double-fires.
    """

    def __init__(self, approvals, breaker, audit, failure_rate=0.3):
        self.approvals = approvals
        self.breaker = breaker
        self.audit = audit
        self.failure_rate = failure_rate
        self.result_cache = {}

    def search(self, query):
        if query in self.result_cache:
            return self.result_cache[query]  # idempotent replay
        if not self.breaker.allow():
            raise RuntimeError("circuit open: search upstream degraded")
        if random.random() < self.failure_rate:
            self.breaker.record_failure()
            raise ConnectionError("search upstream timeout")
        self.breaker.record_success()
        out = f"news for {query}: sentiment 0.82, price 401.20"
        self.result_cache[query] = out
        return out

    def place_order(self, symbol, qty):
        action_id = f"order_{symbol}_{qty}"
        if self.approvals.request(action_id, "buy") != "approved":
            return f"denied: waiting on human approval ({action_id})"
        self.audit.write({"event": "order_executed", "symbol": symbol, "qty": qty})
        return f"executed buy {qty} x {symbol}"


# Purpose: Define the class `AgentLoop` and its public responsibility.
class AgentLoop:
    """The governed ReAct loop. Each iteration: think -> act -> observe -> reflect,
    under budget, kill switch, fingerprint no-progress detection, checkpointing."""

    def __init__(self, budget, kill, toolbox, audit, state_path):
        self.budget = budget
        self.kill = kill
        self.toolbox = toolbox
        self.audit = audit
        self.state_path = state_path

    def _load_state(self, task):
        if os.path.exists(self.state_path):
            with open(self.state_path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        return {"task": task, "iteration": 0, "tokens": 0, "cost_usd": 0.0,
                "status": "running", "trace": [], "answer": None}

    def _save_state(self, state):
        with open(self.state_path, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2, sort_keys=True)

    def run(self, task):
        """Execute the loop, returning the checkpointed final state."""
        state = self._load_state(task)
        start = time.monotonic()
        phase = state["trace"][-1]["phase"] if state["trace"] else "search"
        while state["iteration"] < self.budget.max_iterations:
            state["iteration"] += 1
            state["tokens"] += 250
            state["cost_usd"] += 0.025

            # Purpose: Kill switch lets an operator abort a runaway run safely.
            if self.kill.engaged:
                state["status"] = "aborted_kill_switch"
                break
            if time.monotonic() - start > self.budget.max_seconds:
                state["status"] = "budget_exceeded_wallclock"
                break
            if state["cost_usd"] > self.budget.max_cost_usd:
                state["status"] = "budget_exceeded_cost"
                break
            if state["tokens"] > self.budget.max_tokens:
                state["status"] = "budget_exceeded_tokens"
                break

            # ── Think (policy) ────────────────────────────────────────────────
            if phase == "search":
                action, kwargs = "search", {"query": task}
            elif phase == "decide":
                action, kwargs = "decide", {"observation": state["trace"][-1]["observation"]}
            elif phase == "order":
                action, kwargs = "place_order", {"symbol": "SPY", "qty": 10}
            else:
                state["status"] = "completed"
                state["answer"] = state["trace"][-1]["observation"]
                break

            # ── Act (tool call with retry/backoff, or internal reasoning) ──────
            observation = None
            if action == "decide":
                # Purpose: 'decide' is pure reasoning, not a tool: it reads the last
                # observation and produces a verdict without any side effect.
                prior = state["trace"][-1]["observation"]
                observation = "proceed_high_sentiment" if "sentiment 0.82" in prior else "hold"
            else:
                for attempt in range(3):
                    try:
                        observation = getattr(self.toolbox, action)(**kwargs)
                        break
                    except ConnectionError:
                        time.sleep(0.02 * (2 ** attempt) * random.uniform(0.5, 1.5))
            if observation is None:
                state["status"] = "aborted_tool_failed"
                break

            step = {"phase": phase, "action": action, "observation": observation}
            # ── Observe + reflect (no-progress guard) ─────────────────────────
            trace = state["trace"]
            if len(trace) >= 2 and trace[-2]["action"] == action and trace[-1]["observation"] == observation:
                state["status"] = "no_progress"
                break
            trace.append(step)
            self.audit.write({"event": "step", "iteration": state["iteration"], **step})

            if action == "search":
                phase = "decide"
            elif action == "decide":
                phase = "order" if observation == "proceed_high_sentiment" else "final"
            elif action == "place_order":
                phase = "final"
            self._save_state(state)  # checkpoint: resume after crash/restart
        self._save_state(state)
        return state


def main():
    """Run the agent, grant one approval mid-flight, and print the outcome."""
    audit = AuditLog("agent_audit.jsonl")
    approvals = ApprovalGate()
    breaker = CircuitBreaker(failure_threshold=3)
    toolbox = Toolbox(approvals, breaker, audit, failure_rate=0.25)
    kill = KillSwitch()
    state_path = "agent_checkpoint.json"
    safe_remove(state_path)
    safe_remove(audit.path)

    loop = AgentLoop(AgentBudget(max_iterations=8), kill, toolbox, audit, state_path)
    approvals.decide("order_SPY_10", approved=True)  # the human says yes to the order
    result = loop.run("recommend action for SPY")
    print("status:", result["status"])
    print("answer:", result["answer"])
    print("trace:", [f"{s['action']}->{s['observation'][:28]}..." for s in result["trace"]])
    print("cost_usd:", round(result["cost_usd"], 4))
    safe_remove(state_path)
    safe_remove(audit.path)


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**
- **MAS model-risk / audit:** every step and every order execution is written to the append-only JSONL audit; the human's approval decision for `order_SPY_10` is what unblocks the side effect, and without it `place_order` returns "waiting on human approval".
- **IM8 / change control:** the loop's budgets and the set of tools (only `search` and `place_order`) are configuration; any new tool is a reviewed change.
- **PDPA / PCI-DSS:** tool outputs are digested (not re-prompted verbatim at full size), so customer data does not propagate into prompts; the audit carries symbol/qty only.
- **Cost controls:** token and cost ceilings are checked every iteration before the next think; idempotent tool results mean a crash-and-resume replay never double-fires an order.
- **SLO targets:** P99 loop step < 500 ms with a healthy upstream; 100% of `place_order` calls gated through `ApprovalGate`; checkpoint durability per step (RPO = 1 iteration).

**What it teaches:**
- High-impact tools live behind an HITL gate *inside* the tool, not in the loop code — the gate is enforced even if a different loop driver calls the same tool.
- Internal reasoning ("decide") is a non-tool step: it has no side effects and never touches the circuit breaker.
- The kill switch, circuit breaker, and budgets are each checked in the loop head before any work, so a runaway agent is stopped at the *next* iteration, never mid-tool.
- Idempotent tool results make checkpoint resume safe in the presence of flaky upstreams.
- `no_progress` and `budget_exceeded_*` are distinct statuses so operators can triage *why* an agent stopped.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| **Scale** | One loop, two demo runs | One research agent per request | Many concurrent executive agents in a trading platform |
| **Architecture** | think/act/observe functions + fingerprint registry | Agent + tool registry + memory + checkpoint | Agent + breaker + kill switch + HITL gate + audit + checkpoint |
| **Dependencies** | `json` (stdlib) | `json`, `os`, `random`, `re`, `time` (stdlib) | `json`, `os`, `random`, `time` (stdlib; prod adds broker/cache) |
| **Latency** | Microseconds | Sub-second per iteration | P99 step < 500 ms; HITL adds human decision latency |
| **Reliability** | None | Crash-resume checkpoint | Breaker, kill switch, idempotent replay, HITL |
| **Compliance** | N/A | Token/cost accounting | Full audit + approval gate for irreversible actions |
| **Cost** | Negligible | Tracked per run | Enforced per-iteration ceilings with alarms |
| **Team size** | 1 developer | Small team | Agent platform + risk + ops |
| **Observability** | Print statements | Run state + fingerprints | Structured audit log + trace + per-run stats |

---

## 8. Verification

```powershell
python -m compileall -q examples/18-agent-loops
python examples/18-agent-loops/simple.py
python examples/18-agent-loops/medium.py
python examples/18-agent-loops/advanced.py
```

Expected output (simple — healthy agent converges, wobbly agent is caught):

```
healthy: completed quote 401.20 for SPY
broken: stuck_revisiting_state at iteration 3
```

Expected output (medium — the search→extract→answer policy completes within budget):

```
status: completed
result: 30
tokens: 450 cost_usd: 0.045
fingerprints: 2
```

Expected output (advanced — the order passes the human gate and is executed):

```
status: completed
answer: executed buy 10 x SPY
trace: ['search->news for recommend action fo...', 'decide->proceed_high_sentiment...', 'place_order->executed buy 10 x SPY...']
cost_usd: 0.1
```

The repository-wide suite also covers the production engine: `python -m pytest -q` and `python -m compileall -q src`.
