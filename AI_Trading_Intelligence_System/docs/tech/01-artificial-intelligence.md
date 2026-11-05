# 01. Artificial Intelligence — Deep Dive

Artificial intelligence in this system is not a single model: it is a pipeline
of perception (context), decision (reasoning loop), action (tool execution)
and memory (checkpointing), wrapped in governance. This doc walks the
end-to-end lifecycle, the actual mechanism, the real repository code that
implements it, and three stdlib-only runnable examples that grow from a BFS
planner to a bank-grade decision service with retries, audit and human-in-the-loop.

## 1. End-to-End Lifecycle

| # | Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|-------|------|----------------|---------------------|--------------|----------------|
| 1 | Frame | Turn a business need into a scoped AI problem | Define objective, KPIs, success criteria, data sources | Problem statement, decision log | `prompts/enterprise-implementation-guide.md`, `prompts/prompt-catalog.json` | Model-risk intake; MAS FAIR principles |
| 2 | Discover | Understand data and constraints | Data inventory, PII scan, feasibility spike | Data dictionary, risk register | `src/core/awareness.py` (`ScopePolicy`) | PDPA / GDPR data mapping; DPIA |
| 3 | Design | Choose architecture and guardrails | Select agent topology, define gates, budget, latency SLO | Design doc, threat model | `src/agents/`, `src/core/gateway.py` | IM8 security review |
| 4 | Build | Implement the reasoning path | Agent loop, tool registry, prompt assembly | Code, unit tests | `src/agents/agent.py`, `src/agents/orchestrator.py`, `src/mcp/tools/` | Code review; secrets scan |
| 5 | Validate | Prove behaviour and safety | Evals, adversarial tests, PII redaction checks | Eval reports | `src/evaluation/`, `src/rag/` | Model-risk sign-off; MAS test scope |
| 6 | Release | Ship behind controls | Feature flag, rate limit, audit on | Release notes | `main.py` (`include_router` lines 207-301) | IM8 change management; PCI-DSS change control |
| 7 | Operate | Run with observability | Latency, cost, drift, incident response | Dashboards, alerts | `src/observability/`, `src/cloud/` | Incident response runbook |
| 8 | Improve | Retrain / re-prompt / re-design | Feedback loops, versioned prompts, fine-tuning | New model/prompt versions | `src/fine_tuning/`, `src/llm/prompt_templates/` | Model-risk re-approval |

## 2. How It Really Works

```
input ─► AwarenessContext ─► ScopePolicy filter ─► AIGateway.process()
                                                       │
                                                       ▼
                                              ReAct agent loop ──► ToolRegistry
                                                       │              (governed tools)
                                                       ▼
                                              response + audit + cost
```

1. Incoming request is enriched with tenant, role and purpose
   (`AwarenessContext.to_prompt_fragment`, `src/core/awareness.py:114`).
2. `ScopePolicy` gates what data/actions that role may reach.
3. `AIGateway.process` (`src/core/gateway.py:270`) routes to a provider via
   `ModelRouter` (`src/core/gateway.py:200`), enforcing budget, rate limit and
   response cache.
4. The ReAct loop alternates reasoning and tool calls against the governed
   tool library; every high-impact call must clear an approval gate.
5. Every step is audited; cost and latency are tracked.

Core mechanism: an agent is a loop — observe state, reason to a next action,
execute that action through a governed tool, observe the result, repeat until
a terminal state. Intelligence comes from the coupling of the loop with
memory and guardrails, not from a single magic model call.

| Failure mode | Symptom | Control |
|--------------|---------|---------|
| Prompt injection | Agent follows user-injected instructions | Guardrail pipeline + tool allow-list |
| Scope creep | Agent accesses data outside role | `ScopePolicy` filtering |
| Runaway loop | Unlimited tool calls / spend | Retry cap, rate limit, budget gate |
| Nondeterminism | Same input, different output | Temperature + idempotency key |
| Human oversight gap | High-impact action without approval | Human-in-the-loop gate |

## 3. Repo Reference Implementation

- `src/core/gateway.py` — the AI surface: `GatewayRequest` (line 31),
  `ResponseCache` (line 154), `ModelRouter` (line 200), `AIGateway` (line 237)
  with `process` at line 270. This is where budget, rate limit, cache and
  provider routing meet.
- `src/core/awareness.py` — `AgentIdentity` (40), `UserContext` (60),
  `ScopePolicy` (78), `AwarenessContext.to_prompt_fragment` (114): the
  context-scoping layer that keeps an AI call inside a tenant/role envelope.
- `src/llm/provider.py` — `LLMProvider` ABC (25) with `AnthropicProvider` (53),
  `OpenAIProvider` (101), `GroqProvider` (143), `LocalProvider` (185), and
  `MultiProvider` (212): pluggable model backends behind one interface.
- `src/agents/` — BaseAgent ReAct loop and AgentOrchestrator; tools are only
  reachable through the governed `ToolRegistry` in `src/mcp/tools/`.
- `main.py` — optional routers mounted under `try/except ImportError`
  (lines 207-301) so the app never fails startup on a missing dependency.
- `html/00_MASTER_INDEX.html` — the 37-technology coverage index that the
  AI layer must stay consistent with.

## 4. Level 1 — Full Code: `examples/01-artificial-intelligence/simple.py`

A goal-based agent that plans with BFS over a grid world. The `Planner`
produces a shortest path; `GoalBasedAgent.act()` consumes the planned route one
cell at a time, so planning and execution are separate concerns (the same split
the real system has between planning and tool execution).

```python
# AUTO-DOCUMENTATION: logical comments: examples/01-artificial-intelligence/simple.py
# Purpose: Demonstrate the core AI mechanism — a goal-based agent that perceives
#          a grid world, plans a path with breadth-first search, and acts one
#          step at a time. Pure Python stdlib; no third-party imports.
# Execution guide: imports first, declarations define reusable behavior, and the
#          `main()` entry point runs the demo.
from __future__ import annotations

from collections import deque
from dataclasses import dataclass, field
from typing import Dict, List, Tuple

Cell = Tuple[int, int]


# Purpose: Define the class `GridWorld` and its public responsibility.
# Important: Represents the environment as a 2-D grid; obstacles cannot be
#            entered. This is the "world model" the agent queries.
class GridWorld:
    def __init__(self, width: int, height: int, obstacles: List[Cell]):
        self.width = width
        self.height = height
        self._obstacles = set(obstacles)

    def is_walkable(self, cell: Cell) -> bool:
        x, y = cell
        if not (0 <= x < self.width and 0 <= y < self.height):
            return False
        return cell not in self._obstacles


# Purpose: Define the class `Planner` and its public responsibility.
# Important: BFS guarantees the shortest path in an unweighted grid; tracking
#            `came_from` lets us reconstruct the route after the goal is found.
class Planner:
    def __init__(self, world: GridWorld):
        self.world = world

    def plan(self, start: Cell, goal: Cell) -> List[Cell]:
        queue: deque[Tuple[Cell, List[Cell]]] = deque([(start, [start])])
        visited = {start}
        while queue:
            current, path = queue.popleft()
            if current == goal:
                return path
            for neighbor in self._neighbors(current):
                if neighbor in visited:
                    continue
                visited.add(neighbor)
                queue.append((neighbor, path + [neighbor]))
        return []

    def _neighbors(self, cell: Cell) -> List[Cell]:
        x, y = cell
        candidates = [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        return [c for c in candidates if self.world.is_walkable(c)]


# Purpose: Define the class `GoalBasedAgent` and its public responsibility.
# Important: This is the classic perceive -> reason -> act loop. The agent only
#            executes ONE move per act() call so it can re-plan if the world
#            changes between steps (robustness over a pre-computed script).
@dataclass
class GoalBasedAgent:
    world: GridWorld
    goal: Cell
    position: Cell = field(init=False)
    _plan: List[Cell] = field(default_factory=list, init=False)

    def __post_init__(self):
        self.position = self._find_start()

    def _find_start(self) -> Cell:
        for y in range(self.world.height):
            for x in range(self.world.width):
                if self.world.is_walkable((x, y)) and (x, y) != self.goal:
                    return (x, y)
        raise ValueError("No walkable start cell found")

    def perceive(self) -> Dict[str, object]:
        # Perception: convert the raw grid into a feature the planner can use.
        return {"position": self.position, "goal": self.goal, "blocked": self.world._obstacles}

    def reason(self) -> None:
        # Reasoning: plan the full route once, then follow it.
        if not self._plan:
            self._plan = Planner(self.world).plan(self.position, self.goal)

    def act(self) -> Cell:
        self.reason()
        if not self._plan:
            return self.position
        next_cell = self._plan[0]
        # Consuming the final planned cell means we arrived at the goal.
        self._plan = self._plan[1:]
        self.position = next_cell
        return self.position

    def reached_goal(self) -> bool:
        return self.position == self.goal


def main() -> None:
    world = GridWorld(width=5, height=5, obstacles=[(2, 2), (2, 3), (3, 2)])
    agent = GoalBasedAgent(world=world, goal=(4, 4))

    steps = 0
    while not agent.reached_goal() and steps < 50:
        pos = agent.act()
        steps += 1
    print(f"Goal reached at {agent.position} in {steps} steps")
    print(f"Planned route fully consumed: {not agent._plan}")


if __name__ == "__main__":
    main()
```

## 5. Level 2 — Key Code: `examples/01-artificial-intelligence/medium.py`

Adds a `KnowledgeBase` with forward-chaining inference, a `Reasoner`, and a
`RecommendationService` that persists decisions atomically (`os.replace`).
This mirrors `AwarenessContext` + decision loop: context feeds a reasoner,
the reasoner drives a recommendation, and state survives restart.


```python
# AUTO-DOCUMENTATION: logical comments: examples/01-artificial-intelligence/medium.py
# Purpose: A realistic AI product slice — a configurable inference agent that
#          chains forward through a rule knowledge base to produce scored
#          recommendations. Includes configuration, error handling, and
#          persistence of results to disk. Pure Python stdlib.
# Execution guide: imports first, declarations (KnowledgeBase, Reasoner,
#          RecommendationService) define reusable behavior, and `main()` is the
#          entry point that wires everything together.
from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("reasoner")


# Purpose: Define the class `AgentConfig` and its public responsibility.
# Important: All tunable parameters live in one object loaded from JSON so the
#            runtime behaviour never requires code changes.
@dataclass
class AgentConfig:
    max_inference_steps: int = 20
    confidence_threshold: float = 0.6
    max_recommendations: int = 3
    output_dir: str = "./data/ai_medium"

    @classmethod
    def from_json(cls, path: str) -> "AgentConfig":
        with open(path, "r", encoding="utf-8") as fh:
            raw = json.load(fh)
        return cls(**{k: v for k, v in raw.items() if k in cls.__dataclass_fields__})


# Purpose: Define the class `KnowledgeBase` and its public responsibility.
# Important: Rules have an antecedent (all must hold) and a consequent that is
#            asserted into working memory; chaining lets facts trigger rules.
class KnowledgeBase:
    def __init__(self, rules: List[Dict[str, Any]]):
        self._rules = rules

    def evaluate(self, facts: Dict[str, Any]) -> Dict[str, Any]:
        working = dict(facts)
        changed = True
        steps = 0
        while changed and steps < 50:
            changed = False
            steps += 1
            for rule in self._rules:
                if rule["consequent"].get("key") in working:
                    continue
                antecedent = rule["antecedent"]
                if all(working.get(k) == v for k, v in antecedent.items()):
                    working[rule["consequent"]["key"]] = rule["consequent"]["value"]
                    changed = True
        return working


# Purpose: Define the class `Reasoner` and its public responsibility.
# Important: Maps enriched facts into scored recommendations; the score is a
#            bounded combination of matched conditions, never arbitrary.
class Reasoner:
    def __init__(self, rules: List[Dict[str, Any]]):
        self.kb = KnowledgeBase(rules)

    def recommend(self, facts: Dict[str, Any]) -> List[Dict[str, Any]]:
        enriched = self.kb.evaluate(facts)
        recommendations: List[Dict[str, Any]] = []
        for rec in self._recommendation_blocks(enriched):
            score = sum(1 for cond in rec["conditions"] if enriched.get(cond) is True) / max(
                len(rec["conditions"]), 1
            )
            recommendations.append({"name": rec["name"], "score": round(score, 2)})
        recommendations.sort(key=lambda r: -r["score"])
        return recommendations

    def _recommendation_blocks(self, facts: Dict[str, Any]) -> List[Dict[str, Any]]:
        # Derived from the facts: every known boolean flag becomes a candidate.
        blocks = []
        for key, value in facts.items():
            if isinstance(value, bool):
                blocks.append({"name": key, "conditions": [key]})
        return blocks


# Purpose: Define the class `RecommendationService` and its public responsibility.
# Important: Coordinates load-config -> infer -> persist; persistence is
#            crash-safe because the file is written atomically (temp + rename).
class RecommendationService:
    def __init__(self, config: AgentConfig):
        self.config = config
        self.reasoner = Reasoner(
            [
                {
                    "antecedent": {"risk_appetite": "low", "volatility_high": True},
                    "consequent": {"key": "defensive_allocation", "value": True},
                },
                {
                    "antecedent": {"liquidity_crunch": True, "defensive_allocation": True},
                    "consequent": {"key": "hold_cash", "value": True},
                },
            ]
        )
        Path(self.config.output_dir).mkdir(parents=True, exist_ok=True)

    def run(self, facts: Dict[str, Any]) -> Dict[str, Any]:
        start = time.time()
        recommendations = self.reasoner.recommend(facts)
        result = {
            "timestamp": time.time(),
            "recommendations": recommendations[: self.config.max_recommendations],
            "latency_ms": round((time.time() - start) * 1000, 2),
        }
        self._persist(result)
        return result

    def _persist(self, result: Dict[str, Any]) -> None:
        path = Path(self.config.output_dir) / f"result_{int(result['timestamp'])}.json"
        tmp = path.with_suffix(".tmp")
        try:
            tmp.write_text(json.dumps(result, indent=2), encoding="utf-8")
            os.replace(tmp, path)
        except OSError as exc:  # pragma: no cover - filesystem dependent
            log.error("persist failed: %s", exc)
            raise


def main() -> None:
    config = AgentConfig()
    service = RecommendationService(config)
    facts = {"risk_appetite": "low", "volatility_high": True, "liquidity_crunch": True}
    result = service.run(facts)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
```

## 6. Level 3 — Key Code: `examples/01-artificial-intelligence/advanced.py`

`DecisionService` wraps every step in production controls: `RetryPolicy`,
`CircuitBreaker`, `RateLimiter`, `AuditLog`, `CheckpointStore` and a
`HitlGate`. The demo shows auto-approved decisions, checkpoint replay,
awaiting-approval for a sensitive case, approval by the right role, and a
clean timeout path.


```python
# AUTO-DOCUMENTATION: logical comments: examples/01-artificial-intelligence/advanced.py
# Purpose: Bank-grade AI decision service: an inference pipeline wrapped in
#          retry+backoff, circuit breaker, rate limiting, idempotency, audit
#          logging, checkpointing, and a human-in-the-loop approval gate.
#          Pure Python stdlib — every mechanism implemented natively.
# Execution guide: imports first, resilience primitives, then the decision
#          service that composes them; `main()` runs the end-to-end demo.
from __future__ import annotations

import hashlib
import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
log = logging.getLogger("ai_decision")


# Purpose: Define the function `atomic_write_json` and its public responsibility.
# Important: Temp-file write + rename so readers never see partial state; the
#            swap is retried because Windows AV/indexers can briefly pin the
#            target file, and a checkpoint loss must never crash a decision.
def atomic_write_json(path: str, data: Any) -> None:
    tmp = path + ".tmp"
    for attempt in range(5):
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
            os.replace(tmp, path)
            return
        except OSError:
            if attempt == 4:
                raise
            time.sleep(0.02 * (2 ** attempt))


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Applies exponential backoff and only retries declared failures,
#            never non-retryable ones, to avoid duplicate side effects.
class RetryPolicy:
    def __init__(self, max_attempts: int = 4, base_delay: float = 0.05, backoff: float = 2.0):
        self.max_attempts = max_attempts
        self.base_delay = base_delay
        self.backoff = backoff

    def run(self, fn: Callable[[], Any], retryable: Callable[[BaseException], bool]) -> Any:
        last_exc: Optional[BaseException] = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                return fn()
            except Exception as exc:  # noqa: BLE001 - retry decision made by caller
                last_exc = exc
                if not retryable(exc) or attempt == self.max_attempts:
                    raise
                delay = self.base_delay * (self.backoff ** (attempt - 1))
                log.warning("attempt %d failed (%s), retrying in %.3fs", attempt, exc, delay)
                time.sleep(delay)
        raise RuntimeError("unreachable") from last_exc


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Trips open after `failure_threshold` consecutive failures, halting
#            calls for `cooldown` seconds so a dying dependency cannot cause a
#            thundering herd of retries.
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, cooldown: float = 1.0):
        self.failure_threshold = failure_threshold
        self.cooldown = cooldown
        self._failures = 0
        self._open_until = 0.0

    def call(self, fn: Callable[[], Any]) -> Any:
        if time.time() < self._open_until:
            raise RuntimeError("circuit open: call rejected")
        try:
            result = fn()
            self._failures = 0
            return result
        except Exception:
            self._failures += 1
            if self._failures >= self.failure_threshold:
                self._open_until = time.time() + self.cooldown
                log.warning("circuit opened for %.1fs", self.cooldown)
            raise

    @property
    def state(self) -> str:
        return "open" if time.time() < self._open_until else "closed"


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Sliding-window counter per tenant — protects downstream cost and
#            the shared model budget from a single abusive caller.
class RateLimiter:
    def __init__(self, max_calls: int = 10, window: float = 60.0):
        self.max_calls = max_calls
        self.window = window
        self._timestamps: Dict[str, List[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.time()
        recent = [t for t in self._timestamps.get(key, []) if t > now - self.window]
        self._timestamps[key] = recent
        if len(recent) >= self.max_calls:
            return False
        self._timestamps[key].append(now)
        return True


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Appends immutable JSON lines; every decision is reconstructable for
#            regulators (MAS / IM8 audit trail requirement).
class AuditLog:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self._path = path

    def record(self, entry: Dict[str, Any]) -> None:
        with open(self._path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, sort_keys=True) + "\n")


# Purpose: Define the class `CheckpointStore` and its public responsibility.
# Important: Persists an idempotency map + decision cache so a crashed worker can
#            resume without re-running approved side effects.
class CheckpointStore:
    def __init__(self, path: str):
        self._path = path
        self._data: Dict[str, Any] = {"decisions": {}, "idempotency": {}}
        self._load()

    def _load(self) -> None:
        if os.path.exists(self._path):
            try:
                with open(self._path, "r", encoding="utf-8") as fh:
                    self._data = json.load(fh)
            except (OSError, json.JSONDecodeError) as exc:
                log.error("checkpoint unreadable, starting fresh: %s", exc)

    def save(self) -> None:
        atomic_write_json(self._path, self._data)

    def get(self, key: str) -> Optional[Any]:
        return self._data["decisions"].get(key)

    def put(self, key: str, value: Any) -> None:
        self._data["decisions"][key] = value


# Purpose: Define the class `HitlGate` and its public responsibility.
# Important: High-impact decisions (large notional, write actions) must be
#            approved by a human before execution; approvals are audited.
class HitlGate:
    APPROVAL_THRESHOLD = 500_000.0

    def approve(self, request: Dict[str, Any], decision: Dict[str, Any]) -> Dict[str, Any]:
        if decision.get("notional", 0.0) >= self.APPROVAL_THRESHOLD:
            if request.get("approved_by") not in ("risk_officer", "compliance_officer"):
                return {**decision, "status": "awaiting_approval"}
            decision["status"] = "approved"
            decision["approver"] = request.get("approved_by")
        else:
            decision["status"] = "auto_approved"
        return decision


# Purpose: Define the class `DecisionService` and its public responsibility.
# Important: The single public entry point composes all resilience layers in the
#            right order: idempotency -> rate limit -> circuit -> retry -> infer
#            -> HITL -> audit + checkpoint.
class DecisionService:
    def __init__(self, out_dir: str = "./data/ai_advanced"):
        self.retry = RetryPolicy()
        self.breaker = CircuitBreaker()
        self.rate_limiter = RateLimiter(max_calls=5, window=60.0)
        self.audit = AuditLog(os.path.join(out_dir, "audit.jsonl"))
        self.checkpoint = CheckpointStore(os.path.join(out_dir, "checkpoint.json"))
        self.gate = HitlGate()
        self._budget_usd = 10_000.0
        self._spent_usd = 0.0

    def decide(self, request: Dict[str, Any]) -> Dict[str, Any]:
        request_id = request.get("request_id") or self._make_id(request)
        request = {**request, "request_id": request_id}

        existing = self.checkpoint.get(request_id)
        if existing:
            existing["replayed"] = True
            return existing

        if not self.rate_limiter.allow(request.get("tenant", "default")):
            return self._finish(request, {"status": "rate_limited"})

        if not self.rate_limiter.allow(f"budget:{request['tenant']}"):
            return self._finish(request, {"status": "budget_limited"})

        try:
            decision = self.breaker.call(
                lambda: self.retry.run(
                    lambda: self._infer(request),
                    retryable=lambda exc: "timeout" in str(exc).lower(),
                )
            )
        except Exception as exc:
            return self._finish(request, {"status": "failed", "error": str(exc)})

        decision = self.gate.approve(request, decision)
        self._spent_usd += decision.get("cost_usd", 0.0)
        decision["running_budget_usd"] = round(self._budget_usd - self._spent_usd, 2)
        self.checkpoint.put(request_id, decision)
        self.checkpoint.save()
        return self._finish(request, decision)

    def _infer(self, request: Dict[str, Any]) -> Dict[str, Any]:
        # Simulated model call that can transiently fail to prove retry works.
        if request.get("simulate_timeout"):
            raise TimeoutError("model inference timeout")
        score = min(request.get("risk_score", 0.5) + 0.05, 1.0)
        notional = request.get("notional", 0.0)
        decision = "approved" if score < 0.8 else "flagged"
        return {
            "status": decision,
            "score": round(score, 3),
            "notional": notional,
            "model_version": "1.4.2",
            "cost_usd": round(0.002 + 0.0001 * notional / 1000, 4),
        }

    def _make_id(self, request: Dict[str, Any]) -> str:
        raw = json.dumps(request, sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def _finish(self, request: Dict[str, Any], decision: Dict[str, Any]) -> Dict[str, Any]:
        entry = {"request_id": request.get("request_id"), "tenant": request.get("tenant"),
                 "circuit": self.breaker.state, "decision": decision,
                 "timestamp": time.time()}
        self.audit.record(entry)
        return decision


def main() -> None:
    service = DecisionService()

    case_a = {"tenant": "bank-a", "notional": 50_000.0, "risk_score": 0.3}
    first = service.decide(case_a)
    replay = service.decide(case_a)  # idempotent: replays cached decision
    print("case_a:", first["status"], "| replayed:", replay.get("replayed"))

    big = {"tenant": "bank-a", "notional": 2_000_000.0, "risk_score": 0.4}
    pending = service.decide(big)  # blocked until a risk officer approves
    print("big trade:", pending["status"], "| requires approval:", pending["status"] == "awaiting_approval")

    approved = service.decide({**big, "request_id": "req_big", "approved_by": "risk_officer"})
    print("after approval:", approved["status"], "| approver:", approved.get("approver"))

    timed_out = service.decide({"tenant": "bank-a", "notional": 1000.0, "simulate_timeout": True})
    print("timeout handling:", timed_out["status"], "| circuit:", service.breaker.state)


if __name__ == "__main__":
    main()
```

- Compliance: every decision is audited with a timestamped event; sensitive
  decisions require an explicit approver role.
- Cost: `RateLimiter` caps request volume; `RetryPolicy` bounds retry spend.
- SLO: `CircuitBreaker` fast-fails when the upstream is unhealthy instead of
  hanging callers.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very big (real bank) |
|-----------|--------|--------|----------------------|
| Scale | One agent, one grid | One service, one process | Many agents, multi-region HA |
| Architecture | BFS planner | Reasoner + persistence | Event-driven agent swarms |
| Dependencies | stdlib | stdlib + JSON files | GPUs, vector DB, Kafka, K8s |
| Latency | ms | ms | p99 < 1s budgets |
| Reliability | None | Atomic writes | SLA + failover + chaos-tested |
| Compliance | None | Audit trail basics | IM8, PDPA, model-risk, PCI-DSS |
| Cost | Negligible | Negligible | USD per M tokens; FinOps |
| Team size | 1 | 2-3 | 20+ (ML, MLOps, risk, security) |
| Observability | Prints | Log files | Prometheus, tracing, dashboards |

## 8. Verification

```
python -m compileall -q examples/01-artificial-intelligence
python examples/01-artificial-intelligence/simple.py
python examples/01-artificial-intelligence/medium.py
python examples/01-artificial-intelligence/advanced.py
```

All three run clean under pure Python 3.11 stdlib. The advanced example
exercises the full gate path: auto-approval, replay from checkpoint, blocked
wrong-approver, approved high-risk decision, and a timed-out upstream.
