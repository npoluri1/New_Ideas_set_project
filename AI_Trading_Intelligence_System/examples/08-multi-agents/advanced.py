# AUTO-DOCUMENTATION: logical comments: examples/08-multi-agents/advanced.py
# Purpose: Bank-grade multi-agent loan review pipeline. A message broker fans
# work across specialist worker agents (intake, fraud, credit, compliance,
# decision) with retry + backoff, a circuit breaker, per-user rate limiting, a
# JSONL audit trail, on-disk checkpoints, and a human-in-the-loop gate before a
# loan can settle.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import json
import os
import queue
import random
import threading
import time
import uuid
from typing import Any, Callable, Dict, List, Optional

HERE = os.path.dirname(os.path.abspath(__file__))
AUDIT_PATH = os.path.join(HERE, "audit.jsonl")
CHECKPOINT_DIR = os.path.join(HERE, "checkpoints")

LOAN_LIMIT_WITHOUT_APPROVAL = 50_000  # USD: above this a human must sign off


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: A failing shared service (fraud check) is isolated so it cannot drag
# down the whole pipeline; half-open state allows a probe after the timeout.
class CircuitBreaker:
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


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Exponential backoff with jitter; only transient failures are retried
# (circuit-open and rate-limit responses are not).
class RetryPolicy:
    def __init__(self, max_attempts: int = 3, base_delay_s: float = 0.05,
                 backoff_factor: float = 2.0, jitter: float = 0.02):
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s
        self.backoff_factor = backoff_factor
        self.jitter = jitter

    def delay_for(self, attempt: int) -> float:
        return self.base_delay_s * (self.backoff_factor ** (attempt - 1)) + \
            random.uniform(0.0, self.jitter)


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Sliding window keyed by (applicant, stage) stops one applicant from
# flooding the pipeline with submissions.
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
# Important: Append-only JSONL with a flush per event so audit records survive a
# crash; every stage transition of every loan is logged for IM8-style review.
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
# Important: Workflow state per loan is persisted so an interrupted pipeline can
# be resumed and replayed for audits or disaster recovery.
class CheckpointStore:
    def __init__(self, directory: str = CHECKPOINT_DIR):
        self.directory = directory
        os.makedirs(directory, exist_ok=True)

    def save(self, loan_id: str, state: Dict[str, Any]) -> None:
        with open(os.path.join(self.directory, f"{loan_id}.json"), "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2)


# Purpose: Define the class `HumanApprovalGate` and its public responsibility.
# Important: Large loans are parked until a human approves; agents may never
# self-approve (guide: human-in-the-loop for high-impact actions).
class HumanApprovalGate:
    def __init__(self):
        self._status: Dict[str, str] = {}
        self._condition = threading.Condition()

    def request(self, loan_id: str) -> None:
        self._status.setdefault(loan_id, "pending")

    def approve(self, loan_id: str) -> None:
        with self._condition:
            self._status[loan_id] = "approved"
            self._condition.notify_all()

    def is_approved(self, loan_id: str) -> bool:
        return self._status.get(loan_id) == "approved"

    def wait_until_approved(self, loan_id: str, timeout: float = 60.0) -> bool:
        with self._condition:
            deadline = time.monotonic() + timeout
            while not self.is_approved(loan_id):
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    return False
                self._condition.wait(remaining)
            return True


# Purpose: Define the class `Broker` and its public responsibility.
# Important: In-process message broker: each topic has a dedicated worker thread
# pulling messages from its queue, so agents run concurrently and hand off via
# publish/subscribe rather than direct calls.
class Broker:
    def __init__(self):
        self._topics: Dict[str, "queue.Queue"] = {}
        self._workers: List[threading.Thread] = []
        self._active = True

    def create_topic(self, topic: str) -> None:
        if topic not in self._topics:
            self._topics[topic] = queue.Queue()

    def publish(self, topic: str, message: Dict[str, Any]) -> None:
        self._topics[topic].put(message)

    def subscribe(self, topic: str, handler: Callable) -> None:
        self.create_topic(topic)
        worker = threading.Thread(target=self._loop, args=(topic, handler), daemon=True)
        worker.start()
        self._workers.append(worker)

    def _loop(self, topic: str, handler: Callable) -> None:
        q = self._topics[topic]
        while self._active:
            try:
                message = q.get(timeout=0.5)
            except queue.Empty:
                continue
            handler(message)

    def stop(self) -> None:
        self._active = False
        for w in self._workers:
            w.join(timeout=2.0)


# Purpose: Define the class `FraudService` and its public responsibility.
# Important: Stands in for an external bureau; transient and persistent failures
# let the example demonstrate retry-with-backoff and the circuit breaker.
class FraudService:
    def __init__(self):
        self._failed_once: set = set()
        self._persistent_fail: set = set()

    def check(self, applicant: str, correlation_id: str) -> str:
        if applicant in self._persistent_fail:
            raise RuntimeError("bureau unreachable (persistent)")
        if correlation_id not in self._failed_once:
            self._failed_once.add(correlation_id)
            raise RuntimeError("bureau timeout (transient)")
        return "no adverse flags"

    def mark_persistent_failure(self, applicant: str) -> None:
        self._persistent_fail.add(applicant)


# Purpose: Define the class `LoanPipeline` and its public responsibility.
# Important: Wires the broker to the agent team and owns the end-to-end lifecycle
# of every loan (submit -> settle/reject), plus the HITL resume path.
class LoanPipeline:
    def __init__(self):
        self.audit = AuditLog()
        self.checkpoints = CheckpointStore()
        self.gate = HumanApprovalGate()
        self.broker = Broker()
        self.breaker = CircuitBreaker()
        self.retry = RetryPolicy()
        self.rate = RateLimiter()
        self.fraud_service = FraudService()
        self._settled: Dict[str, Dict[str, Any]] = {}
        self._settled_event: Dict[str, threading.Event] = {}
        self._wire_agents()

    def _wire_agents(self) -> None:
        # Each topic maps to one specialist worker thread (the agent team).
        self.broker.subscribe("intake", self._intake_agent)
        self.broker.subscribe("fraud", self._fraud_agent)
        self.broker.subscribe("credit", self._credit_agent)
        self.broker.subscribe("compliance", self._compliance_agent)
        self.broker.subscribe("decision", self._decision_agent)
        self.broker.subscribe("approval", self._approval_worker)
        self.broker.subscribe("settlement", self._settlement_agent)
        self.broker.subscribe("rejected", self._rejection_agent)

    # ---- the agent team ---------------------------------------------------------
    def _intake_agent(self, msg: Dict[str, Any]) -> None:
        loan_id = msg["loan_id"]
        # Rate limit per applicant to protect shared downstream stages.
        if not self.rate.allow(f"intake:{msg['applicant']}", limit=5):
            self.audit.record({"loan": loan_id, "stage": "intake",
                               "event": "rate_limited"})
            self._finish(loan_id, "rejected", "too many submissions")
            return
        if not msg.get("amount") or msg["amount"] <= 0:
            self._finish(loan_id, "rejected", "invalid amount")
            return
        self._checkpoint(loan_id, msg, stage="intake", note="validated")
        self.broker.publish("fraud", msg)

    def _fraud_agent(self, msg: Dict[str, Any]) -> None:
        loan_id = msg["loan_id"]
        if not self.breaker.allow():
            self.audit.record({"loan": loan_id, "stage": "fraud", "event": "circuit_open"})
            self._finish(loan_id, "rejected", "fraud bureau unavailable (circuit open)")
            return
        attempt = 0
        while True:
            attempt += 1
            try:
                verdict = self.fraud_service.check(msg["applicant"], loan_id)
                self.breaker.record_success()
                self._checkpoint(loan_id, msg, stage="fraud", note=verdict)
                self.broker.publish("credit", msg)
                return
            except Exception as exc:
                self.breaker.record_failure()
                self.audit.record({"loan": loan_id, "stage": "fraud",
                                   "event": "retry", "attempt": attempt, "error": str(exc)})
                if attempt >= self.retry.max_attempts:
                    self._finish(loan_id, "rejected", f"fraud check failed: {exc}")
                    return
                time.sleep(self.retry.delay_for(attempt))

    def _credit_agent(self, msg: Dict[str, Any]) -> None:
        score = 620 + (msg["amount"] % 100)  # deterministic mock credit score
        self._checkpoint(msg["loan_id"], msg, stage="credit", note=f"score={score}")
        self.broker.publish("compliance", msg)

    def _compliance_agent(self, msg: Dict[str, Any]) -> None:
        if msg["amount"] > 1_000_000:
            self._finish(msg["loan_id"], "rejected", "exceeds exposure limit")
            return
        self._checkpoint(msg["loan_id"], msg, stage="compliance", note="policy ok")
        self.broker.publish("decision", msg)

    def _decision_agent(self, msg: Dict[str, Any]) -> None:
        loan_id = msg["loan_id"]
        if msg["amount"] > LOAN_LIMIT_WITHOUT_APPROVAL:
            # Human-in-the-loop: park the loan until a human approves.
            self.gate.request(loan_id)
            self.audit.record({"loan": loan_id, "stage": "decision",
                               "event": "approval_requested"})
            self.broker.publish("approval", msg)
            return
        self._checkpoint(loan_id, msg, stage="decision", note="auto-approved")
        self.broker.publish("settlement", {**msg, "decision": "approved"})

    def _approval_worker(self, msg: Dict[str, Any]) -> None:
        # Blocks (politely) until the human gate approves this loan, then resumes.
        if not self.gate.wait_until_approved(msg["loan_id"]):
            self._finish(msg["loan_id"], "rejected", "approval timed out")
            return
        self.audit.record({"loan": msg["loan_id"], "stage": "approval",
                           "event": "approved_by_human"})
        self._checkpoint(msg["loan_id"], msg, stage="decision",
                         note="approved by human")
        self.broker.publish("settlement", {**msg, "decision": "approved"})

    def _settlement_agent(self, msg: Dict[str, Any]) -> None:
        loan_id = msg["loan_id"]
        state = {"loan_id": loan_id, "applicant": msg["applicant"],
                 "amount": msg["amount"], "status": "settled",
                 "decision": msg.get("decision"), "disbursed": True}
        self.checkpoints.save(loan_id, state)
        self._settled[loan_id] = state
        event = self._settled_event.setdefault(loan_id, threading.Event())
        event.set()

    def _rejection_agent(self, msg: Dict[str, Any]) -> None:
        self._finish(msg["loan_id"], "rejected", msg.get("reason", "policy"))

    # ---- shared helpers ----------------------------------------------------------
    def _finish(self, loan_id: str, status: str, reason: str) -> None:
        state = {"loan_id": loan_id, "status": status, "reason": reason}
        self.checkpoints.save(loan_id, state)
        self._settled[loan_id] = state
        self._settled_event.setdefault(loan_id, threading.Event()).set()

    def _checkpoint(self, loan_id: str, msg: Dict[str, Any], stage: str,
                    note: str) -> None:
        state = {"loan_id": loan_id, "applicant": msg["applicant"],
                 "amount": msg["amount"], "status": "in_progress",
                 "stage": stage, "note": note}
        self.checkpoints.save(loan_id, state)
        self.audit.record({"loan": loan_id, "stage": stage, "event": "passed", "note": note})

    # ---- public API ---------------------------------------------------------------
    def submit(self, applicant: str, amount: float) -> str:
        loan_id = f"loan_{uuid.uuid4().hex[:8]}"
        msg = {"loan_id": loan_id, "applicant": applicant, "amount": amount}
        self.audit.record({"loan": loan_id, "event": "submitted", "applicant": applicant})
        self.broker.publish("intake", msg)
        return loan_id

    def approve(self, loan_id: str) -> None:
        self.gate.approve(loan_id)

    def wait(self, loan_id: str, timeout: float = 10.0) -> Dict[str, Any]:
        self._settled_event.setdefault(loan_id, threading.Event()).wait(timeout)
        return self._settled.get(loan_id, {"loan_id": loan_id, "status": "unknown"})

    def close(self) -> None:
        self.broker.stop()
        self.audit.close()


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point running three loan applications through the pipeline:
# a small auto-approved loan, a large loan that needs a human, and one whose
# fraud bureau is down (retries exhaust, then the breaker opens for others).
def main() -> None:
    pipeline = LoanPipeline()
    pipeline.fraud_service.mark_persistent_failure("blocked-applicant")

    small = pipeline.submit("alice", 10_000)
    print(f"{small}: {pipeline.wait(small)['status']} (auto-approved, under limit)")

    large = pipeline.submit("bob", 250_000)
    print(f"{large}: awaiting human approval -> approving now")
    pipeline.approve(large)
    print(f"{large}: {pipeline.wait(large)['status']}")

    # Persistent bureau failure: retries exhaust for this applicant...
    bad = pipeline.submit("blocked-applicant", 5_000)
    print(f"{bad}: {pipeline.wait(bad)['status']}")

    # ...and the breaker is now open, so the next applicant fails fast.
    next_loan = pipeline.submit("carol", 5_000)
    print(f"{next_loan}: {pipeline.wait(next_loan)['status']} (breaker {pipeline.breaker.state})")

    pipeline.close()
    print(f"Audit trail: {AUDIT_PATH}")


if __name__ == "__main__":
    main()
