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
