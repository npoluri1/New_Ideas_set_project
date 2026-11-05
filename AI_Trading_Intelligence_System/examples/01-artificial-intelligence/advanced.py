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
