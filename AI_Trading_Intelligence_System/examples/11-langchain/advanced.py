# AUTO-DOCUMENTATION: logical comments: examples/11-langchain/advanced.py
# Purpose: Bank-grade runnable chain: retry/backoff, circuit breaker, rate limit,
#          idempotency, checkpoints, hash-chained audit, memory, and callbacks.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import hashlib
import json
import time
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional


# ── Resilience primitives ─────────────────────────────────────────────────────
# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CircuitBreaker:
    def __init__(self, failure_threshold: int = 5, cooldown_seconds: float = 20.0):
        self.failure_threshold = failure_threshold
        self.cooldown = cooldown_seconds
        self._failures = 0
        self._opened_at: Optional[float] = None

    def allow(self) -> bool:
        if self._opened_at is None:
            return True
        if time.monotonic() - self._opened_at >= self.cooldown:
            self._failures = 0
            self._opened_at = None
            return True
        return False

    def record_success(self) -> None:
        self._failures = 0
        self._opened_at = None

    def record_failure(self) -> None:
        self._failures += 1
        if self._failures >= self.failure_threshold:
            self._opened_at = self._opened_at or time.monotonic()


# Purpose: Define the class `RetryWithBackoff` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RetryWithBackoff:
    def __init__(self, max_attempts: int = 3, base_delay: float = 0.1):
        self.max_attempts = max_attempts
        self.base_delay = base_delay

    def run(self, fn: Callable, *args, **kwargs) -> Any:
        attempt = 0
        while True:
            try:
                return fn(*args, **kwargs)
            except Exception:
                attempt += 1
                if attempt >= self.max_attempts:
                    raise
                time.sleep(min(self.base_delay * (2 ** attempt), 1.0))


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RateLimiter:
    def __init__(self, limit: int = 30, window_seconds: float = 60.0):
        self.limit = limit
        self.window = window_seconds
        self._buckets: Dict[str, List[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        bucket = self._buckets.setdefault(key, [])
        bucket[:] = [t for t in bucket if now - t < self.window]
        if len(bucket) >= self.limit:
            return False
        bucket.append(now)
        return True


# Purpose: Define the class `HashChainedAudit` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class HashChainedAudit:
    def __init__(self, path: str):
        self.path = Path(path)
        self._chain = self._load_tail()

    def _load_tail(self) -> str:
        """Resume the chain from the last record so appends stay linked."""
        if not self.path.exists():
            return "GENESIS"
        lines = self.path.read_text(encoding="utf-8").splitlines()
        return json.loads(lines[-1]).get("_hash", "GENESIS") if lines else "GENESIS"

    def write(self, record: Dict[str, Any]) -> str:
        record["_prev_hash"] = self._chain
        payload = json.dumps(record, default=str, sort_keys=True)
        digest = hashlib.sha256(payload.encode("utf-8")).hexdigest()
        record["_hash"] = digest
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, default=str) + "\n")
        self._chain = digest
        return digest

    def verify(self) -> bool:
        prev = "GENESIS"
        if not self.path.exists():
            return True
        for line in self.path.read_text(encoding="utf-8").splitlines():
            record = json.loads(line)
            stored = record.pop("_hash")
            payload = json.dumps(record, default=str, sort_keys=True)
            if record.pop("_prev_hash") != prev:
                return False
            if hashlib.sha256(payload.encode("utf-8")).hexdigest() != stored:
                return False
            prev = stored
        return True


# ── Runnable chain ────────────────────────────────────────────────────────────
# Purpose: Define the class `CallbackHandler` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CallbackHandler:
    def __init__(self):
        self.events: List[Dict[str, Any]] = []

    def emit(self, event: str, name: str, payload: Any) -> None:
        self.events.append({"event": event, "step": name, "ts": time.time(),
                            "payload": str(payload)[:140]})


# Purpose: Define the class `Runnable` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Runnable:
    def __init__(self, name: str, callbacks: Optional[List[CallbackHandler]] = None):
        self.name = name
        self.callbacks = callbacks or []

    def _emit(self, event: str, payload: Any) -> None:
        for cb in self.callbacks:
            cb.emit(event, self.name, payload)

    def invoke(self, inputs: Any) -> Any:
        raise NotImplementedError

    def __or__(self, other: "Runnable") -> "Runnable":
        return RunnableSequence(self, other)


# Purpose: Define the class `RunnableSequence` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RunnableSequence(Runnable):
    def __init__(self, first: Runnable, second: Runnable,
                 callbacks: Optional[List[CallbackHandler]] = None):
        super().__init__(name=f"{first.name}->{second.name}",
                         callbacks=callbacks if callbacks is not None
                         else (first.callbacks or second.callbacks))
        self.first = first
        self.second = second

    def invoke(self, inputs: Any) -> Any:
        self._emit("start", inputs)
        result = self.second.invoke(self.first.invoke(inputs))
        self._emit("end", result)
        return result


# Purpose: Define the class `PromptTemplate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PromptTemplate(Runnable):
    def __init__(self, template: str, callbacks=None):
        super().__init__("PromptTemplate", callbacks)
        self.template = template

    def invoke(self, inputs: dict) -> str:
        return self.template.format(**inputs)


# Purpose: Define the class `FakeLLM` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class FakeLLM(Runnable):
    def __init__(self, callbacks=None):
        super().__init__("FakeLLM", callbacks)

    def invoke(self, prompt: str) -> dict:
        return {"text": f"answer for: {prompt}", "tokens": len(prompt) // 4}


# Purpose: Define the class `StrOutputParser` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class StrOutputParser(Runnable):
    def __init__(self, callbacks=None):
        super().__init__("StrOutputParser", callbacks)

    def invoke(self, result: dict) -> str:
        return result["text"]


# Purpose: Define the class `ProtectedChainRunner` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ProtectedChainRunner:
    """Executes any Runnable with bank-grade protections around the whole run."""

    def __init__(self, chain: Runnable, audit_path: str = "langchain_advanced_audit.jsonl",
                 checkpoint_path: str = "langchain_checkpoint.json"):
        self.chain = chain
        self.audit = HashChainedAudit(audit_path)
        self.checkpoint_path = Path(checkpoint_path)
        self.breaker = CircuitBreaker()
        self.retry = RetryWithBackoff()
        self.rate_limiter = RateLimiter()
        self._idempotency: Dict[str, Any] = {}

    def run(self, user: str, run_id: str, inputs: Dict[str, Any]) -> Dict[str, Any]:
        if not self.rate_limiter.allow(user):
            raise RuntimeError("rate limit exceeded")
        if run_id in self._idempotency:
            return {"replayed": True, "result": self._idempotency[run_id]}
        if not self.breaker.allow():
            raise RuntimeError("circuit breaker open")

        try:
            result = self.retry.run(self.chain.invoke, inputs)
            self.breaker.record_success()
        except Exception as exc:
            self.breaker.record_failure()
            raise

        self._idempotency[run_id] = result
        self._write_checkpoint(user, run_id, inputs, result)
        self.audit.write({"user": user, "run_id": run_id, "ok": True,
                          "inputs_preview": str(inputs)[:120]})
        return {"replayed": False, "result": result}

    def _write_checkpoint(self, user: str, run_id: str, inputs: Dict[str, Any],
                          result: Any) -> None:
        """Persist run state so interrupted work can be resumed."""
        data = {"user": user, "run_id": run_id, "inputs": inputs, "result": result,
                "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        self.checkpoint_path.write_text(json.dumps(data), encoding="utf-8")


# Purpose: Define the function `_remove` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _remove(path: str) -> None:
    """Best-effort delete with retries (Windows AV may briefly lock files)."""
    for _ in range(5):
        try:
            Path(path).unlink(missing_ok=True)
            return
        except PermissionError:
            time.sleep(0.1)


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main():
    audit_path = "langchain_advanced_audit.jsonl"
    checkpoint_path = "langchain_checkpoint.json"
    callbacks = [CallbackHandler()]

    chain = (PromptTemplate("Research {topic} for a {audience}.", callbacks)
             | FakeLLM(callbacks) | StrOutputParser(callbacks))

    runner = ProtectedChainRunner(chain, audit_path, checkpoint_path)
    first = runner.run("analyst-1", "run-001", {"topic": "FX exposure", "audience": "risk committee"})
    second = runner.run("analyst-1", "run-001", {"topic": "FX exposure", "audience": "risk committee"})
    print("first:", first["result"])
    print("second is replay:", second["replayed"])

    print("checkpoint written:", checkpoint_path)
    print("callback events:", len(callbacks[0].events))
    print("audit chain valid:", runner.audit.verify())

    _remove(audit_path)
    _remove(checkpoint_path)


if __name__ == "__main__":
    main()
