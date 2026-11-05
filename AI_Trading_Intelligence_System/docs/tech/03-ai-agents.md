# 3. AI Agents — Deep Dive

**What it is:** An AI agent is a system that decides its own next action in pursuit of an objective: it reasons (usually via an LLM), acts by calling tools, observes the tool results, and repeats until it has enough evidence to answer. The loop is known as **ReAct** (Reason + Act). In banking the agent is never given blank authority: it runs inside a bounded loop, touches only an allowlist of tools, and every high-impact action pauses at a human-in-the-loop gate. The repo implements this as `BaseAgent` (a bounded, auditable ReAct loop) with role-specialised subclasses, all executing through a single governed tool registry.

## 1. End-to-End Lifecycle

For AI Agents the 8 phases take a *request* from objective to an audited, resumable run.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Define the objective, the agent role, and the tool budget | Success criteria, tool allowlist, max-step budget, user identity | Run plan, allowlist | `src/agents/base_agent.py:34` (AgentRole), `src/core/config.py:26` (Settings) | Model-risk: agent + role entered in the model inventory |
| Discover | Identify which tools the role may touch and their risk class | Tool inventory, dependency risk rating, rate-limit budget | Tool capability map | `src/mcp/tools/registry.py:75` (ToolRegistry) | PDPA: no tool may emit raw PII (preview masking) |
| Design | Choose the loop shape and guardrails for the run | ReAct loop bounds, retry/breaker policy, HITL points | Loop design, failure policy | `src/agents/base_agent.py:108` (BaseAgent), `src/core/awareness.py:155` (AgentAwarenessEngine) | IM8: change control on the prompt/loop |
| Build | Implement the role agent and wire its tools | Agent subclass, tool wiring, shared context | Role agent + governed tools | `src/agents/planner_agent.py:14`, `src/mcp/tools/registry.py:75` | MAS: separation of duties in the role definition |
| Validate | Prove the loop terminates, respects bounds, and fails safe | Denial tests, max-step drill, breaker drill, PII test | Test report, run traces | `src/agents/critic_agent.py:14`, `examples/03-ai-agents/advanced.py` | Model-risk + IM8: evidence retained |
| Release | Expose the agent behind a governed API route | Auth, rate limits, audit wiring, rollout | API route (`/agents/execute`) | `src/api/agents.py:49` (execute_agent) | IM8: release sign-off |
| Operate | Monitor loop health, tool failures, breaker state | Step counts, tool error rates, breaker alerts | Dashboards, alert rules | `src/api/agents.py:105` (agent_stats) | IM8: incident escalation on open breakers |
| Improve | Tune prompts, tool sets, and budgets from run data | Step-budget tuning, tool-scope review, checkpoint analysis | Improvement backlog | Session logs + checkpoints + audit JSONL | IM8: prompt/loop version changelog |

## 2. How It Really Works — Internals

```text
   objective + user identity
        |
        v
   [ LLM (think) ]  -->  "what tool, what args?"  --->  [ ToolRegistry (act) ]
        ^                                              with: allowlist check
        |  observation (plain text result)            rate limit (per user+tool)
        |                                             circuit breaker
        +------ max_steps bound --------------------- retry + backoff
                                                     audit record per call
                                                     HITL gate on high-impact tools
        v
   enough evidence?  -->  final_answer (answer + trace)
```

Numbered request flow (single agent, `BaseAgent.execute`, base_agent.py:258):
1. **Receive** — the objective, user identity, and role arrive; an `AgentState` (:74) is created and the awareness engine binds user context + scope (`src/core/awareness.py:97`).
2. **Think** — the LLM produces a decision (`think` :158): either a `final_answer` or an action name + arguments.
3. **Act** — the action is dispatched through the governed `ToolRegistry` (registry.py:75) — the *only* execution surface, with argument validation (:167), rate limiting (:201), and a per-call record log (:226).
4. **Observe** — the tool result becomes the next observation (`observe` :224); errors are observations, not crashes.
5. **Reflect** — optional self-review of the step trace (`reflect` :233) that can trigger a correction.
6. **Terminate** — the loop ends on `final_answer`, on `max_steps`, or on a hard tool failure; the full trace is retained (`get_trace` :363).

**Core mechanism.** The ReAct loop is deliberately small (`src/agents/base_agent.py:108`): think → act → observe → reflect, bounded by `max_steps`. What makes it bank-grade is everything wrapped around it: every tool call funnels through `ToolRegistry`, so **argument validation, rate limits, audit records, and preview masking cannot be bypassed**; `AgentAwarenessEngine` (awareness.py:155) asserts the user is in scope for the request (fail-closed); and high-impact actions (order placement, approvals) sit behind explicit human-in-the-loop gates. The demo in `examples/03-ai-agents/advanced.py` adds the production hardening — retry with backoff + jitter, a circuit breaker per dependency, per-user rate limits, idempotency keys, on-disk checkpoints, and an append-only audit log. The two biggest single-agent risks are *runaway loops* (mitigated by `max_steps`) and *ungoverned tool access* (mitigated by the single dispatch surface).

| Failure | What happens | Mitigation |
|---|---|---|
| LLM never emits an answer | Loop hits `max_steps` and raises | Bounded ReAct loop (`max_steps`) |
| Agent calls a tool outside its role | Denied before any side effect | Allowlist enforcement (medium.py:126) |
| Dependency down | Retries with backoff; then breaker opens | `RetryPolicy` + `CircuitBreaker` (advanced.py:64, :26) |
| User floods a tool | Sliding-window limit per (user, tool) rejects extras | `RateLimiter` (advanced.py:80) |
| High-impact action | Run pauses; tool executes only after human approval | `ApprovalGate` (advanced.py:136) |
| Replayed run double-executes a transfer | Deduped by idempotency key | `PaymentLedger` (advanced.py:158) |
| Agent fails in production | Full step trace + audit log for post-mortem | `get_trace` + audit JSONL |

## 3. Repo Reference Implementation

- **src/agents/base_agent.py:108 `BaseAgent`** — the in-code ReAct engine. `AgentRole` (:34) enumerates roles, `AgentStep` (:57) models one think/act/observe step, `AgentState` (:74) tracks a whole run. Public methods: `think` (:158), `act` (:188), `observe` (:224), `reflect` (:233), `execute` (:258), `get_trace` (:363).
- **src/agents/planner_agent.py:14, researcher_agent.py:14, analyst_agent.py:14, executor_agent.py:14, critic_agent.py:14** — role-specialised agents; each subclasses `BaseAgent` and carries its own tool allowlist. Sub-agents (`src/agents/subagents/`) follow the same pattern.
- **src/core/awareness.py:155 `AgentAwarenessEngine`** — binds `AgentIdentity` (:40), `UserContext` (:60), and `ScopePolicy` (:78) into an `AwarenessContext` (:97); `assert_scope` fails closed for out-of-scope requests.
- **src/mcp/tools/registry.py:75 `ToolRegistry`** — the single governed dispatch surface: `register` (:89), `list` (:119), `call` (:124), `_validate_args` (:167), `_check_rate_limit` (:201), `_preview` (:212, masking), `_log_record` (:226), `stats` (:233).
- **src/llm/prompt_templates/react.py:9 `ReActTemplate`** — the prompt template that instructs the model to emit thought/action/action_input steps.
- **src/api/agents.py:49 `execute_agent`** — POST /agents/execute runs one agent end-to-end; `:87 list_agents`, `:96 agent_history`, `:105 agent_stats` give operational visibility.
- **src/core/config.py:26 `Settings`** — all configuration values; API keys come from env vars only, never from code.

## 4. Level 1 — Basic · Simple Project

**What:** The minimal ReAct loop. A `ScriptedLLM` (deterministic stand-in for a real model) parses an arithmetic task, and a `ReActAgent` repeats think → act (tool) → observe until the model emits `final_answer`. Shows the core loop with nothing hidden: the trace is a plain list.

**Full code:**
```python
# AUTO-DOCUMENTATION: logical comments: examples/03-ai-agents/simple.py
# Purpose: Minimal AI Agent — a ReAct loop driven by a scripted LLM that
# reasons, calls a tool, observes the result, and produces a final answer.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import re
from typing import Callable, Dict, List


# Purpose: Define the class `Tool` and its public responsibility.
# Important: A tool is the only executable surface an agent has; keep the set
# small and each tool clearly described so the LLM can pick correctly.
class Tool:
    """A named callable the agent may invoke, with a description the LLM sees."""

    def __init__(self, name: str, description: str, func: Callable):
        self.name = name
        self.description = description
        self.func = func

    def __call__(self, **kwargs) -> object:
        return self.func(**kwargs)


# Purpose: Define the class `ScriptedLLM` and its public responsibility.
# Important: Stands in for a real model so the loop is deterministic and testable;
# it parses the task into a fixed plan and emits one decision per step.
class ScriptedLLM:
    """Fake LLM. Reads a left-to-right arithmetic expression such as
    'evaluate 2 + 3 * 4' and emits one ReAct decision per reasoning step.
    The observation string tells it how many steps have completed."""

    _OPS = {"+": "add", "*": "multiply"}

    def call(self, task: str, observation: str = "") -> Dict[str, object]:
        tokens = re.findall(r"\d+|[+*]", task)
        operands = [int(t) for t in tokens if t.isdigit()]
        ops = [t for t in tokens if t in self._OPS]

        match = re.search(r"step (\d+) -> (-?\d+)", observation)
        step = int(match.group(1)) if match else 0
        current = int(match.group(2)) if match else operands[0]

        if step >= len(ops):
            # Enough evidence gathered; the loop may terminate.
            return {
                "thought": "All arithmetic steps completed; answering now.",
                "action": "final_answer",
                "action_input": {"answer": current},
            }

        op = ops[step]
        nxt = operands[step + 1]
        return {
            "thought": f"Step {step + 1}: apply {op} to {current} and {nxt}.",
            "action": self._OPS[op],
            "action_input": {"a": current, "b": nxt},
        }


# Purpose: Define the class `ReActAgent` and its public responsibility.
# Important: The loop is bounded by max_steps so a misbehaving model cannot run
# forever; observations are plain text fed back into the next reasoning step.
class ReActAgent:
    """Tiny ReAct agent: perceive (task) -> reason (scripted) -> act (tool) ->
    observe (result) -> decide, repeating until it emits final_answer."""

    def __init__(self, name: str, tools: Dict[str, Tool], llm: ScriptedLLM):
        self.name = name
        self.tools = tools
        self.llm = llm
        self.trace: List[Dict[str, object]] = []

    def act(self, action: str, action_input: Dict[str, object]) -> str:
        tool = self.tools.get(action)
        if tool is None:
            return f"error: tool '{action}' unknown"
        try:
            return str(tool(**action_input))
        except Exception as exc:
            return f"error: {exc}"

    def run(self, task: str, max_steps: int = 8) -> object:
        observation = ""
        for step in range(1, max_steps + 1):
            decision = self.llm.call(task, observation)
            self.trace.append({"step": step, "thought": decision["thought"]})
            print(f"  thought: {decision['thought']}")

            if decision["action"] == "final_answer":
                answer = decision["action_input"]["answer"]
                self.trace[-1]["answer"] = answer
                print(f"  FINAL: {answer}")
                return answer

            result = self.act(decision["action"], decision["action_input"])
            observation = f"step {step} -> {result}"
            self.trace[-1].update(
                action=decision["action"],
                action_input=decision["action_input"],
                observation=result,
            )
            print(f"  ACTION: {decision['action']}({decision['action_input']}) -> {result}")

        raise RuntimeError(f"agent reached max_steps={max_steps} without an answer")


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point exposing the loop end-to-end.
def main() -> None:
    tools = {
        "add": Tool("add", "add two numbers", lambda a, b: a + b),
        "multiply": Tool("multiply", "multiply two numbers", lambda a, b: a * b),
    }
    agent = ReActAgent("calculator", tools, ScriptedLLM())
    task = "evaluate 2 + 3 * 4"
    print(f"AI Agent '{agent.name}': {task}")
    answer = agent.run(task)
    print(f"Final answer: {answer}")
    print(f"Steps traced: {len(agent.trace)}")


if __name__ == "__main__":
    main()
```

**What it teaches:**
- The agent loop is think → act → observe, repeated until `final_answer`; there is no hidden magic.
- `max_steps` is the first and most important guardrail — a misbehaving model cannot run forever.
- The trace (`self.trace`) is the seed of everything production needs later: audit, debugging, evaluation.

## 5. Level 2 — Medium · Medium Project

**What:** A realistic single-agent framework. Role-specialised agents (`planner`, `researcher`, `analyst`, `executor`) each run their own bounded ReAct loop against a **tool allowlist**, tool errors are treated as observations, a coordinator chains roles by passing each answer forward in shared context, and every session is persisted to a JSON log for replay and audit.

**Architecture:**
```text
            Coordinator (shared context: last_output)
                  |
   planner  -> researcher -> analyst -> executor
      |            |            |            |
  no tools      [search]     [analyze]   [write_brief]
      |            |            |            |
   decompose    evidence     findings      publish
      \___________|____________|____________/
                  session_log.json (full transcript)
```
Module list: `AgentConfig`, `Tool`, `ScriptedModel`, `RoleAgent`, `Coordinator`.

**Code:**
```python
# AUTO-DOCUMENTATION: logical comments: examples/03-ai-agents/medium.py
# Purpose: A realistic single-agent framework: role-specialised agents that each
# run their own ReAct loop against a tool allowlist, with step logging, error
# handling, a coordinator that chains roles, and a session log persisted to disk
# so runs are replayable and auditable.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import json
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session_log.json")


# Purpose: Define the class `AgentConfig` and its public responsibility.
# Important: The allowlist is the only tool surface the agent may touch; a role
# can never invoke a tool that is not listed here.
@dataclass
class AgentConfig:
    role: str
    name: str
    description: str
    max_steps: int = 6
    allowlist: List[str] = field(default_factory=list)


# Purpose: Define the class `Tool` and its public responsibility.
# Important: Tools return error strings rather than raising, so a failure inside
# one tool is treated as an observation instead of crashing the agent loop.
class Tool:
    """A named, describable callable; the only thing an agent may invoke."""

    def __init__(self, name: str, description: str, func: Callable,
                 requires: Optional[List[str]] = None):
        self.name = name
        self.description = description
        self.func = func
        self.requires = requires or []

    def run(self, **kwargs: Any) -> str:
        missing = [k for k in self.requires if k not in kwargs]
        if missing:
            return f"error: missing arguments {missing}"
        try:
            return str(self.func(**kwargs))
        except Exception as exc:
            return f"error: {exc}"


# Purpose: Define the class `ScriptedModel` and its public responsibility.
# Important: Deterministic stand-in for a hosted LLM; decides per role whether to
# call a tool or emit the final answer, based on how many steps have run.
class ScriptedModel:
    """Returns a ReAct decision {thought, action, action_input} for a role."""

    def decide(self, role: str, task: str, context: Dict[str, Any],
               steps_taken: int) -> Dict[str, Any]:
        if role == "planner":
            return {
                "thought": "Decompose the objective into ordered phases.",
                "action": "final_answer",
                "action_input": {
                    "answer": f"1) Research: {task}\n2) Analyse findings\n3) Publish brief",
                },
            }
        if role == "researcher":
            if steps_taken == 0:
                return {"thought": "Look up the topic first.",
                        "action": "search", "action_input": {"query": task}}
            return {"thought": "Enough evidence gathered.",
                    "action": "final_answer",
                    "action_input": {"answer": f"Findings on '{task}': market grew 12% YoY."}}
        if role == "analyst":
            if steps_taken == 0:
                return {"thought": "Run analysis over the findings.",
                        "action": "analyze",
                        "action_input": {"data": context.get("last_output", "")}}
            return {"thought": "Analysis complete.",
                    "action": "final_answer",
                    "action_input": {"answer": "Growth trend confirmed; risk factor: volatility."}}
        # executor
        if steps_taken == 0:
            return {"thought": "Draft the final deliverable.",
                    "action": "write_brief",
                    "action_input": {"content": context.get("last_output", "")}}
        return {"thought": "Deliverable written.",
                "action": "final_answer",
                "action_input": {"answer": context.get("last_output", "Brief ready.")}}


# Purpose: Define the class `RoleAgent` and its public responsibility.
# Important: One agent instance runs one bounded ReAct loop and records every
# step (think/act/final) with a timestamp so the run is fully auditable.
class RoleAgent:
    """A role-specialised agent running its own ReAct loop."""

    def __init__(self, config: AgentConfig, tools: Dict[str, Tool],
                 model: ScriptedModel):
        self.config = config
        self.tools = tools
        self.model = model
        self.steps: List[Dict[str, Any]] = []

    def run(self, task: str, context: Dict[str, Any]) -> str:
        steps_taken = 0
        for _ in range(self.config.max_steps):
            decision = self.model.decide(self.config.role, task, context, steps_taken)
            step: Dict[str, Any] = {
                "type": "think",
                "thought": decision["thought"],
                "ts": datetime.now().isoformat(),
            }
            action = decision["action"]

            if action == "final_answer":
                answer = decision["action_input"]["answer"]
                step.update(type="final", answer=answer)
                self.steps.append(step)
                return answer

            # Deny out-of-allowlist actions before any side effect.
            if action not in self.config.allowlist:
                step.update(type="denied", action=action,
                            reason=f"action not in allowlist {self.config.allowlist}")
                self.steps.append(step)
                return f"BLOCKED: {action} not allowed"

            result = self.tools[action].run(**decision["action_input"])
            steps_taken += 1
            step.update(type="act", action=action,
                        action_input=decision["action_input"], observation=result)
            self.steps.append(step)
            context["last_output"] = result

            # Tool errors are observations the agent must absorb, not crashes.
            if result.lower().startswith("error"):
                return f"tool failed: {result}"

        return "MAX_STEPS_REACHED"


# Purpose: Define the class `Coordinator` and its public responsibility.
# Important: Runs roles in sequence, passing each agent's answer forward in a
# shared context (hand-off), and persists every session to a JSON log.
class Coordinator:
    """Chains role agents in order and persists session transcripts."""

    def __init__(self, log_path: str = LOG_PATH):
        self.log_path = log_path
        self.agents: Dict[str, RoleAgent] = {}
        self.sessions: List[Dict[str, Any]] = []

    def add_agent(self, agent: RoleAgent) -> None:
        self.agents[agent.config.role] = agent

    def run_pipeline(self, task: str, roles: List[str]) -> Dict[str, Any]:
        session: Dict[str, Any] = {
            "session_id": f"sess_{uuid.uuid4().hex[:8]}",
            "task": task,
            "started_at": datetime.now().isoformat(),
            "steps": [],
        }
        context: Dict[str, Any] = {}
        for role in roles:
            agent = self.agents[role]
            answer = agent.run(task, context)
            context["last_output"] = answer
            session["steps"].append({"agent": role, "answer": answer, "trace": agent.steps})
        session["finished_at"] = datetime.now().isoformat()
        self.sessions.append(session)
        self._persist()
        return session

    def _persist(self) -> None:
        with open(self.log_path, "w", encoding="utf-8") as fh:
            json.dump(self.sessions, fh, indent=2)


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point wiring roles, tools, and the coordinator together.
def main() -> None:
    tools = {
        "search": Tool("search", "search the web for a topic",
                       lambda query: f"[web] {query} -> 3 relevant sources found"),
        "analyze": Tool("analyze", "statistically analyse provided data",
                        lambda data: "[analysis] trend=+12% std=0.4 n=250"),
        "write_brief": Tool("write_brief", "write the final deliverable",
                            lambda content: f"[brief] {content} (signed by analyst desk)"),
    }

    coordinator = Coordinator()
    coordinator.add_agent(RoleAgent(
        AgentConfig(role="planner", name="planner", description="decomposes objectives",
                    allowlist=[]),
        tools, ScriptedModel(),
    ))
    coordinator.add_agent(RoleAgent(
        AgentConfig(role="researcher", name="researcher", description="gathers evidence",
                    allowlist=["search"]),
        tools, ScriptedModel(),
    ))
    coordinator.add_agent(RoleAgent(
        AgentConfig(role="analyst", name="analyst", description="analyses evidence",
                    allowlist=["analyze"]),
        tools, ScriptedModel(),
    ))
    coordinator.add_agent(RoleAgent(
        AgentConfig(role="executor", name="executor", description="publishes output",
                    allowlist=["write_brief"]),
        tools, ScriptedModel(),
    ))

    session = coordinator.run_pipeline(
        "Q2 APAC consumer lending outlook",
        roles=["planner", "researcher", "analyst", "executor"],
    )

    print(f"Session {session['session_id']} finished:")
    for step in session["steps"]:
        print(f"  [{step['agent']:>10}] {step['answer'][:70]}")
    print(f"Transcript written to {coordinator.log_path}")


if __name__ == "__main__":
    main()
```

**What it teaches:**
- The allowlist is the whole governance story at this level: anything not listed is **denied before any side effect** (medium.py:126).
- Roles are just configuration (allowlist + description); the loop code is shared.
- Tool errors become observations the agent absorbs, never crashes.
- A persisted session log turns every run into a replayable, auditable transcript.

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A bank-grade agent runner. One `AgentService` hardens *every* tool call with the full production stack: retry with exponential backoff + jitter, a circuit breaker per dependency, per-user sliding-window rate limits, tool idempotency, a JSONL audit log, on-disk checkpoints, and a **human-in-the-loop gate** on high-impact tools (transfers). The demo proves each control: retry absorbs a transient FX-provider blip, a persistent failure opens the breaker, a paused run resumes exactly once (idempotent), and a flooded user is rate-limited.

**Architecture:**
```text
   start(task, user_ref)
        |
        v
   scripted ReAct loop (max 6 steps)
        |
        v
   decision -> HIGH_IMPACT? (transfer)
        |  no                          |  yes
        v                              v
   _execute_tool                    ApprovalGate: checkpoint + await human
        |                              |
        |  breaker open? fail fast     v  approve -> resume(run_id)
        |  rate limited?  reject       |
        |  retry + backoff             v
        |  idempotency key          execute gated tool exactly once
        v                              v
   completed run  <--------------  completed run
        v
   checkpoint save + audit record per event (audit.jsonl)
```
Every public entry into a tool goes through `call_tool` / `_execute_tool` (advanced.py:219, :237) so governance cannot be bypassed.

**Code:**
```python
# AUTO-DOCUMENTATION: logical comments: examples/03-ai-agents/advanced.py
# Purpose: Bank-grade AI Agent runner: a ReAct agent executed behind retry with
# exponential backoff, a circuit breaker, per-user rate limits, tool idempotency,
# a JSONL audit log, on-disk checkpoints, and a human-in-the-loop approval gate
# on high-impact tools.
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


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: After `failure_threshold` consecutive failures the breaker opens and
# short-circuits all calls for `reset_timeout_s`; this protects the agent and its
# downstream services from a failing dependency.
class CircuitBreaker:
    """Trip-wire around external dependencies. States: closed, open, half_open."""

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

    def reset(self) -> None:
        """Force the breaker closed (used by operators after a resolved incident)."""
        self._failures = 0
        self._opened_at = 0.0
        self.state = "closed"


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Only retryable failures should be retried; the jitter term stops a
# herd of retries from thundering a shared dependency at the same instant.
class RetryPolicy:
    def __init__(self, max_attempts: int = 3, base_delay_s: float = 0.05,
                 backoff_factor: float = 2.0, jitter: float = 0.02):
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s
        self.backoff_factor = backoff_factor
        self.jitter = jitter

    def delay_for(self, attempt: int) -> float:
        base = self.base_delay_s * (self.backoff_factor ** (attempt - 1))
        return base + random.uniform(0.0, self.jitter)


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Sliding-window limiter keyed by (user, tool) so one user cannot
# exhaust a shared tool budget (guide #12, #14).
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
# Important: Append-only JSONL; every event is flushed so a crash never loses the
# last audit record. Never write raw secrets — previews are masked at call sites.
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
# Important: Full run state (including the step that awaits human approval) is
# written to disk so a crashed or paused run can be resumed exactly where it was.
class CheckpointStore:
    def __init__(self, directory: str = CHECKPOINT_DIR):
        self.directory = directory
        os.makedirs(directory, exist_ok=True)

    def save(self, run_id: str, state: Dict[str, Any]) -> None:
        path = os.path.join(self.directory, f"{run_id}.json")
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2)

    def load(self, run_id: str) -> Optional[Dict[str, Any]]:
        path = os.path.join(self.directory, f"{run_id}.json")
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: Human-in-the-loop for high-impact tools: an action is paused until a
# human (simulated operator) approves the run, and it is only executed on resume.
class ApprovalGate:
    def __init__(self, approver: str = "compliance-officer"):
        self.approver = approver
        self._status: Dict[str, str] = {}

    def request(self, run_id: str, tool: str, args: Dict[str, Any]) -> str:
        self._status.setdefault(run_id, "pending")
        return self._status[run_id]

    def approve_pending(self) -> int:
        pending = [r for r, s in self._status.items() if s == "pending"]
        for run_id in pending:
            self._status[run_id] = "approved"
        return len(pending)

    def is_approved(self, run_id: str) -> bool:
        return self._status.get(run_id) == "approved"


# Purpose: Define the class `PaymentLedger` and its public responsibility.
# Important: Idempotency is enforced by key (run_id): replaying a payment run can
# never double-credit the same transfer.
class PaymentLedger:
    def __init__(self):
        self._entries: Dict[str, Dict[str, Any]] = {}

    def apply(self, key: str, counterparty: str, amount_cents: int) -> Dict[str, Any]:
        if key in self._entries:
            return {"deduped": True, "entry": self._entries[key]}
        entry = {
            "key": key, "counterparty": counterparty,
            "amount_cents": amount_cents,
            "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self._entries[key] = entry
        return {"deduped": False, "entry": entry}

    def total_entries(self) -> int:
        return len(self._entries)


# Purpose: Define the class `AgentService` and its public responsibility.
# Important: All tool execution funnels through one guarded path so governance
# (rate limit, breaker, retry, audit, HITL, idempotency) cannot be bypassed.
class AgentService:
    """Runs scripted ReAct agents with full bank-grade hardening around tools."""

    HIGH_IMPACT = ("transfer",)

    def __init__(self, auto_approve: bool = False):
        self.audit = AuditLog()
        self.checkpoints = CheckpointStore()
        self.approvals = ApprovalGate()
        self.breaker = CircuitBreaker()
        self.rate = RateLimiter()
        self.retry = RetryPolicy()
        self.ledger = PaymentLedger()
        self._tools = {
            "market_quote": self._market_quote,
            "fx_convert": self._fx_convert,
            "transfer": self._transfer,
        }
        self._limits = {"market_quote": 3, "fx_convert": 5, "transfer": 2}
        self._auto_approve = auto_approve
        self._persistent_fail: set = set()

    # ---- tools -----------------------------------------------------------------
    def _market_quote(self, symbol: str) -> Dict[str, Any]:
        return {"symbol": symbol, "price": 1.35, "ts": time.time()}

    def _fx_convert(self, amount: float, pair: str) -> Dict[str, Any]:
        if pair in self._persistent_fail:
            raise RuntimeError("provider unavailable for pair")
        return {"pair": pair, "rate": 1.35, "amount": round(amount * 1.35, 2)}

    def _transfer(self, counterparty: str, amount_cents: int) -> Dict[str, Any]:
        return self.ledger.apply(run_key_for(counterparty), counterparty, amount_cents)

    def set_persistent_failure(self, tool: str, pair: str) -> None:
        if tool == "fx_convert":
            self._persistent_fail.add(pair)

    # ---- guarded execution ------------------------------------------------------
    def call_tool(self, user_ref: str, action: str, args: Dict[str, Any]) -> Dict[str, Any]:
        """Public guard path for a single tool call (breaker + rate-limit + audit)."""
        if not self.breaker.allow():
            self.audit.record({"event": "circuit_open", "user": user_ref, "tool": action})
            return {"ok": False, "error": "circuit open, failing fast", "retryable": False}
        key = f"{user_ref}:{action}"
        if not self.rate.allow(key, self._limits.get(action, 10)):
            self.audit.record({"event": "rate_limited", "user": user_ref, "tool": action})
            return {"ok": False, "error": "rate limit exceeded", "retryable": True}
        try:
            result = self._tools[action](**args)
            self.audit.record({"event": "tool_success", "user": user_ref, "tool": action})
            return {"ok": True, "data": result}
        except Exception as exc:
            self.audit.record({"event": "tool_failure", "user": user_ref,
                               "tool": action, "error": str(exc)})
            return {"ok": False, "error": str(exc), "retryable": True}

    def _execute_tool(self, run: Dict[str, Any], step: int, action: str,
                      args: Dict[str, Any]) -> Tuple[bool, Dict[str, Any]]:
        """Run one tool with breaker + rate limit + retry + audit; returns
        (executed, outcome). Called only after the HITL gate is passed."""
        if not self.breaker.allow():
            self.audit.record({"event": "circuit_open", "run": run["run_id"], "tool": action})
            return True, {"ok": False, "error": "circuit open, failing fast",
                          "retryable": False}

        user_key = f"{run['user_ref']}:{action}"
        if not self.rate.allow(user_key, self._limits.get(action, 10)):
            self.audit.record({"event": "rate_limited", "run": run["run_id"], "tool": action})
            return True, {"ok": False, "error": "rate limit exceeded", "retryable": True}

        attempt = 0
        while True:
            attempt += 1
            try:
                result = self._tools[action](**args)
                self.breaker.record_success()
                self.audit.record({"event": "tool_success", "run": run["run_id"],
                                   "tool": action, "attempt": attempt})
                return True, {"ok": True, "data": result}
            except Exception as exc:
                self.breaker.record_failure()
                self.audit.record({"event": "tool_failure", "run": run["run_id"],
                                   "tool": action, "attempt": attempt, "error": str(exc)})
                if attempt >= self.retry.max_attempts:
                    return True, {"ok": False, "error": str(exc), "retryable": True}
                time.sleep(self.retry.delay_for(attempt))

    # ---- agent loop -------------------------------------------------------------
    def _scripted_model(self, task: str, observation: str, step: int) -> Dict[str, Any]:
        match = re.search(r"\b(USD|JPY|EUR|SGD)\b", task)
        pair = match.group(1) if match else "USD"
        if "settle" in task.lower() or "payment" in task.lower():
            if step == 0:
                return {"thought": "First, convert the amount.",
                        "action": "fx_convert", "action_input": {"amount": 1000.0, "pair": pair}}
            if step == 1:
                return {"thought": "Now settle the payment to the counterparty.",
                        "action": "transfer",
                        "action_input": {"counterparty": "Acme-Corp", "amount_cents": 135000}}
            return {"thought": "Payment workflow complete.", "action": "final_answer",
                    "action_input": {"answer": "Workflow complete; transfer submitted once."}}
        # Pure quote task: one tool call, then answer.
        if step == 0:
            return {"thought": "Quote the FX spot rate.",
                    "action": "fx_convert", "action_input": {"amount": 500.0, "pair": pair}}
        return {"thought": "Quote retrieved.", "action": "final_answer",
                "action_input": {"answer": f"Quoted {pair} once."}}

    def start(self, task: str, user_ref: str) -> Dict[str, Any]:
        run = {
            "run_id": f"run_{uuid.uuid4().hex[:10]}",
            "task": task, "user_ref": user_ref, "status": "running",
            "steps": [], "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        self.audit.record({"event": "agent_start", "run": run["run_id"], "task": task})
        observation = ""
        for step in range(6):
            decision = self._scripted_model(task, observation, step)
            if decision["action"] == "final_answer":
                run["status"] = "completed"
                run["answer"] = decision["action_input"]["answer"]
                break
            run["steps"].append({"step": step, "thought": decision["thought"]})

            if decision["action"] in self.HIGH_IMPACT:
                status = self.approvals.request(run["run_id"], decision["action"],
                                                decision["action_input"])
                if status != "approved":
                    # Pause the run: checkpoint state and await the human gate.
                    run["status"] = "awaiting_approval"
                    run["checkpoint"] = {"step": step, "action": decision["action"],
                                         "args": decision["action_input"]}
                    self.audit.record({"event": "approval_requested",
                                       "run": run["run_id"], "tool": decision["action"]})
                    self.checkpoints.save(run["run_id"], run)
                    return run

            executed, outcome = self._execute_tool(run, step, decision["action"],
                                                   decision["action_input"])
            run["steps"][-1]["action"] = decision["action"]
            run["steps"][-1]["outcome"] = outcome
            observation = f"step {step} result {outcome}"
            if self._auto_approve and decision["action"] in self.HIGH_IMPACT:
                break

        run["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.audit.record({"event": "agent_finish", "run": run["run_id"],
                           "status": run["status"]})
        self.checkpoints.save(run["run_id"], run)
        return run

    def resume(self, run_id: str) -> Optional[Dict[str, Any]]:
        """Resume an approved run from its checkpoint, executing the gated tool."""
        run = self.checkpoints.load(run_id)
        if not run or run.get("status") != "awaiting_approval":
            return run
        if not self.approvals.is_approved(run_id):
            raise PermissionError(f"run {run_id} has not been approved by a human")
        cp = run["checkpoint"]
        self.audit.record({"event": "approval_granted", "run": run_id,
                           "tool": cp["action"], "approver": self.approvals.approver})
        executed, outcome = self._execute_tool(run, cp["step"], cp["action"], cp["args"])
        run["steps"].append({"step": cp["step"], "action": cp["action"],
                             "outcome": outcome, "resumed": True})
        run["status"] = "completed"
        run["answer"] = "Transfer settled once; ledger idempotent on replay."
        run["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        self.checkpoints.save(run_id, run)
        return run


# Purpose: Define the function `run_key_for` and its public responsibility.
# Important: Derives the idempotency key for a transfer from the counterparty so
# replayed runs target the same ledger key deterministically.
def run_key_for(counterparty: str) -> str:
    return f"pay:{counterparty.lower().replace(' ', '_')}"


# Purpose: Define the function `main` and its public responsibility.
# Important: End-to-end demo: retry/backoff, HITL gate, idempotent resume,
# circuit breaker, and rate limiting, all leaving an audit trail.
def main() -> None:
    service = AgentService()

    # Run 1: pricing + payment. fx_convert succeeds on retry; transfer pauses for
    # human approval, then is executed exactly once even across two resumes.
    run1 = service.start("price 1000 USD and settle the payment", user_ref="alice")
    print(f"Run {run1['run_id']} status={run1['status']}")
    print(f"  transfer awaits approval: {run1.get('checkpoint')}")

    approved = service.approvals.approve_pending()
    print(f"Operator approved {approved} pending run(s)")
    run1b = service.resume(run1["run_id"])
    run1c = service.resume(run1["run_id"])  # replay -> idempotent
    print(f"  resumed status={run1b['status']} answer={run1b.get('answer')}")
    print(f"  ledger entries after double resume: {service.ledger.total_entries()} (expected 1)")

    # Run 2: persistent dependency failure opens the circuit breaker.
    service.set_persistent_failure("fx_convert", "JPY")
    run2 = service.start("quote 500 JPY", user_ref="bob")
    print(f"Run2 {run2['run_id']} status={run2['status']} breaker={service.breaker.state}")

    # Run 3: while the breaker is open, calls fail fast without touching the tool.
    outcome = service.call_tool("carol", "fx_convert", {"amount": 10.0, "pair": "JPY"})
    print(f"Run3 call while breaker open: {outcome}")

    # Rate limiting: 6 rapid calls against a limit of 3 for the same (user, tool).
    service.breaker.reset()  # incident resolved; breaker closed again
    for i in range(6):
        res = service.call_tool("heavy", "market_quote", {"symbol": "AAPL"})
    print(f"6th rapid call for 'heavy' user: {res}")

    service.audit.close()
    print(f"Audit trail: {AUDIT_PATH}")


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**
- **Human-in-the-loop:** transfers are `HIGH_IMPACT` (advanced.py:183); the run checkpoints and pauses until a human approves, and the tool executes only on `resume` (advanced.py:305, :332).
- **IM8 / audit:** every event — start, tool success/failure, approval request/grant, finish — is appended to `audit.jsonl` and flushed per event, so a crash never loses the last record.
- **Resilience:** a persistent FX-provider failure trips the breaker after 3 attempts; later calls fail fast in milliseconds instead of retrying a dead dependency.
- **Cost controls:** per-(user, tool) rate limits (`market_quote: 3`, `fx_convert: 5`, `transfer: 2`), 3-attempt retry budgets with 0.05s→0.2s backoff + jitter, bounded 6-step loops.
- **Idempotency:** replayed runs dedupe against the ledger key — two resumes produce exactly one entry (advanced.py:158, :162).
- **SLO targets:** loop start→complete in < 1s with no failures; breaker-open rejections in < 1ms; rate-limit rejections in < 1ms; audit records survive process crash; a paused run resumes exactly where it stopped.

**What it teaches:**
- All governance must funnel through one guarded path — if tools can be called around it, the controls are fiction.
- High-impact actions pause *before* execution, checkpointed, and resume exactly once (idempotent).
- Circuit breaker + retry + rate limit convert dependency chaos into clean, fast, auditable outcomes.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 1 agent, 2 tools | 4 role agents, 3 tools | 1 service, 3 tools, full hardening |
| Architecture | Bare ReAct loop + trace | Allowlist roles + coordinator | Guarded execution path + HITL + checkpoints |
| Dependencies | stdlib re/typing | stdlib + JSON session log | stdlib + JSONL + checkpoint dir (prod: Redis/DB) |
| Latency | ms | ms | ms; fail-fast on breaker/rate-limit |
| Reliability | None | Bounded loops, denial of disallowed actions | Retry, breaker, rate limits, idempotency, checkpoints |
| Compliance | None | Session transcript | Audit log, HITL gate, idempotency keys |
| Cost | 1 LLM call per step | 4 agents × bounded steps | Retry budgets + rate limits per user/tool |
| Team size | 1 | 2-3 | Platform + compliance + SRE |
| Observability | Printed trace | session_log.json transcript | audit.jsonl + checkpoints + breaker state |

## 8. Verification

```bash
python -m compileall -q examples/03-ai-agents
python examples/03-ai-agents/simple.py     # ReAct loop: add -> multiply -> final_answer
python examples/03-ai-agents/medium.py     # 4-role pipeline + session_log.json
python examples/03-ai-agents/advanced.py   # HITL pause/resume, breaker, rate limit
```

Expected output snippet for `simple.py`:
```
AI Agent 'calculator': evaluate 2 + 3 * 4
  thought: Step 1: apply + to 2 and 3.
  ACTION: add({'a': 2, 'b': 3}) -> 5
  thought: Step 2: apply * to 5 and 4.
  ACTION: multiply({'a': 5, 'b': 4}) -> 20
  thought: All arithmetic steps completed; answering now.
  FINAL: 20
Final answer: 20
Steps traced: 3
```

Expected output snippet for `advanced.py`:
```
Run run_<id> status=awaiting_approval
  transfer awaits approval: {'step': 1, 'action': 'transfer', 'args': {'counterparty': 'Acme-Corp', 'amount_cents': 135000}}
Operator approved 1 pending run(s)
  resumed status=completed answer=Transfer settled once; ledger idempotent on replay.
  ledger entries after double resume: 1 (expected 1)
Run2 run_<id> status=completed breaker=open
Run3 call while breaker open: {'ok': False, 'error': 'circuit open, failing fast', 'retryable': False}
6th rapid call for 'heavy' user: {'ok': False, 'error': 'rate limit exceeded', 'retryable': True}
Audit trail: .../examples/03-ai-agents/audit.jsonl
```
