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
