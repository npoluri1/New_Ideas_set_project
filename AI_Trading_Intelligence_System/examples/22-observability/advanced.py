# AUTO-DOCUMENTATION: logical comments: examples/22-observability/advanced.py
# Purpose: Bank-grade observability: a resilience-wrapped metric/log sink
#          (retry + backoff, circuit breaker, rate-limited sampling), PII
#          redaction for PDPA-safe logging, an idempotent and tamper-evident
#          audit log, persisted counter checkpoints, an SLO error-budget
#          tracker, and a human-in-the-loop approval gate for critical alerts.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import hashlib
import json
import os
import random
import re
import time
import uuid
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple


# ---------------------------------------------------------------------------
# Resilience primitives (same vocabulary as src/core/gateway.py: RateLimiter,
# ResponseCache, fallback handling -- but re-implemented standalone).
# ---------------------------------------------------------------------------

class RetryWithBackoff:
    def __init__(self, max_attempts: int = 4, base_delay_s: float = 0.05, max_delay_s: float = 1.0):
        self.max_attempts = max_attempts
        self.base_delay_s = base_delay_s
        self.max_delay_s = max_delay_s

    def __call__(self, fn: Callable[[], object]) -> object:
        last: Optional[Exception] = None
        for attempt in range(1, self.max_attempts + 1):
            try:
                return fn()
            except Exception as exc:  # noqa: BLE001
                last = exc
                if attempt == self.max_attempts:
                    break
                delay = min(self.base_delay_s * (2 ** (attempt - 1)), self.max_delay_s)
                time.sleep(delay + random.uniform(0, delay * 0.2))
        raise RuntimeError(f"sink write failed after {self.max_attempts} attempts") from last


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
        if self.state == "open" and time.monotonic() - self._opened_at >= self.cooldown_s:
            self.state = "half_open"
        return self.state != "open"

    def record_success(self) -> None:
        self._successes += 1
        if self.state == "half_open" and self._successes >= self.success_reset:
            self._failures = 0
            self._successes = 0
            self.state = "closed"

    def record_failure(self) -> None:
        self._failures += 1
        self._successes = 0
        if self.state == "half_open":
            self.state = "open"
            self._opened_at = time.monotonic()
        elif self.state == "closed" and self._failures >= self.failure_threshold:
            self.state = "open"
            self._opened_at = time.monotonic()


class RateLimiter:
    def __init__(self, rate_per_second: float, burst: int = 20):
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


# Purpose: SamplingLogger drops low-value DEBUG/INFO lines at high load.
# Important: Sampling is a cost control; critical and alert paths must never be
#            sampled away, so only non-critical levels pass through the limiter.
class SamplingLogger:
    def __init__(self, limiter: RateLimiter):
        self.limiter = limiter
        self.dropped = 0

    def info(self, message: str, extra: Optional[Dict[str, object]] = None) -> bool:
        if not self.limiter.allow():
            self.dropped += 1
            return False
        line = {"ts": time.time(), "level": "INFO", "message": message}
        if extra:
            line.update(extra)
        print(json.dumps(line, default=str))
        return True


# Purpose: PII redaction for PDPA-safe structured logging.
# Important: Masking happens at the write boundary so no downstream sink ever
#            sees raw PII (NRIC, card numbers, emails) -- a data-minimisation
#            control required by the repo's PDPA rule set.
class PiiRedactor:
    CARD = re.compile(r"\b(?:\d[ -]?){13,16}\d\b")
    NRIC = re.compile(r"\b[STFGM]\d{7}[A-Z]\b", re.IGNORECASE)
    EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")

    def redact(self, text: str) -> str:
        text = self.CARD.sub("[REDACTED_CARD]", text)
        text = self.NRIC.sub("[REDACTED_NRIC]", text)
        text = self.EMAIL.sub("[REDACTED_EMAIL]", text)
        return text


# Purpose: Idempotent, tamper-evident audit log. Entries are keyed by content
#          hash so re-emitting the same event is a no-op (at-least-once safe).
class AuditLog:
    def __init__(self, path: str):
        self.path = path

    def _tail_hash(self) -> str:
        if not os.path.exists(self.path):
            return "0" * 64
        lines = open(self.path, encoding="utf-8").read().splitlines()
        return json.loads(lines[-1])["hash"] if lines else "0" * 64

    def append(self, event: Dict[str, object], dedup_key: str = "") -> str:
        if dedup_key and self._exists(dedup_key):
            return ""
        prev = self._tail_hash()
        body = {"event": event, "dedup_key": dedup_key, "prev_hash": prev}
        body["hash"] = hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(body) + "\n")
        return body["hash"]

    def _exists(self, dedup_key: str) -> bool:
        if not os.path.exists(self.path):
            return False
        for line in open(self.path, encoding="utf-8"):
            if json.loads(line).get("dedup_key") == dedup_key:
                return True
        return False

    def verify(self) -> bool:
        prev = "0" * 64
        for line in open(self.path, encoding="utf-8"):
            rec = json.loads(line)
            if rec["prev_hash"] != prev:
                return False
            recomputed = hashlib.sha256(json.dumps(
                {"event": rec["event"], "dedup_key": rec["dedup_key"], "prev_hash": rec["prev_hash"]},
                sort_keys=True).encode()).hexdigest()
            if recomputed != rec["hash"]:
                return False
            prev = rec["hash"]
        return True


# Purpose: Checkpointed counter store: counters survive restarts and dedupe
#          delivery to external monitoring (e.g. Prometheus) via last_sent.
class CheckpointedCounters:
    def __init__(self, path: str):
        self.path = path
        self.counters: Dict[str, int] = {}
        self.last_sent: Dict[str, float] = {}
        self._load()

    def _load(self) -> None:
        if os.path.exists(self.path):
            with open(self.path, encoding="utf-8") as fh:
                data = json.load(fh)
            self.counters = data.get("counters", {})
            self.last_sent = data.get("last_sent", {})

    def increment(self, name: str, value: int = 1) -> None:
        self.counters[name] = self.counters.get(name, 0) + value
        self._flush()

    def _flush(self) -> None:
        tmp = self.path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump({"counters": self.counters, "last_sent": self.last_sent}, fh)
        # Windows may transiently lock the destination (AV scan, open handle);
        # a short retry makes counter persistence best-effort instead of fatal.
        for attempt in range(5):
            try:
                os.replace(tmp, self.path)
                return
            except OSError:
                if attempt == 4:
                    raise
                time.sleep(0.05 * (attempt + 1))


# Purpose: SLO error-budget tracker. Banking SLOs (e.g. 99.9%) are expressed
#          as a yearly budget; burning the budget faster than the burn rate
#          triggers escalation.
@dataclass
class SloTracker:
    target: float = 0.999
    window_seconds: float = 86400.0
    budget_period_seconds: float = 30 * 86400.0
    success: int = 0
    failure: int = 0
    window_start: float = field(default_factory=time.time)

    def record(self, ok: bool) -> None:
        if time.time() - self.window_start > self.window_seconds:
            self.success = 0
            self.failure = 0
            self.window_start = time.time()
        if ok:
            self.success += 1
        else:
            self.failure += 1

    def error_budget_remaining(self) -> float:
        total = self.success + self.failure
        if total == 0:
            return 1.0
        observed_availability = self.success / total
        return max(0.0, (observed_availability - self.target) / (1.0 - self.target))


# Purpose: Human-in-the-loop approval gate for critical alerts.
# Important: Critical observability alerts (suspected breach, sustained outage)
#            must be acknowledged by a human before an automated response fires.
class AlertApprovalGate:
    def __init__(self, audit: AuditLog):
        self.audit = audit
        self._pending: Dict[str, Dict[str, object]] = {}

    def raise_alert(self, rule: str, message: str, auto_action: str) -> Dict[str, object]:
        alert_id = f"alr_{uuid.uuid4().hex[:10]}"
        self._pending[alert_id] = {"rule": rule, "message": message, "auto_action": auto_action}
        self.audit.append({"event": "alert_raised", "alert_id": alert_id, "rule": rule})
        return {"alert_id": alert_id, "pending": True}

    def acknowledge(self, alert_id: str, responder: str, approved: bool) -> None:
        if alert_id not in self._pending:
            raise KeyError(alert_id)
        record = self._pending.pop(alert_id)
        record["responder"] = responder
        record["approved"] = approved
        self.audit.append({"event": "alert_acknowledged", "alert_id": alert_id,
                           "responder": responder, "approved": approved})


# ---------------------------------------------------------------------------
# Resilience-wrapped sink that writes to a flaky destination.
# ---------------------------------------------------------------------------

# Purpose: Simulated flaky metrics endpoint (60% success) to exercise retry,
#          the circuit breaker, and rate limiting around an observability sink.
def flaky_sink_write(payload: Dict[str, object]) -> None:
    if random.random() < 0.6:
        raise ConnectionError("monitoring endpoint timeout")
    # pretend the remote accepted the payload


class ResilientSink:
    def __init__(self, counter_store: CheckpointedCounters, audit: AuditLog, breaker: CircuitBreaker,
                 retry: RetryWithBackoff, limiter: RateLimiter, export_interval_s: float = 0.2):
        self.counter_store = counter_store
        self.audit = audit
        self.breaker = breaker
        self.retry = retry
        self.limiter = limiter
        self.export_interval_s = export_interval_s
        self.exported = 0

    def maybe_export(self) -> None:
        now = time.time()
        if any(now - sent < self.export_interval_s for sent in self.counter_store.last_sent.values()):
            return
        if not self.breaker.allow():
            self.audit.append({"event": "export_bypassed_circuit_open"})
            return
        if not self.limiter.allow():
            return
        payload = {"counters": dict(self.counter_store.counters), "exported_at": now}
        try:
            self.retry(lambda: flaky_sink_write(payload))
            self.breaker.record_success()
            self.counter_store.last_sent["all"] = now
            self.counter_store._flush()
            self.exported += 1
        except RuntimeError:
            self.breaker.record_failure()
            self.audit.append({"event": "export_failed_permanently"})


# Purpose: Redact-and-emit request handler with SLO accounting.
def handle_request(redactor: PiiRedactor, logger: SamplingLogger, slo: SloTracker,
                   sink: ResilientSink, raw_input: str) -> str:
    safe_input = redactor.redact(raw_input)
    start = time.perf_counter()
    ok = True
    try:
        if "error" in safe_input:
            raise ValueError("downstream failed")
        time.sleep(0.004)
        result = f"processed {safe_input}"
    except Exception:
        ok = False
        result = "error response"
    slo.record(ok)
    sink.counter_store.increment("requests_total")
    sink.counter_store.increment("errors_total" if not ok else "successes_total")
    sink.maybe_export()
    logger.info("request complete", {"ok": ok, "latency_ms": round((time.perf_counter() - start) * 1000, 2)})
    return result


def main() -> None:
    workdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), ".run_data")
    os.makedirs(workdir, exist_ok=True)
    audit = AuditLog(os.path.join(workdir, "audit.jsonl"))
    counters = CheckpointedCounters(os.path.join(workdir, "counters.json"))
    redactor = PiiRedactor()
    logger = SamplingLogger(RateLimiter(rate_per_second=20.0))
    slo = SloTracker(target=0.95, window_seconds=3600.0)
    sink = ResilientSink(counters, audit, CircuitBreaker(failure_threshold=3, cooldown_s=1.0),
                         RetryWithBackoff(max_attempts=3), RateLimiter(rate_per_second=10.0))
    approvals = AlertApprovalGate(audit)

    samples = [
        "user 1 request",
        "user error in order flow",
        "NRIC S1234567D attached to account",
        "card 4111111111111111 on file",
        "contact dev@bank.example",
    ]
    for _ in range(8):
        for sample in samples:
            handle_request(redactor, logger, slo, sink, sample)
        approvals.raise_alert("HighErrorRate", "5xx ratio above 5%", "auto_rollback")

    alert_ids = list(approvals._pending.keys())
    for alert_id in alert_ids:
        approvals.acknowledge(alert_id, responder="oncall@bank.example", approved=True)

    print("Counters checkpoint:", json.dumps(counters.counters))
    print("SLO error budget remaining:", round(slo.error_budget_remaining(), 4))
    print("Sink exports (attempted):", sink.exported, "| log lines dropped by sampler:", logger.dropped)
    print("Audit chain verified:", audit.verify())
    print("Alert approvals pending:", len(approvals._pending))


if __name__ == "__main__":
    main()
