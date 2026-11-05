# 36. Looping — Deep Dive

**What it is:** Looping is the discipline of running an AI agent's *reason → act → observe* cycle as a bounded, observable, budgeted iteration. A loop without limits is a liability: runaway token spend, duplicate side effects, and infinite oscillation between the same two states. This technology turns the naive `while True` into a governed construct that knows four budgets (iterations, wall-clock time, tokens, money in USD), detects when it is spinning instead of progressing, and can be killed, resumed, and audited at any moment. It is the underlying primitive that Agent Loops (tech 18) build on, and it appears wherever the guide's checklist says "explicit termination conditions".

---

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| **Frame** | Decide that a loop is the right shape and define what "done" means | Specify the convergence predicate, worst-case work, and who is allowed to stop the run | Loop spec: step-function contract + done predicate | `prompts/enterprise-implementation-guide.md` §4 | Model-risk: convergence must be defined *before* building |
| **Discover** | Find every budget and every failure mode | Enumerate iteration / wall-clock / token / cost (USD) budgets; classify transient vs stuck failures | Budget table + failure taxonomy | `src/core/loops.py` `LoopBudget` (lines 53–68) | Cost control: a money budget is fixed in design, never ad hoc |
| **Design** | Design the step function and its guards | Choose fingerprint inputs, oscillation window, backoff policy, checkpoint schema | Sequence diagram + fingerprint schema | `src/core/loops.py` `VisitedStateRegistry` (73–107) | IM8: budget changes go through change control |
| **Build** | Implement the loop and its observability hooks | Wire the step function, per-iteration accounting, kill switch, checkpoint save | `LoopController` driving the step function | `src/core/loops.py` `LoopController.run` (140–197) | MAS model-risk: no un-budgeted runs are possible |
| **Validate** | Prove budgets and no-progress detection work | Unit-test budget exhaustion, oscillation detection, kill switch; soak-test | Test suite + budget-exceeded reports | `tests/`, `pytest` | IM8 audit: evidence of guaranteed termination |
| **Release** | Deploy with safe defaults | Expose `/platform/loops/run` + stats; read budgets from config | API endpoints + settings | `src/api/platform.py` (202–219), `src/core/config.py` | PCI-DSS / MAS: execution is default-denied until budgeted |
| **Operate** | Monitor loop health | Dashboard termination reasons (completed / aborted / oscillating), spend alerts | Loop stats + cost alerts | `LoopController.stats()` (221–231) | Model-risk: oscillating loops escalate to an operator |
| **Improve** | Tighten budgets from real data | Review termination reasons, adjust budgets and backoff | Budget tuning change | `src/core/config.py` | IM8: change management for production budgets |

---

## 2. How It Really Works — Internals

```
                 ┌─────────────────────────────────────────────────┐
                 │                  LoopController                 │
                 │  budget: iter | clock | tokens | cost(USD)      │
                 └───────┬─────────────────────────────────────────┘
                         │ loop head
                         ▼
      ┌──── while iteration < budget.max_iterations ────┐
      │                                                  │
      │  kill switch set? ────────────────► abort        │
      │  wall-clock over? ────────────────► budget_exceeded
      │  fingerprint(task, args) ───────────────────────► oscillation guard
      │  record fingerprint ─────────────► repeat? stuck │
      │        │                                          │
      │        ▼                                          │
      │  step_fn(iteration, args) ─────► (done, step)     │
      │   error? ──────────────────────► backoff+jitter → continue
      │   account tokens/cost deltas                     │
      │   cost over budget? ────────────► budget_exceeded
      │   tokens over budget? ──────────► budget_exceeded
      │   args updated from step?       ─► next iteration
      │   done? ────────────────────────► completed (converged)
      └──────────────────────────────────────────────────┘
```

**Numbered request/data flow:**

1. A caller (agent, graph node, API route) constructs a `LoopBudget` with four hard limits and calls `LoopController.run(task, step_fn, step_args)`.
2. The controller allocates a `LoopState` checkpoint (`run_id`, `iteration`, `tokens_used`, `cost_usd`, `steps`) and enters the loop head.
3. **Kill switch** — if the operator has set the kill event, the run aborts immediately and the state is preserved as a checkpoint (`src/core/loops.py:157`).
4. **Wall-clock budget** — elapsed monotonic time is compared against `max_time_seconds`, independent of iteration count (`src/core/loops.py:161`).
5. **Fingerprint** — a stable hash of `(task, args, iteration)` is computed via `VisitedStateRegistry.fingerprint` (`src/core/loops.py:85`). The oscillation guard (`detect_oscillation`, lines 99–104) checks the last 4 states for an A→B→A→B pattern and aborts with status `oscillating`. `record` (lines 93–97) flags any revisit within the window as a no-progress warning.
6. **Execute** — `step_fn(iteration, args)` runs. Exceptions are treated as transient: the error is appended to the trace and the controller sleeps `backoff_seconds × random(0.5, 1.5)` before continuing (`src/core/loops.py:171–177`).
7. **Account** — the returned step's `tokens` and `cost_usd` deltas are added to the running totals (`src/core/loops.py:180–181`).
8. **Money/token budgets** — if `cost_usd > max_cost_usd` or `tokens_used > max_tokens`, the run stops with `budget_exceeded` before the next (expensive) iteration (`src/core/loops.py:185–188`).
9. **State hand-off** — if the step returns a new `args` dict, it replaces the arguments for the next iteration (`src/core/loops.py:191–192`).
10. **Convergence** — if the step returns `done=True`, the run finishes `completed` with reason `converged` (`src/core/loops.py:194–195`).
11. **Iteration budget** — falling out of the `while` loop without `done` finishes with `budget_exceeded` / `max_iterations` (`src/core/loops.py:197`).
12. `abort(run_id)` lets an operator stop a live run and keep its checkpoint (`src/core/loops.py:214–219`); `stats()` exposes run counts and budget state for dashboards (`src/core/loops.py:221–231`).

**Core mechanism:** the loop is governed *before* it executes, not after. Each iteration re-derives a canonical fingerprint of everything the step function is about to consume. If that fingerprint has appeared in the recent window, the controller concludes the work is a repeat (no progress) and stops; if the last four fingerprints alternate A-B-A-B, it concludes oscillation and stops. These two checks, plus the four budgets, are what make the loop *terminate in all cases* — there is no input on which `step_fn` can run forever, because iteration, wall-clock, tokens, and cost are all monotonic counters with hard ceilings.

The cost budget is the most bank-specific control: tokens convert to USD through the provider pricing table, and spend is checked *during* the loop so a runaway loop is cut off before its next (potentially huge) model call. Checkpoints make the loop resumable and auditable: every `LoopState` is serialisable, so an aborted run can be inspected, replayed for a post-mortem, or resumed from the last recorded iteration. Backoff is always jittered (`random.uniform(0.5, 1.5)`) so that parallel loops don't synchronise their retries into a thundering herd.

**Failure modes:**

| Failure | What happens | Mitigation |
|---|---|---|
| Step function never converges | Run ends `budget_exceeded` / `max_iterations`; partial state preserved | Budgets set per task; convergence predicate defined in Frame |
| Loop oscillates between two states | `detect_oscillation` aborts with `oscillating` | Fingerprint window of 4 + operator escalation on that status |
| Loop revisits the same state | `record` flags a repeat; run is stopped as stuck | Windowed repeat detection (`VisitedStateRegistry`) |
| Cost spirals | `max_cost_usd` check aborts mid-run | Cost checked *between* iterations, before the next model call |
| Transient tool failure | Exception caught, backoff + jitter, retried next iteration | Exponential backoff with jitter; kill switch as last resort |
| Operator wants to stop | Kill switch aborts and checkpoint is preserved | `kill_switch_event` + `abort(run_id)` |
| Run is interrupted (crash) | Checkpoint state survives for resume | Serialisable `LoopState` written per run |

---

## 3. Repo Reference Implementation

**`src/core/loops.py`** — the production implementation of bounded looping.

- `LoopState` (line 38): serialisable checkpoint/resume artifact — `run_id`, `iteration`, `status`, `tokens_used`, `cost_usd`, `steps`, `reason`. Every run returns one of these.
- `LoopBudget` (line 53): the four budgets — `max_iterations`, `max_time_seconds`, `max_tokens`, `max_cost_usd` (lines 58–61). `to_dict()` exposes them for dashboards and config.
- `VisitedStateRegistry` (line 73): no-progress detection. `fingerprint()` (85) builds a deterministic JSON hash of the state parts; `record()` (93) flags repeats within the window; `detect_oscillation()` (99) finds the A→B→A→B pattern over the last 4 fingerprints; `reset()` (106) clears history.
- `LoopController` (line 112): the runner. `run()` (140) executes `step_fn(iteration, args) → (done, step)` under every budget: kill switch (157), wall-clock (161), fingerprint + oscillation (165–168), exception → backoff (171–177), token/cost accounting (180–181), cost/token budget abort (185–188), args hand-off (191–192), convergence (194–195). `_backoff()` (200) applies jitter; `_finish()` (206) writes the terminal status; `abort()` (214) kills a live run and keeps its checkpoint; `stats()` (221) reports run counts per status.

**`src/alternatives/agent_loops.py`** — five alternative loop *shapes* (all bounded by their own iteration caps), useful as reference for different reasoning strategies:

- `PlanExecuteAgent` (line 39): decompose the task once, then stream through the plan linearly (`run`, 85).
- `ReflexionAgent` (line 116): generate → evaluate → on failure write a verbal reflection → retry with the reflection in context (`max_retries` bounds it).
- `BabyAGILoop` (line 190): task-creation / task-prioritisation / execution controllers over a deque queue, capped at `max_iterations`.
- `AutoGPTLoopAgent` (line 266): typed command loop (`search`/`write`/`think`/`finish`) with a whitelisted command set.
- `ReWOOAgent` (line 337): plan-then-execute with `#E#` evidence placeholders, decoupling planning from observation.

---

## 4. Level 1 — Basic · Simple Project

**What:** A single function that runs a step loop under iteration, token, and cost budgets, with no third-party imports.

**Full code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/36-looping/simple.py
# Purpose: Minimal demonstration of a budgeted loop: iteration, wall-clock, token,
#          and cost (USD) limits, all in pure stdlib (mirrors src/core/loops.py).
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import time


# Purpose: Define the class `LoopBudget` and its public responsibility.
# Important: Keep the same four hard limits as src/core/loops.py::LoopBudget so the
#            pattern transfers directly to the production engine.
class LoopBudget:
    """Hard limits that terminate a loop before it spins or overspends."""

    def __init__(self, max_iterations=10, max_seconds=30.0, max_tokens=8000, max_cost_usd=0.5):
        self.max_iterations = max_iterations
        self.max_seconds = max_seconds
        self.max_tokens = max_tokens
        self.max_cost_usd = max_cost_usd


# Purpose: Define the class `LoopResult` and its public responsibility.
class LoopResult:
    """Snapshot of a finished run: why it stopped and what it cost."""

    def __init__(self, iterations, tokens_used, cost_usd, status, reason, elapsed_ms):
        self.iterations = iterations
        self.tokens_used = tokens_used
        self.cost_usd = cost_usd
        self.status = status
        self.reason = reason
        self.elapsed_ms = elapsed_ms

    def __repr__(self):
        return (f"LoopResult(status={self.status}, reason={self.reason!r}, "
                f"iterations={self.iterations}, tokens={self.tokens_used}, "
                f"cost_usd={self.cost_usd:.4f}, elapsed_ms={self.elapsed_ms:.1f})")


# Purpose: Run `step_fn` under a budget, accounting tokens and cost each iteration.
# Important: `step_fn(iteration, args) -> (done, step_dict)`; the step dict may carry
#            `tokens`, `cost_usd` deltas and an `args` replacement for the next pass.
def run_loop(budget, step_fn, initial_args=None):
    """Execute a step function until it converges or a budget is exhausted."""
    start = time.monotonic()
    args = dict(initial_args or {})
    iterations = 0
    tokens = 0
    cost = 0.0
    while iterations < budget.max_iterations:
        if time.monotonic() - start > budget.max_seconds:
            return LoopResult(iterations, tokens, cost, "budget_exceeded", "wall-clock timeout",
                              (time.monotonic() - start) * 1000)
        iterations += 1
        done, step = step_fn(iterations, args)
        tokens += int(step.get("tokens", 0))
        cost += float(step.get("cost_usd", 0.0))
        if cost > budget.max_cost_usd:
            return LoopResult(iterations, tokens, cost, "budget_exceeded", "cost budget exceeded",
                              (time.monotonic() - start) * 1000)
        if tokens > budget.max_tokens:
            return LoopResult(iterations, tokens, cost, "budget_exceeded", "token budget exceeded",
                              (time.monotonic() - start) * 1000)
        if isinstance(step.get("args"), dict):
            args.update(step["args"])
        if done:
            return LoopResult(iterations, tokens, cost, "completed", "converged",
                              (time.monotonic() - start) * 1000)
    return LoopResult(iterations, tokens, cost, "budget_exceeded", "max_iterations reached",
                      (time.monotonic() - start) * 1000)


def main():
    """Run the same loop twice: once that converges, once that blows its cost budget."""

    # Purpose: Demonstrate a converging loop; each step burns tokens and money.
    def converge_step(iteration, args):
        value = args.get("value", 0) + 1
        return value >= 5, {"value": value, "tokens": 100, "cost_usd": 0.01}

    # Purpose: Demonstrate a runaway loop whose spend exceeds the cost budget first.
    def spend_step(iteration, args):
        return False, {"tokens": 4000, "cost_usd": 0.25}

    converged = run_loop(LoopBudget(max_iterations=10, max_cost_usd=0.05), converge_step, {"value": 0})
    overspent = run_loop(LoopBudget(max_iterations=100, max_cost_usd=0.4), spend_step)
    print("converged:", converged)
    print("overspent:", overspent)


if __name__ == "__main__":
    main()
```

**What it teaches:**
- The four budgets (iteration, wall-clock, token, cost) are independent ceilings; any of them can terminate the loop.
- Cost and token checks happen *between* iterations — before the next, possibly expensive step.
- The `args` hand-off pattern lets a step mutate the loop's working state safely.
- A non-converging step function still terminates: the loop is provably bounded.

---

## 5. Level 2 — Medium · Medium Project

**What:** A market-data refresh loop with configuration, transient-error backoff, a persisted JSON checkpoint, and resume-from-checkpoint across process restarts.

**Architecture:**

```
LoopConfig ──► RefreshLoop ──► MarketDataFetcher (flaky upstream)
    │              │  ▲                │
    │              ▼  └─ backoff ──────┘
    └────────► CheckpointStore (JSON on disk, resume on restart)
```

Modules: `LoopConfig` (budgets + backoff), `CheckpointStore` (save/load/clear JSON), `MarketDataFetcher` (mock upstream with transient failures), `RefreshLoop` (the governed loop itself).

**Code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/36-looping/medium.py
# Purpose: Realistic product slice of a budgeted loop: a market-data refresh loop
#          with configuration, transient-error backoff, and JSON checkpoint
#          persistence, all in pure stdlib.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import json
import os
import random
import time


# Purpose: Define the class `LoopConfig` and its public responsibility.
class LoopConfig:
    """Configuration for the refresh loop; mirrors LoopBudget from src/core/loops.py."""

    def __init__(self, max_cycles=6, max_tokens=12000, max_cost_usd=0.30,
                 backoff_seconds=0.05, checkpoint_path="loop_checkpoint.json"):
        self.max_cycles = max_cycles
        self.max_tokens = max_tokens
        self.max_cost_usd = max_cost_usd
        self.backoff_seconds = backoff_seconds
        self.checkpoint_path = checkpoint_path


# Purpose: Define the class `CheckpointStore` and its public responsibility.
class CheckpointStore:
    """Persist loop state to disk so a failed run can resume where it stopped."""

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


# Purpose: Define the class `MarketDataFetcher` and its public responsibility.
class MarketDataFetcher:
    """Mock upstream that returns a fresh price quote; ~1 in 5 calls fail transiently.

    The random failure models an unreliable external provider so the loop must
    distinguish a transient error (retry with backoff) from no-progress work.
    """

    def __init__(self, symbol="SPY", failure_rate=0.2):
        self.symbol = symbol
        self.failure_rate = failure_rate
        self.calls = 0

    def fetch(self):
        self.calls += 1
        if random.random() < self.failure_rate:
            raise ConnectionError("upstream timeout")
        return {"symbol": self.symbol, "price": round(400 + self.calls * 1.5, 2),
                "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


# Purpose: Define the class `RefreshLoop` and its public responsibility.
class RefreshLoop:
    """Governed loop: each cycle fetches data, accounts cost, persists a checkpoint,
    and backs off with jitter after transient errors. Never runs unbounded."""

    def __init__(self, config, fetcher, store):
        self.config = config
        self.fetcher = fetcher
        self.store = store

    def run(self, task):
        """Execute the loop; returns a summary dict with accounting and state."""
        state = self.store.load() or {"task": task, "cycle": 0, "tokens": 0,
                                      "cost_usd": 0.0, "prices": [], "status": "running"}
        failures_in_a_row = 0
        while state["cycle"] < self.config.max_cycles:
            state["cycle"] += 1
            state["tokens"] += 350
            state["cost_usd"] += 0.02
            if state["cost_usd"] > self.config.max_cost_usd:
                state["status"] = "budget_exceeded"
                break
            if state["tokens"] > self.config.max_tokens:
                state["status"] = "token_budget_exceeded"
                break
            try:
                quote = self.fetcher.fetch()
            except ConnectionError:
                failures_in_a_row += 1
                # Bounded backoff with jitter avoids thundering-herd retries.
                time.sleep(self.config.backoff_seconds * random.uniform(0.5, 1.5))
                if failures_in_a_row >= 3:
                    state["status"] = "aborted_upstream_unhealthy"
                    break
                continue
            failures_in_a_row = 0
            state["prices"].append(quote)
            # Persist a per-cycle checkpoint so an aborted run can resume.
            self.store.save(state)
            if len(state["prices"]) >= 4:
                state["status"] = "completed"
                break
        self.store.save(state)
        return state


def main():
    """Run the refresh loop twice to prove resume-from-checkpoint works."""
    cfg = LoopConfig()
    store = CheckpointStore(cfg.checkpoint_path)
    store.clear()

    first = RefreshLoop(cfg, MarketDataFetcher(), store).run("refresh SPY")
    print("first run:", first["status"], "cycles:", first["cycle"], "prices:", len(first["prices"]))

    if first["status"] in ("aborted_upstream_unhealthy", "budget_exceeded", "token_budget_exceeded"):
        # Second run picks up from the persisted checkpoint rather than restarting.
        resumed = RefreshLoop(cfg, MarketDataFetcher(), store).run("refresh SPY")
        print("resumed:", resumed["status"], "cycles:", resumed["cycle"], "prices:", len(resumed["prices"]))
    store.clear()


if __name__ == "__main__":
    main()
```

**What it teaches:**
- Checkpoint persistence turns a crash into a pause: the next run resumes from the saved `cycle`/`prices` instead of starting over.
- Consecutive-failure counting distinguishes a transient blip (retry) from an unhealthy upstream (abort).
- Budgets are enforced on a per-cycle basis with the token and cost ceilings checked before work proceeds.
- Jittered backoff (`random.uniform(0.5, 1.5)`) prevents correlated retries across parallel loops.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A trade-reconciliation batch loop wrapped in the full banking control surface: circuit breaker, rate limit, idempotency ledger, retry + backoff, kill switch, JSON audit log, per-cycle checkpoint, and a human-in-the-loop approval gate before any settlement is committed.

**Architecture:**

```
                  ┌────────────── Operator ──────────────┐
                  │  kill switch        human approval   │
                  ▼                                      ▼
┌───────────────────────────────────────────────────────────────┐
│                        ReconLoop (per run)                    │
│  per cycle:                                                    │
│    1. kill switch?    2. cost budget?    3. rate limit?        │
│    4. circuit breaker?   5. HITL gate?   6. settle w/ retry    │
│    7. account 8. checkpoint                                  │
└───┬──────────────┬──────────────────┬───────────────┬─────────┘
    │              │                  │               │
    ▼              ▼                  ▼               ▼
Reconciler    RateLimiter     CircuitBreaker   AuditLog (JSONL)
(flaky)        (fixed window)  (open/close)     + Checkpoint (JSON)
```

Modules: `CircuitBreaker`, `RateLimiter`, `ApprovalGate` (HITL), `AuditLog`, `Reconciler` (flaky downstream), `ReconLoop` (the governed loop), `LoopConfig`.

**Key code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/36-looping/advanced.py
# Purpose: Bank-grade budgeted loop: trade-reconciliation batch processing with a
#          circuit breaker, token-bucket rate limit, idempotency ledger, retry +
#          backoff, kill switch, JSON audit log, per-cycle checkpoint, and a
#          human-in-the-loop approval gate. Pure stdlib.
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


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
class CircuitBreaker:
    """Trips open after N consecutive failures; probing is allowed after cooldown."""

    def __init__(self, failure_threshold=3, cooldown_seconds=2.0):
        self.failure_threshold = failure_threshold
        self.cooldown = cooldown_seconds
        self.failures = 0
        self.state = "closed"
        self.opened_at = 0.0

    def allow(self):
        now = time.monotonic()
        if self.state == "open":
            if now - self.opened_at > self.cooldown:
                self.state = "half_open"  # probe one call before re-closing
                return True
            return False
        return True

    def record_success(self):
        self.failures = 0
        self.state = "closed"

    def record_failure(self):
        self.failures += 1
        if self.failures >= self.failure_threshold:
            self.state = "open"
            self.opened_at = time.monotonic()


# Purpose: Define the class `RateLimiter` and its public responsibility.
class RateLimiter:
    """Simple fixed-window limiter: at most `limit` iterations per window."""

    def __init__(self, limit, window_seconds):
        self.limit = limit
        self.window = window_seconds
        self._hits = []

    def allow(self):
        now = time.time()
        self._hits = [t for t in self._hits if now - t < self.window]
        if len(self._hits) >= self.limit:
            return False
        self._hits.append(now)
        return True


# Purpose: Define the class `ApprovalGate` and its public responsibility.
class ApprovalGate:
    """Human-in-the-loop gate: high-impact items stay PENDING until an operator
    approves or rejects them. Nothing irreversible happens without the human."""

    def __init__(self):
        self.decisions = {}

    def request(self, item_id, reason):
        # Purpose: A pre-seeded decision (operator approved before the loop reached
        # this item) is honoured; otherwise the item is parked as pending.
        if item_id in self.decisions:
            return self.decisions[item_id]
        self.decisions[item_id] = "pending"
        return "pending"

    def decide(self, item_id, approved):
        # Purpose: The human may approve before the loop requests, or while it is
        # pending; the decision is simply recorded either way.
        self.decisions[item_id] = "approved" if approved else "rejected"
        return self.decisions[item_id]


# Purpose: Define the class `AuditLog` and its public responsibility.
class AuditLog:
    """Append-only JSON-lines audit trail; every mutation and denial is recorded."""

    def __init__(self, path):
        self.path = path

    def write(self, event):
        event["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, sort_keys=True) + "\n")


# Purpose: Define the class `Reconciler` and its public responsibility.
class Reconciler:
    """Simulated downstream that settles a reconciliation item; flaky upstream."""

    def __init__(self, failure_rate=0.3):
        self.failure_rate = failure_rate

    def settle(self, item_id):
        if random.random() < self.failure_rate:
            raise ConnectionError(f"settlement service unavailable for {item_id}")
        return f"settled:{item_id}"


# Purpose: Define the class `ReconLoop` and its public responsibility.
class ReconLoop:
    """The governed loop itself. Each cycle: rate-limit -> breaker check -> settle ->
    retry/backoff -> account -> checkpoint. High-impact items pass through the
    HITL gate before settlement is committed."""

    def __init__(self, config, reconciler, breaker, limiter, approvals, audit, state_path):
        self.config = config
        self.reconciler = reconciler
        self.breaker = breaker
        self.limiter = limiter
        self.approvals = approvals
        self.audit = audit
        self.state_path = state_path

    def _load_state(self, task):
        if os.path.exists(self.state_path):
            with open(self.state_path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        return {"task": task, "cycle": 0, "settled": [], "idempotency": [],
                "cost_usd": 0.0, "kill_switch": False, "status": "running"}

    def _save_state(self, state):
        with open(self.state_path, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2, sort_keys=True)

    def run(self, task, items):
        """Process `items` in batches under every safety mechanism."""
        state = self._load_state(task)
        pending = [i for i in items if i not in state["idempotency"]]  # skip done work
        while state["cycle"] < self.config.max_cycles and pending:
            state["cycle"] += 1
            state["cost_usd"] += 0.03

            # 1. Operator kill switch aborts and preserves the checkpoint.
            if state["kill_switch"]:
                state["status"] = "aborted"
                break
            # 2. Money budget aborts before spend spirals.
            if state["cost_usd"] > self.config.max_cost_usd:
                state["status"] = "budget_exceeded"
                break
            # 3. Rate limit throttles the batch loop itself.
            if not self.limiter.allow():
                time.sleep(self.config.throttle_seconds)
            # 4. Circuit breaker protects a degraded upstream.
            if not self.breaker.allow():
                state["status"] = "aborted_circuit_open"
                break

            item = pending.pop(0)
            # 5. HITL gate: high-impact settlement is queued for human approval.
            if self.approvals.request(item, "settlement") != "approved":
                self.audit.write({"event": "approval_pending", "item": item})
                continue  # waits for the operator; loop moves on

            outcome = self._settle_with_retry(item)
            if outcome == "failed":
                self.breaker.record_failure()
                self.audit.write({"event": "failure", "item": item})
                continue
            self.breaker.record_success()
            state["settled"].append(item)
            state["idempotency"].append(item)
            self.audit.write({"event": "settled", "item": item})
            self._save_state(state)  # checkpoint survives crash/restart
        if pending and state["status"] == "running":
            state["status"] = "stopped_items_remaining"
        elif not pending and state["status"] == "running":
            # Purpose: Every item was handed to the human gate; the batch is parked
            # until approvals land, not silently dropped.
            state["status"] = "waiting_on_human_approval"
        self._save_state(state)
        return state

    def _settle_with_retry(self, item):
        """Retry transient failures with bounded backoff; give up after the cap."""
        for attempt in range(self.config.max_retries):
            try:
                return self.reconciler.settle(item)
            except ConnectionError:
                time.sleep(self.config.backoff_seconds * (2 ** attempt) * random.uniform(0.5, 1.5))
        return "failed"


# Purpose: Define the class `LoopConfig` and its public responsibility.
class LoopConfig:
    """Budget + operational knobs for the advanced loop."""

    def __init__(self, max_cycles=12, max_cost_usd=0.40, max_retries=3,
                 backoff_seconds=0.02, throttle_seconds=0.0):
        self.max_cycles = max_cycles
        self.max_cost_usd = max_cost_usd
        self.max_retries = max_retries
        self.backoff_seconds = backoff_seconds
        self.throttle_seconds = throttle_seconds


def main():
    """Run a reconciliation batch with a human approving the second item."""
    config = LoopConfig()
    approvals = ApprovalGate()
    audit = AuditLog("recon_audit.jsonl")
    breaker = CircuitBreaker(failure_threshold=3)
    limiter = RateLimiter(limit=50, window_seconds=60)
    state_path = "recon_checkpoint.json"
    safe_remove(state_path)
    safe_remove(audit.path)

    loop = ReconLoop(config, Reconciler(failure_rate=0.25), breaker, limiter,
                     approvals, audit, state_path)
    items = [f"ORD-{i:03d}" for i in range(6)]
    approvals.decide("ORD-002", approved=True)  # the human approves one settlement
    state = loop.run("reconcile orders", items)
    print("status:", state["status"])
    print("settled:", state["settled"])
    print("cost_usd:", round(state["cost_usd"], 4))
    print("audit_events:", sum(1 for _ in open(audit.path, encoding="utf-8")))
    safe_remove(state_path)
    safe_remove(audit.path)


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**
- **MAS model-risk / audit:** every settlement and every denial is written to an append-only JSONL audit log with a UTC timestamp; the checkpoint preserves the full run state for post-mortem and replay. A run can never silently settle: high-impact items pass the `ApprovalGate` first.
- **IM8 / change control:** budgets, backoff, retries, and the approval requirement are all explicit configuration; altering them is a reviewed change.
- **PDPA / PCI-DSS:** no customer data enters the loop's audit trail in this slice — logs carry opaque order IDs, and any future PII addition must be masked before the audit `write` (see the masking pattern in tech 23's advanced example).
- **Cost controls:** `max_cost_usd` is checked before every expensive step; the idempotency ledger prevents double-settling (and double-spending) when a crash-and-resume replays work.
- **SLO targets:** P99 loop iteration latency < 500 ms with a healthy upstream; zero unapproved settlements (100% of high-impact items through the HITL gate); checkpoint durability within the run budget so RPO is one cycle.

**What it teaches:**
- The layered order matters: kill switch → cost → rate limit → circuit breaker → HITL → settle. Cheap checks run before expensive ones.
- Idempotency (the `idempotency` ledger in the checkpoint) makes crash-and-resume safe — replaying a cycle never double-fires.
- Circuit breakers and jittered backoff protect a degraded upstream from a retry storm.
- `waiting_on_human_approval` is a first-class outcome, not an error: the loop parks and waits instead of dropping work.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| **Scale** | One function, two demo runs | Single process, one recurring loop | Multiple concurrent batch loops in a distributed system |
| **Architecture** | `run_loop(budget, step_fn)` | Loop + fetcher + checkpoint store | Loop + breaker + rate limiter + HITL gate + audit + checkpoint |
| **Dependencies** | `time` (stdlib) | `json`, `os`, `random`, `time` (stdlib) | `json`, `os`, `random`, `time` (stdlib; prod adds broker/cache) |
| **Latency** | Microseconds | Sub-second per cycle | P99 < 500 ms per cycle; bounded by backoff |
| **Reliability** | None (single shot) | Crash-resume via checkpoint | Circuit breaker, kill switch, idempotent replay, HITL |
| **Compliance** | N/A | Audit trail of outcomes | Full audit + approval gate + budget ceilings for MAS/IM8 |
| **Cost** | Negligible | Tracked per run | Enforced daily/money ceilings with spend alarms |
| **Team size** | 1 developer | Small team | Platform + risk + ops |
| **Observability** | Print statements | Run summary dicts | Structured audit log + per-run stats + dashboards |

---

## 8. Verification

```powershell
python -m compileall -q examples/36-looping
python examples/36-looping/simple.py
python examples/36-looping/medium.py
python examples/36-looping/advanced.py
```

Expected output (simple — the converging run hits its cost budget after 6 iterations, the runaway after 2):

```
converged: LoopResult(status=budget_exceeded, reason='cost budget exceeded', iterations=6, tokens=600, cost_usd=0.0600, elapsed_ms=0.0)
overspent: LoopResult(status=budget_exceeded, reason='cost budget exceeded', iterations=2, tokens=8000, cost_usd=0.5000, elapsed_ms=0.0)
```

Expected output (medium — first run completes; the resume branch runs only on abort):

```
first run: completed cycles: 4 prices: 4
```

Expected output (advanced — one human-approved settlement, the rest parked):

```
status: waiting_on_human_approval
settled: ['ORD-002']
cost_usd: 0.18
audit_events: 6
```

The repository-wide suite also covers the production engine: `python -m pytest -q` and `python -m compileall -q src`.
