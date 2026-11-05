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
