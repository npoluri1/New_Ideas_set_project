# AUTO-DOCUMENTATION: logical comments: examples/21-evaluations/advanced.py
# Purpose: Bank-grade evaluation pipeline. Wraps a fragile judge (LLM call)
#          with retry + exponential backoff, a circuit breaker, a rate limiter,
#          idempotent case deduplication, a chained audit log, checkpoint
#          resume, and a human-in-the-loop approval gate for failing outputs.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import hashlib
import json
import os
import random
import re
import time
from dataclasses import asdict, dataclass, field
from typing import Callable, Dict, List, Optional


# ---------------------------------------------------------------------------
# 1. Resilience primitives reused by every subsystem
# ---------------------------------------------------------------------------

# Purpose: Retry a callable with exponential backoff and jitter.
# Important: Banking SLOs require bounded total wait, so max_attempts gates cost.
class RetryWithBackoff:
    def __init__(self, max_attempts: int = 4, base_delay_s: float = 0.05, max_delay_s: float = 1.0):
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s
        self.max_delay_s = max_delay_s

    def __call__(self, fn: Callable[[], object]) -> object:
        last_exc: Optional[Exception] = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                return fn()
            except Exception as exc:  # noqa: BLE001 -- any failure is retried
                last_exc = exc
                if attempt == self.max_attempts:
                    break
                delay = min(self.base_delay_s * (2 ** (attempt - 1)), self.max_delay_s)
                time.sleep(delay + random.uniform(0, delay * 0.2))
        raise RuntimeError(f"permanent failure after {self.max_attempts} attempts") from last_exc


# Purpose: Circuit breaker that trips when the judge fails repeatedly.
# Important: In "open" the judge is bypassed entirely (fail fast), protecting
#            the upstream model provider from a cascading outage.
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 3, cooldown_s: float = 2.0, success_reset: int = 2):
        self.failure_threshold = failure_threshold
        self.cooldown_s = cooldown_s
        self.success_reset = success_reset
        self._failures = 0
        self._successes = 0
        self._opened_at = 0.0
        self.state = "closed"

    def allow(self) -> bool:
        if self.state == "open":
            # Half-open after the cooldown so the judge gets a probe attempt.
            if time.monotonic() - self._opened_at >= self.cooldown_s:
                self.state = "half_open"
                return True
            return False
        return True

    def record_success(self) -> None:
        self._successes += 1
        if self.state == "half_open" and self._successes >= self.success_reset:
            self.state = "closed"
            self._failures = 0
            self._successes = 0

    def record_failure(self) -> None:
        self._failures += 1
        self._successes = 0
        if self.state == "half_open":
            self.state = "open"
            self._opened_at = time.monotonic()
        elif self.state == "closed" and self._failures >= self.failure_threshold:
            self.state = "open"
            self._opened_at = time.monotonic()


# Purpose: Token-bucket rate limiter that caps judge calls per second.
# Important: Hard caps on spend are a financial control; see alerts.yml LLMBudgetBurnRate.
class RateLimiter:
    def __init__(self, rate_per_second: float = 50.0, burst: int = 100):
        self.rate = rate_per_second
        self.capacity = float(burst)
        self.tokens = float(burst)
        self._last = time.monotonic()

    def allow(self) -> bool:
        now = time.monotonic()
        self.tokens = min(self.capacity, self.tokens + (now - self._last) * self.rate)
        self._last = now
        if self.tokens < 1.0:
            return False
        self.tokens -= 1.0
        return True


# Purpose: Append-only, tamper-evident audit trail with chained hashes.
# Important: Every mutation (eval result, approval) is appended; an attacker
#            editing an old record breaks the hash chain of all later records.
class AuditLog:
    def __init__(self, path: str):
        self.path = path
        self._chain_hash = "0" * 64

    def _load_tail_hash(self) -> str:
        if not os.path.exists(self.path):
            return "0" * 64
        with open(self.path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
        if not lines:
            return "0" * 64
        try:
            return json.loads(lines[-1])["hash"]
        except Exception:
            raise RuntimeError("audit log tail is unreadable -- possible tampering")

    def append(self, event: Dict[str, object]) -> str:
        self._chain_hash = self._load_tail_hash()
        body = {"event": event, "prev_hash": self._chain_hash}
        body["hash"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(body) + "\n")
        return body["hash"]

    def verify(self) -> bool:
        """Walk the chain and confirm every record links to the previous one."""
        prev = "0" * 64
        for line in open(self.path, encoding="utf-8"):
            rec = json.loads(line)
            if rec["prev_hash"] != prev:
                return False
            recomputed = hashlib.sha256(
                json.dumps({"event": rec["event"], "prev_hash": rec["prev_hash"]}, sort_keys=True).encode()
            ).hexdigest()
            if recomputed != rec["hash"]:
                return False
            prev = rec["hash"]
        return True


# ---------------------------------------------------------------------------
# 2. Idempotency + checkpointing for evaluation runs
# ---------------------------------------------------------------------------

# Purpose: Content-addressed dedup store so re-running the same case does not
#          spend judge calls twice (idempotent evaluation).
class IdempotencyStore:
    def __init__(self, path: str):
        self.path = path
        self._store: Dict[str, Dict[str, object]] = {}
        if os.path.exists(path):
            with open(path, encoding="utf-8") as fh:
                self._store = json.load(fh)

    @staticmethod
    def key(prompt: str, reference: str, criteria: List[str]) -> str:
        blob = json.dumps([prompt, reference, sorted(criteria)], sort_keys=True)
        return hashlib.sha256(blob.encode()).hexdigest()[:24]

    def get(self, key: str) -> Optional[Dict[str, object]]:
        return self._store.get(key)

    def put(self, key: str, result: Dict[str, object]) -> None:
        self._store[key] = result
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(self._store, fh)


# Purpose: Persist a small checkpoint so an interrupted suite resumes at the
#          next unfinished case instead of restarting from scratch.
class Checkpointer:
    def __init__(self, path: str):
        self.path = path

    def load(self) -> Dict[str, object]:
        if not os.path.exists(self.path):
            return {"completed": []}
        with open(self.path, encoding="utf-8") as fh:
            return json.load(fh)

    def mark(self, case_key: str) -> None:
        state = self.load()
        state["completed"] = list(set(state["completed"]) | {case_key})
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(state, fh)
        os.replace(tmp, self.path)


# Purpose: Human-in-the-loop approval gate for low-scoring outputs.
# Important: An evaluation result below threshold is quarantined, never shipped
#            straight to the frontend; a human decision is audited.
class ApprovalGate:
    def __init__(self, audit: AuditLog):
        self.audit = audit
        self._pending: Dict[str, Dict[str, object]] = {}

    def submit(self, case_key: str, overall: float, threshold: float) -> Dict[str, str]:
        if overall >= threshold:
            return {"decision": "auto_pass"}
        approval_id = hashlib.sha256((case_key + str(time.time())).encode()).hexdigest()[:10]
        self._pending[approval_id] = {"case_key": case_key, "overall": overall, "status": "pending"}
        self.audit.append({"event": "approval_requested", "approval_id": approval_id,
                           "case_key": case_key, "overall": overall})
        return {"decision": "required", "approval_id": approval_id}

    def decide(self, approval_id: str, approver: str, approved: bool) -> None:
        rec = self._pending.pop(approval_id, None)
        if not rec:
            raise KeyError(f"unknown approval {approval_id}")
        rec["status"] = "approved" if approved else "rejected"
        rec["approver"] = approver
        self.audit.append({"event": "approval_decided", "approval_id": approval_id,
                           "approved": approved, "approver": approver})

    def pending_count(self) -> int:
        return len(self._pending)


# ---------------------------------------------------------------------------
# 3. The pipeline itself
# ---------------------------------------------------------------------------

# Purpose: A flaky LLM judge -- succeeds 80% of the time to exercise retry and
#          the circuit breaker, then returns a score JSON the pipeline parses.
def flaky_judge(prompt: str) -> str:
    time.sleep(0.01)
    if random.random() < 0.2:
        raise ConnectionError("judge provider timeout")
    return json.dumps({"score": round(random.uniform(0.4, 0.95), 2), "details": "judge verdict"})


@dataclass
class EvalCase:
    prompt: str
    reference: str
    criteria: List[str] = field(default_factory=lambda: ["accuracy", "groundedness"])


# Purpose: Orchestrates a resilient, governed evaluation run.
class EvaluationPipeline:
    def __init__(self, audit_path: str, idem_path: str, ckpt_path: str, judge: Optional[Callable[[str], str]] = None):
        self.audit = AuditLog(audit_path)
        self.idem = IdempotencyStore(idem_path)
        self.ckpt = Checkpointer(ckpt_path)
        self.approvals = ApprovalGate(self.audit)
        self.retry = RetryWithBackoff(max_attempts=4)
        self.breaker = CircuitBreaker(failure_threshold=3, cooldown_s=1.0)
        self.limiter = RateLimiter(rate_per_second=50.0)
        self.judge = judge or flaky_judge
        self.threshold = 0.7

    def _call_judge(self, prompt: str) -> Dict[str, object]:
        if not self.breaker.allow():
            raise RuntimeError("circuit open -- judge bypassed")
        if not self.limiter.allow():
            raise RuntimeError("rate limited -- judge not called")
        try:
            raw = self.retry(lambda: self.judge(prompt))
            self.breaker.record_success()
            return json.loads(raw)
        except Exception as exc:
            self.breaker.record_failure()
            raise RuntimeError(f"judge unavailable: {exc}") from exc

    def evaluate(self, cases: List[EvalCase]) -> Dict[str, object]:
        outcomes: List[Dict[str, object]] = []
        for case in cases:
            key = IdempotencyStore.key(case.prompt, case.reference, case.criteria)
            state = self.ckpt.load()
            if key in state["completed"]:
                cached = self.idem.get(key)
                if cached:
                    outcomes.append({**cached, "from_cache": True})
                    continue
            try:
                verdict = self._call_judge(f"Judge this output: {case.prompt}")
                score = float(verdict.get("score", 0.0))
            except RuntimeError:
                # Fail-safe: score as 0.0 so a judge outage never looks like a pass.
                score = 0.0
            approval = self.approvals.submit(key, score, self.threshold)
            result = {"case_key": key, "score": score, "approval": approval, "from_cache": False}
            self.idem.put(key, result)
            self.ckpt.mark(key)
            self.audit.append({"event": "eval_completed", "case_key": key, "score": score})
            outcomes.append(result)
        return {
            "total": len(cases),
            "results": outcomes,
            "pending_approvals": self.approvals.pending_count(),
            "audit_verified": self.audit.verify(),
        }


def main() -> None:
    random.seed(3)  # deterministic demo: exercises retry, circuit breaker, approvals
    workdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".run_data")
    if os.path.exists(workdir):
        for name in os.listdir(workdir):
            os.remove(os.path.join(workdir, name))  # fresh demo state each run
    os.makedirs(workdir, exist_ok=True)
    pipeline = EvaluationPipeline(
        audit_path=os.path.join(workdir, "audit.jsonl"),
        idem_path=os.path.join(workdir, "idem.json"),
        ckpt_path=os.path.join(workdir, "checkpoint.json"),
    )
    cases = [
        EvalCase("State the capital of France", "Paris is the capital of France."),
        EvalCase("Define market liquidity", "Liquidity is the ease of converting an asset to cash."),
        EvalCase("Summarise credit risk", "Credit risk is the chance a borrower defaults."),
    ]
    first = pipeline.evaluate(cases)
    # Re-run to demonstrate idempotency: judge calls are skipped from cache.
    second = pipeline.evaluate(cases)
    cached = sum(1 for r in second["results"] if r["from_cache"])
    print("First run:", json.dumps(first, indent=2))
    print(f"Second run: {cached}/{len(second['results'])} results served from cache")
    print("Audit chain verified:", second["audit_verified"])
    # Human-in-the-loop: approve anything still pending.
    for approval_id in list(pipeline.approvals._pending):
        rec = pipeline.approvals._pending[approval_id]
        pipeline.approvals.decide(approval_id, approver="risk-owner@bank.example", approved=rec["overall"] >= 0.5)
    print("Pending approvals after review:", pipeline.approvals.pending_count())
    print("Audit log integrity after decisions:", pipeline.audit.verify())


if __name__ == "__main__":
    main()
