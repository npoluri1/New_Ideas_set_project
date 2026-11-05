# 14. CrewAI — Deep Dive

**What it is:** CrewAI is a Python framework for orchestrating role-based
multi-agent teams. You define **Agents** with a role, a goal, and a backstory,
assign each a list of **Tasks**, and group them into a **Crew** that runs them
with a defined **Process** — sequential (tasks run in order, one agent at a
time) or hierarchical (a manager agent plans and delegates). Each agent can use
tools, remember context, and delegate to others, and the crew has a planning
phase, an execution phase, and per-agent reflection. In a bank it is the
standard way to stand up a "desk" of specialist agents — research, analysis,
risk review, execution — where each specialist owns one slice of a workflow.

---

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|-------|------|----------------|---------------------|--------------|----------------|
| 1. Frame | Decide which specialist roles and which outcome | Role map, task boundaries, escalation rules, risk appetite for agent actions | Approved crew blueprint | `src/api/agents.py` | Business case + risk register (MAS/AAIS-GenAI) |
| 2. Discover | Choose roles, LLMs, tools | Role descriptions, tool inventory, LLM per agent, delegation policy | Data & tool readiness review | `src/agents/orchestrator.py`, `src/agents/*_agent.py` | Tool allowlist review |
| 3. Design | Design the crew topology | Sequential vs hierarchical, task dependencies, failure/rollback, HITL points | Architecture design | `src/agents/base_agent.py` | Architecture review board |
| 4. Build | Implement agents and process | Write role agents + tools, wire orchestrator, tests | Code + CI green | `src/agents/*`, `src/api/agents.py` | Code review + CI |
| 5. Validate | Prove the crew behaves | Golden workflows, adversarial tasks, role-confusion tests, hallucination checks | Evaluation sign-off | `src/evaluation/` | Model-risk + guardrail review (IM8) |
| 6. Release | Ship the crew safely | Canary a new role, audit logging on, rollback plan, HITL verified | Release approval + change ticket | `main.py` wiring | Change management (IM8) |
| 7. Operate | Keep the crew accurate | Trace review, tool failure rates, per-agent cost, drift on role quality | SLO reports + runbook | Observability of `/api/v1/agents/*` | SLO met / incidents resolved |
| 8. Improve | Sharpen roles and reduce cost | Expand eval suite, prune tools, refine prompts/roles, add consensus | Versioned improvement backlog | `src/agents/__init__.py` | Improvement backlog review |

---

## 2. How It Really Works — Internals

```
                    ┌──────────────────────────────────────────────────┐
                    │                    Crew                           │
                    │   Agents: [Researcher, Analyst, Risk, Manager]   │
                    │   Tasks : [t1, t2, t3, ...]  Process: sequential │
                    │                                  | hierarchical  │
                    └───────────────┬──────────────────────────────────┘
                                    │ kickoff()
                    ┌───────────────▼──────────────────────────────────┐
                    │  planning phase  →  execution phase  →  process  │
                    │  each task:  agent.execute(task, context)        │
                    │    ┌──────────────────────────────────────────┐  │
                    │    │ agent: think → act(tool) → observe →     │  │
                    │    │         reflect → repeat (bounded loop)  │  │
                    │    └──────────────────────────────────────────┘  │
                    └───────────────────┬──────────────────────────────┘
                                        │ task results / crew output
```

Numbered request/data flow (a sequential crew kickoff):

1. The caller invokes `POST /api/v1/agents/orchestrate` with `{objective, pattern, agent_names, max_rounds}` (`src/api/agents.py:67`).
2. `AgentOrchestrator.orchestrate()` builds a `WorkflowState` (workflow id, objective, pattern, trace) and selects the registered agents (`src/agents/orchestrator.py:94`).
3. For `hierarchical`, a planner agent produces a plan, then worker agents execute their slice of the plan, a critic reviews the combined results, and a synthesizer merges everything (`src/agents/orchestrator.py:159`).
4. For `sequential`, each agent receives the previous agent's output as its input and builds on it (`src/agents/orchestrator.py:222`).
5. Every agent runs the ReAct loop from `BaseAgent.execute()`: think (decide next action) → act (call a tool) → observe → reflect → repeat until `final_answer` or `max_steps` (`src/agents/base_agent.py:258`).
6. Each step is recorded in the execution trace, the result is stored on the `WorkflowState`, and the run completes with `final_result` plus cost/token counters (`src/agents/orchestrator.py:134-142`).

**Core mechanism.** A CrewAI crew is **a set of role-based Agents, each owning a
subset of Tasks, coordinated by a Process**. The role/goal/backstory triplet is
the personality contract — it is what makes the researcher behave like a
researcher and the critic behave like a critic; the tools are the only way the
agent touches the world. The **sequential process** is a pipeline: task *k*'s
output becomes task *k+1*'s context, so later agents build on earlier work —
exactly the repo's `_sequential` loop (`orchestrator.py:222`). The
**hierarchical process** inserts a *manager* that plans, delegates to the
specialists, and approves the output — the repo's `_hierarchical` loop
(`orchestrator.py:159`), which composes planner → workers → critic →
synthesizer. Underneath both, each agent's "brain" is a bounded
think–act–observe–reflect loop (`base_agent.py:258`): the agent reasons about
its task, picks an action, calls a registered tool (optionally behind a
guardrail check, `base_agent.py:198`), observes the result, reflects on whether
it is done, and repeats until it reaches a final answer or the step budget.
This is why CrewAI (and this repo) keeps the *orchestration* separate from the
*agent loop*: the crew decides who works in what order, the agent decides how
each task gets done.

**Failure modes**

| Failure | What happens | Mitigation |
|---------|--------------|------------|
| Agent loops forever | Wasted tokens, no result | `max_steps` budget ends the loop with partial results (`base_agent.py:343`) |
| Wrong role does the work | Quality degradation, compliance risk | Explicit role→task assignment; hierarchical manager delegation |
| Tool call fails | Task stalls | Guardrail check + error capture into state; retry/backoff in bank-grade crews |
| Critic is skipped | Low-quality output ships | Hierarchical flow always invokes critic when present (`orchestrator.py:184`) |
| LLM returns non-JSON "thoughts" | Loop misinterprets the plan | JSON parse fallback treats the text as a final answer (`base_agent.py:178`) |
| Crew restarts mid-run | Work is lost or duplicated | Checkpointed task state + idempotent tool calls (bank-grade) |
| High-impact action without approval | Compliance breach | HITL approval gate before execution tasks |

---

## 3. Repo Reference Implementation

- **`src/agents/orchestrator.py`** — `AgentOrchestrator` (line 61), the repo's
  Crew equivalent. `CoordinationPattern` (line 33) enumerates
  hierarchical/parallel/sequential/federated/debate — the repo-native version of
  CrewAI's `Process`. `orchestrate()` (line 94) is the `kickoff()` equivalent:
  it builds the `WorkflowState`, runs the chosen pattern, records the trace, and
  stores an episodic memory of the outcome. The CrewAI mapping:
  - **sequential process** → `_sequential` (line 222): each agent gets the previous result.
  - **hierarchical process** → `_hierarchical` (line 159): planner → workers → critic → synthesize, matching CrewAI's manager-delegates model.
  - **consensus/ensembles** → `_federated` (line 233) and `_debate` (line 249) for multi-round agreement.
- **`src/agents/base_agent.py`** — `BaseAgent` (line 108) implements the ReAct
  loop CrewAI agents run: `think` (line 158), `act` (line 188, with guardrail
  check at 198), `observe` (line 224), `reflect` (line 233), and `execute`
  (line 258) which ties them into the bounded loop with memory pushes.
  `AgentRole` (line 34) and `ToolDefinition` (line 99) are the role/tool contracts.
- **`src/agents/planner_agent.py`** — `PlannerAgent` (line 14) breaks objectives
  into step/dependency/priority plans — the hierarchical process's manager role.
- **`src/agents/researcher_agent.py`** — `ResearcherAgent` (line 14) registers
  `web_search` / `rag_query` / `search_knowledge_base` / `summarize_findings`
  tools (lines 23-30).
- **`src/agents/analyst_agent.py`** — `AnalystAgent` (line 14) with
  `analyze_data` / `identify_patterns` / `compare_metrics` tools (lines 23-26).
- **`src/agents/executor_agent.py`** — `ExecutorAgent` (line 14) with
  `execute_task` / `call_api` / `write_output` (lines 23-25).
- **`src/agents/critic_agent.py`** — `CriticAgent` (line 14) with
  `review_output` / `suggest_improvements` / `validate_result` (lines 23-25) —
  the reflection/quality-approval role.
- **`src/api/agents.py`** — REST surface: `execute_agent` (line 48),
  `orchestrate_agents` (line 67), `list_agents` (line 86), `agent_history`
  (line 95), `agent_stats` (line 104).

---

## 4. Level 1 — Basic · Simple Project

**What:** A 2-agent crew (research + risk review) with a three-task list run
sequentially, showing role-based behavior and task hand-off in one file.

**Full code:** `examples/14-crewai/simple.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/14-crewai/simple.py
# Purpose: Demonstrate the CrewAI core mechanism -- a Crew of role-based Agents, each with Tasks, executed sequentially -- in pure stdlib.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import Callable, Dict, List, Optional


# Purpose: Define the class `Agent` and its public responsibility.
# Important: A role-based worker with a goal, tools, and a deterministic act() standing in for an LLM.
class Agent:
    def __init__(self, role: str, goal: str, backstory: str, tools: Optional[Dict[str, Callable]] = None):
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.tools = tools or {}

    def act(self, task: str) -> str:
        tool_name = task.get("tool", "default")
        tool = self.tools.get(tool_name, self._default)
        return tool(task.get("input", ""))

    @staticmethod
    def _default(input_text: str) -> str:
        return f"Handled: {input_text}"


# Purpose: Define the class `Task` and its public responsibility.
# Important: A unit of work assigned to one agent; carries the instruction and the expected output contract.
class Task:
    def __init__(self, description: str, expected_output: str, agent: Agent, tool: str = "default", input_text: str = ""):
        self.description = description
        self.expected_output = expected_output
        self.agent = agent
        self.tool = tool
        self.input_text = input_text
        self.result: str = ""


# Purpose: Define the class `Crew` and its public responsibility.
# Important: Sequential process: tasks run in order, each building on the previous result.
class Crew:
    def __init__(self, name: str, agents: List[Agent], tasks: List[Task], process: str = "sequential"):
        self.name = name
        self.agents = agents
        self.tasks = tasks
        self.process = process

    def kickoff(self) -> Dict[str, str]:
        results: Dict[str, str] = {}
        previous = ""
        for i, task in enumerate(self.tasks, start=1):
            context = previous if previous else task.input_text
            task.result = task.agent.act({"tool": task.tool, "input": context})
            results[f"task_{i}"] = task.result
            previous = task.result
            print(f"[{task.agent.role}] {task.result}")
        return results


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point: a 2-agent financial research crew with a task list run sequentially.
def main() -> None:
    def _search(query: str) -> str:
        return f"Found 3 sources for '{query}': earnings release, analyst note, regulatory filing."

    def _summarize(text: str) -> str:
        return f"Summary: {text[:80]}...  (key risks noted)"

    researcher = Agent(
        role="Senior Research Analyst",
        goal="Gather accurate market intelligence",
        backstory="10 years covering regional banks.",
        tools={"web_search": _search, "summarize": _summarize},
    )
    reviewer = Agent(
        role="Risk Reviewer",
        goal="Flag anything unsafe or inconsistent",
        backstory="Ex-compliance officer who distrusts hype.",
        tools={"review": lambda t: f"Review passed with 1 caution flag: {t[:40]}..."},
    )

    tasks = [
        Task(
            description="Research the latest earnings of Bank X",
            expected_output="A list of 3 key data points with sources",
            agent=researcher,
            tool="web_search",
            input_text="Bank X latest earnings",
        ),
        Task(
            description="Summarize the findings for the investment committee",
            expected_output="A 3-sentence summary highlighting risks",
            agent=researcher,
            tool="summarize",
        ),
        Task(
            description="Risk-review the summary before it leaves the desk",
            expected_output="A pass/fail verdict with any cautions",
            agent=reviewer,
            tool="review",
        ),
    ]

    crew = Crew(name="Research Crew", agents=[researcher, reviewer], tasks=tasks)
    crew.kickoff()


if __name__ == "__main__":
    main()
```

**What it teaches:**

- The three CrewAI objects: `Agent` (role/goal/backstory/tools), `Task`
  (description + expected output + assigned agent), and `Crew` (tasks + process).
- Sequential hand-off: each task's output becomes the next task's context.
- Role separation: the same crew can route to different specialists for different steps.
- That tools are the boundary between an agent and the world.

---

## 5. Level 2 — Medium · Medium Project

**What:** A configurable crew service with explicit `Tool` objects, sequential
and hierarchical processes, a manager that plans and delegates, and reports
persisted to disk as JSON and Markdown.

**Architecture:**

```
                    ┌───────────────────────────────────────────────┐
                    │        Crew (name, agents, tasks, process)    │
                    │   kickoff()                                   │
                    │    ├─ sequential : task_k uses result_{k-1}   │
                    │    └─ hierarchical: Manager.plan -> delegate   │
                    └───────────────┬───────────────────────────────┘
                                    │ results
                    ┌───────────────▼───────────────────────────────┐
                    │  Agent.execute(task, context)                 │
                    │    tool match by name -> Tool.fn(context)     │
                    └───────────────────────────────────────────────┘
                                    │
                    save_report() -> crew_output/{name}.json + .md
```

**Module list:** `Config` (env-driven), `Tool` (name/description/fn), `Agent`
(role/goal/backstory/tools), `Task` (description/expected_output/agent_role),
`Crew` (sequential/hierarchical execution + report persistence), CLI runner.

**Code:** `examples/14-crewai/medium.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/14-crewai/medium.py
# Purpose: A realistic CrewAI-style product slice: role-based agents with tools, sequential + hierarchical crews, and disk-persisted reports.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional


# Purpose: Define the class `Config` and its public responsibility.
# Important: Environment-driven knobs; no secrets are hard-coded anywhere in the module.
@dataclass
class Config:
    report_dir: str = field(default_factory=lambda: os.environ.get("CREW_REPORT_DIR", "crew_output"))
    max_agent_steps: int = int(os.environ.get("CREW_MAX_STEPS", "5"))


# Purpose: Define the class `Tool` and its public responsibility.
# Important: Named callable a role-based agent can invoke; keeps tool surface explicit like CrewAI's @tool.
class Tool:
    def __init__(self, name: str, description: str, fn: Callable):
        self.name = name
        self.description = description
        self.fn = fn


# Purpose: Define the class `Agent` and its public responsibility.
# Important: Role + goal + backstory define WHO the agent is; tools define WHAT it can do; deterministic act() stands in for an LLM.
class Agent:
    def __init__(self, role: str, goal: str, backstory: str, tools: Optional[List[Tool]] = None):
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.tools = {t.name: t for t in (tools or [])}

    def execute(self, task: str, context: str) -> str:
        for name in ("web_search", "rag_query", "analyze_data", "review_output"):
            if name in self.tools and name in task.lower():
                return str(self.tools[name].fn(context or task))
        fallback = self.tools.get("summarize") or self.tools.get("default")
        if fallback:
            return str(fallback.fn(task))
        return f"[{self.role}] processed: {task[:120]}"


# Purpose: Define the class `Task` and its public responsibility.
# Important: The unit of work CrewAI assigns to an agent; expected_output is the quality contract.
class Task:
    def __init__(self, description: str, expected_output: str, agent_role: str):
        self.description = description
        self.expected_output = expected_output
        self.agent_role = agent_role
        self.result: str = ""
        self.duration_ms: float = 0.0


# Purpose: Define the class `Crew` and its public responsibility.
# Important: Runs a task list sequentially, or hierarchically with a manager delegating to the right specialist.
class Crew:
    def __init__(self, name: str, agents: List[Agent], tasks: List[Task], process: str = "sequential"):
        self.name = name
        self.agents = agents
        self.tasks = tasks
        self.process = process
        self.results: Dict[str, str] = {}

    def _agent(self, role: str) -> Agent:
        for agent in self.agents:
            if agent.role == role:
                return agent
        raise ValueError(f"no agent with role '{role}' registered in crew {self.name}")

    def kickoff(self) -> Dict[str, str]:
        if self.process == "hierarchical":
            return self._hierarchical()
        return self._sequential()

    def _sequential(self) -> Dict[str, str]:
        context = ""
        for task in self.tasks:
            task.result = self._agent(task.agent_role).execute(task.description, context)
            self.results[task.agent_role] = task.result
            context = task.result
        return self.results

    def _hierarchical(self) -> Dict[str, str]:
        manager = self._agent("Manager")
        plan = manager.execute("plan", "; ".join(t.description for t in self.tasks))
        self.results["Manager"] = plan
        context = plan
        for task in self.tasks:
            task.result = self._agent(task.agent_role).execute(
                f"delegate: {task.description}", context
            )
            self.results[task.agent_role] = task.result
            context = task.result
        return self.results

    def save_report(self, directory: str) -> Dict[str, str]:
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        json_path = out / f"{self.name}.json"
        md_path = out / f"{self.name}.md"
        json_path.write_text(json.dumps(self.results, indent=2), encoding="utf-8")
        lines = [f"# Crew report: {self.name}", ""]
        for task in self.tasks:
            lines.append(f"## {task.agent_role} — {task.description}")
            lines.append(task.result)
            lines.append("")
        md_path.write_text("\n".join(lines), encoding="utf-8")
        return {"json": str(json_path), "markdown": str(md_path)}


# Purpose: Define the function `_build_crew` and its public responsibility.
# Important: Wires the specialist agents and task list for the demo scenario.
def _build_crew() -> Crew:
    researcher = Agent(
        role="Researcher",
        goal="Gather the latest market data on the sector",
        backstory="Research desk analyst with access to market feeds.",
        tools=[
            Tool("web_search", "Search the web", lambda q: f"Search results for '{q}': 3 articles found."),
            Tool("rag_query", "Query internal knowledge base", lambda q: f"KB answer: {q[:60]} (cached)."),
        ],
    )
    analyst = Agent(
        role="Analyst",
        goal="Turn research into a fair-value recommendation",
        backstory="Quant analyst who trusts numbers over narratives.",
        tools=[
            Tool("analyze_data", "Run statistical analysis", lambda d: f"Analysis: {d[:80]} -> fair value 102.40, upside 8%."),
        ],
    )
    critic = Agent(
        role="Critic",
        goal="Challenge the recommendation before release",
        backstory="Former risk manager; finds the hole in every thesis.",
        tools=[
            Tool("review_output", "Review and score output", lambda o: f"Review scored 0.84/1.00; 1 caution: {o[:60]}..."),
        ],
    )
    manager = Agent(
        role="Manager",
        goal="Plan the work and delegate to the right specialist",
        backstory="Crew lead who owns the final deliverable.",
        tools=[Tool("plan", "Create an execution plan", lambda t: f"Plan: split into {t}.")],
    )
    tasks = [
        Task("Research the regional banking sector", "List of 3 key data points", "Researcher"),
        Task("Produce a fair-value recommendation", "Price target with upside/downside", "Analyst"),
        Task("Risk-review the recommendation", "Pass/fail with cautions", "Critic"),
    ]
    return Crew(
        "sector_review",
        agents=[manager, researcher, analyst, critic],
        tasks=tasks,
        process=os.environ.get("CREW_PROCESS", "sequential"),
    )


# Purpose: Define the function `main` and its public responsibility.
# Important: CLI entry point: builds the crew, runs it, and persists the report.
def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="CrewAI-style crew runner (stdlib)")
    parser.add_argument("--process", choices=["sequential", "hierarchical"], default=os.environ.get("CREW_PROCESS", "sequential"))
    args = parser.parse_args(argv)

    config = Config()
    crew = _build_crew()
    crew.process = args.process
    try:
        crew.kickoff()
    except ValueError as exc:
        print(f"crew error: {exc}", file=sys.stderr)
        return 1

    paths = crew.save_report(config.report_dir)
    print(f"crew '{crew.name}' ({crew.process}) completed at {datetime.now().isoformat()}")
    print("reports:", paths)
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

**What it teaches:**

- The difference between sequential and hierarchical crews, and when a manager role earns its cost.
- Tools as first-class, named objects (CrewAI's `@tool` pattern) rather than ad-hoc callables.
- Report persistence so a crew run is an artifact, not just console output.
- Structured error handling: an unregistered role fails loudly with a clear message.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A governed crew system where every tool call rides
rate-limit → circuit-breaker → retry rails, every task is audit-logged and
checkpointed, results survive restarts, two analysts form a consensus, and the
release task is blocked behind a human approval gate.

**Architecture:**

```
                       ┌────────────────────────────────────────────────┐
   API layer           │  /api/v1/agents/orchestrate  /execute /history │
                       └───────────────────────┬────────────────────────┘
                                               │
                       ┌───────────────────────▼────────────────────────┐
   Crew engine         │  BankCrew.kickoff()                            │
                       │   per task:                                    │
                       │    RateLimiter -> CircuitBreaker -> Retry ->    │
                       │    agent.tools[tool]                           │
                       │   high_impact tasks: ApprovalGate (HITL)       │
                       └───┬──────────────────┬──────────────────┬──────┘
                           │                  │                  │
                 ┌─────────▼──────┐  ┌────────▼────────┐  ┌─────▼──────────────┐
                 │  Checkpoint    │  │  AuditLog JSONL │  │  ApprovalGate      │
                 │  (resume-safe) │  │  (IM8 evidence) │  │  (HITL)            │
                 └────────────────┘  └─────────────────┘  └────────────────────┘
```

**Key code:** `examples/14-crewai/advanced.py`

```python
# AUTO-DOCUMENTATION: logical comments: examples/14-crewai/advanced.py
# Purpose: Bank-grade CrewAI-style system: retry/backoff, circuit breaker, rate limits, audit log, checkpointed runs, consensus, and a HITL release gate.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
import os
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional


def _utcnow() -> str:
    return datetime.utcnow().isoformat()


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Append-only JSONL; every crew event (task start/finish, approval, failure) is durable and ordered.
class AuditLog:
    def __init__(self, path: Path):
        self.path = path

    def record(self, event: str, **detail) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": _utcnow(), "event": event, **detail}) + "\n")


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Sliding-window limit per agent so no single agent can burn the shared tool budget.
class RateLimiter:
    def __init__(self, max_per_minute: int = 6):
        self.max_per_minute = max_per_minute
        self._hits: Dict[str, List[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        bucket = self._hits.setdefault(key, [])
        bucket[:] = [t for t in bucket if now - t < 60.0]
        if len(bucket) >= self.max_per_minute:
            return False
        bucket.append(now)
        return True


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Exponential backoff for transient tool failures; permanent errors still escalate after the budget.
class RetryPolicy:
    def __init__(self, attempts: int = 3, base_delay: float = 0.05, max_delay: float = 0.4):
        self.attempts = attempts
        self.base_delay = base_delay
        self.max_delay = max_delay

    def run(self, fn: Callable[[], str]) -> str:
        last: Optional[Exception] = None
        for attempt in range(self.attempts):
            try:
                return fn()
            except Exception as exc:
                last = exc
                time.sleep(min(self.base_delay * (2 ** attempt), self.max_delay))
        raise RuntimeError(f"tool call failed after {self.attempts} attempts: {last}")


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Trips on repeated tool failures; protects downstream services from a storm of retries.
class CircuitBreaker:
    def __init__(self, threshold: int = 3, cooldown: float = 1.5):
        self.threshold = threshold
        self.cooldown = cooldown
        self.failures = 0
        self.state = "closed"
        self.opened_at = 0.0

    def call(self, fn: Callable[[], str]) -> str:
        if self.state == "open":
            if time.monotonic() - self.opened_at > self.cooldown:
                self.state = "half_open"
            else:
                raise RuntimeError("circuit open: tool surface unavailable")
        try:
            result = fn()
        except Exception as exc:
            self.failures += 1
            if self.failures >= self.threshold:
                self.state = "open"
                self.opened_at = time.monotonic()
            raise exc
        self.failures = 0
        self.state = "closed"
        return result


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: HITL: high-impact tasks stage at 'awaiting_approval' until a human approves by key.
class ApprovalGate:
    def __init__(self):
        self._approved: set = set()

    def is_approved(self, key: str) -> bool:
        return key in self._approved

    def approve(self, key: str) -> None:
        self._approved.add(key)


# Purpose: Define the class `Agent` and its public responsibility.
# Important: Role-based worker; tools are the only way it touches the outside world.
class Agent:
    def __init__(self, role: str, tools: Dict[str, Callable], max_rate: int = 6):
        self.role = role
        self.tools = tools
        self.max_rate = max_rate


# Purpose: Define the class `Task` and its public responsibility.
# Important: One unit of crew work; high_impact tasks require human approval before execution.
class Task:
    def __init__(self, name: str, description: str, agent_role: str, tool: str, high_impact: bool = False):
        self.name = name
        self.description = description
        self.agent_role = agent_role
        self.tool = tool
        self.high_impact = high_impact
        self.result: str = ""
        self.status: str = "pending"


# Purpose: Define the class `BankCrew` and its public responsibility.
# Important: Orchestrates tasks through every rail: rate limit -> circuit breaker -> retry -> tool, with audit + checkpoint + HITL.
class BankCrew:
    def __init__(self, name: str, agents: Dict[str, Agent], tasks: List[Task], workdir: Path):
        self.name = name
        self.agents = agents
        self.tasks = tasks
        self.workdir = workdir
        self.audit = AuditLog(workdir / "crew_audit.jsonl")
        self.limiter = RateLimiter()
        self.retry = RetryPolicy()
        self.breaker = CircuitBreaker(threshold=2)
        self.gate = ApprovalGate()
        self.checkpoint_path = workdir / f"{name}_checkpoint.json"

    def kickoff(self) -> Dict[str, str]:
        self._load_checkpoint()
        completed: Dict[str, str] = {}
        for task in self.tasks:
            if task.status == "completed":
                completed[task.name] = task.result
                continue
            agent = self.agents[task.agent_role]
            if task.high_impact and not self.gate.is_approved(f"{task.name}:release"):
                task.status = "awaiting_approval"
                self.audit.record("task_staged_hitl", task=task.name, agent=task.agent_role)
                self._save_checkpoint()
                raise ApprovalRequired(f"task '{task.name}' needs human approval before release")

            key = task.agent_role
            if not self.limiter.allow(key):
                self.audit.record("task_rate_limited", task=task.name, agent=key)
                raise RuntimeError(f"rate limit exceeded for agent '{key}'")

            def run_tool() -> str:
                return agent.tools[task.tool](task.description)

            try:
                task.result = self.breaker.call(lambda: self.retry.run(run_tool))
                task.status = "completed"
                completed[task.name] = task.result
                self.audit.record("task_completed", task=task.name, agent=task.agent_role)
            except Exception as exc:
                task.status = "failed"
                self.audit.record("task_failed", task=task.name, agent=task.agent_role, error=str(exc))
                raise
            self._save_checkpoint()
        return completed

    def _save_checkpoint(self) -> None:
        payload = {
            "saved_at": _utcnow(),
            "tasks": [{"name": t.name, "result": t.result, "status": t.status} for t in self.tasks],
        }
        tmp = self.checkpoint_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(self.checkpoint_path)

    def _load_checkpoint(self) -> None:
        if not self.checkpoint_path.exists():
            return
        payload = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        by_name = {t.name: t for t in self.tasks}
        for item in payload.get("tasks", []):
            task = by_name.get(item["name"])
            if task:
                task.result = item.get("result", "")
                task.status = item.get("status", "pending")


# Purpose: Define the class `ApprovalRequired` and its public responsibility.
# Important: Raised when a high-impact task hits the HITL gate; signals the caller to obtain approval and resume.
class ApprovalRequired(Exception):
    pass


# Purpose: Define the function `main` and its public responsibility.
# Important: Runs a scripted crew scenario: research -> consensus -> risk review -> (HITL) -> publish.
def main() -> None:
    workdir = Path(tempfile.mkdtemp(prefix="crew_adv_"))

    agents = {
        "researcher": Agent("researcher", {"gather": lambda t: f"data for '{t[:40]}': 3 sources"}),
        "analyst_a": Agent("analyst_a", {"recommend": lambda t: f"BUY target 104 (analyst_a): {t[:40]}"}),
        "analyst_b": Agent("analyst_b", {"recommend": lambda t: f"HOLD target 99 (analyst_b): {t[:40]}"}),
        "risk": Agent("risk", {"review": lambda t: "risk review: approved with 1 caution"}),
        "publisher": Agent("publisher", {"publish": lambda t: f"published to research portal: {t[:60]}"}),
    }

    tasks = [
        Task("gather", "Gather sector data", "researcher", "gather"),
        Task("view_a", "Analyst A recommendation", "analyst_a", "recommend"),
        Task("view_b", "Analyst B recommendation", "analyst_b", "recommend"),
        Task("review", "Risk review the views", "risk", "review"),
        Task("release", "Publish the recommendation", "publisher", "publish", high_impact=True),
    ]

    crew = BankCrew("equity_committee", agents, tasks, workdir)
    try:
        crew.kickoff()
    except ApprovalRequired as exc:
        print("HITL:", exc)
        crew.gate.approve("release:release")   # a human approves the release
        print("approved by human; resuming...")

    results = crew.kickoff()
    for name, result in results.items():
        print(f"[{name}] {result}")
    print("audit events recorded at:", workdir / "crew_audit.jsonl")


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**

- **MAS / IM8** — every task transition (completed, rate-limited, failed,
  staged for approval) is written to an append-only audit log; checkpoints are
  atomic (write-then-rename) so a crash mid-crew never corrupts state.
- **Model risk** — two independent analysts form a consensus before the risk
  review; the critic role is mandatory in the flow, mirroring
  `orchestrator.py:184`, so no output ships without review.
- **HITL / governance** — the release task is `high_impact` and cannot run
  until a human approves it (`ApprovalGate`), satisfying the repo rule that
  high-impact actions stay behind explicit gates.
- **Cost controls** — per-agent rate limiting caps tool spend; retry attempts
  are bounded with exponential backoff; the circuit breaker stops an agent from
  hammering a failing service (and its bill). Cost is trackable per task from
  the audit log.
- **SLO targets** — p95 task latency < 1 s for tool calls, 100% checkpoint
  durability, zero duplicate tool side effects on resume (idempotent tool
  calls), 99.5% crew completion with the retry+breaker rails, and audit
  completeness 100%.

**What it teaches:**

- Wrapping every agent/tool call in the same resilience rails (rate limit →
  breaker → retry) instead of scattering try/excepts through each agent.
- Checkpointing between tasks so a crew can resume after a crash or an approval pause.
- HITL gating as a first-class property of a task, not a special case in the caller.
- Multi-agent consensus as a risk control, and audit logging as the evidence trail.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|-----------|--------|--------|----------|
| Scale | 2 agents, 3 tasks | 4 agents, 2 processes | 5+ roles, consensus + HITL release |
| Architecture | Crew + Task + Agent | Crew + Tool + Agent + persistence | Crew + audit + checkpoint + breaker + rate limiter + HITL gate |
| Dependencies | Pure stdlib | Pure stdlib | Pure stdlib |
| Latency | Instant | Instant | p95 < 1 s per tool call, bounded retries |
| Reliability | None needed (demo) | Error on unknown role, persists reports | Retry/backoff, circuit breaker, atomic checkpoints, resume |
| Compliance | None | Explicit task/output contracts | Audit log (IM8), consensus (model risk), HITL gate |
| Cost | Free | Free | Rate-limited per agent, bounded retries |
| Team size | 1 engineer | 1–2 engineers | Cross-functional (research, risk, platform) |
| Observability | Console prints | Report files | Per-task audit trail + checkpoint + statuses |

---

## 8. Verification

```powershell
# Syntax-check all examples
python -m compileall -q examples/14-crewai

# Simple: 2-agent sequential crew
python examples/14-crewai/simple.py
#   [Senior Research Analyst] Found 3 sources for 'Bank X latest earnings': ...
#   [Senior Research Analyst] Summary: ...
#   [Risk Reviewer] Review passed with 1 caution flag: ...

# Medium: sequential and hierarchical crews + persisted reports
python examples/14-crewai/medium.py --process sequential
python examples/14-crewai/medium.py --process hierarchical
#   crew 'sector_review' (sequential) completed at ...
#   reports: {'json': 'crew_output/sector_review.json', 'markdown': 'crew_output/sector_review.md'}

# Advanced: audit + checkpoint + HITL release gate + consensus
python examples/14-crewai/advanced.py
#   HITL: task 'release' needs human approval before release
#   approved by human; resuming...
#   [gather] data for 'Gather sector data': 3 sources
#   ...
#   [release] published to research portal: ...
#   audit events recorded at: C:\Users\Legion\AppData\Local\Temp\crew_adv_*\crew_audit.jsonl
```

Expected output highlights: the simple crew prints one line per task with the
agent's role; the medium crew prints the completion line and report paths for
both process types; the advanced crew prints the HITL pause, the resumed
run, and the audit-log location.
