# AUTO-DOCUMENTATION: logical comments: examples/25-react-patterns/advanced.py
# Purpose: Bank-grade REAct engine. The ACTION:/FINAL: protocol is executed with
# retry + exponential backoff, a circuit breaker, per-user rate limits, tool
# idempotency, a JSONL audit trail, on-disk checkpoints, and a human-in-the-loop
# gate before high-impact actions. Observations are always sanitised.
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

_ACTION_RE = re.compile(r"ACTION:\s*([a-z_0-9]+)\s*(?:\((.*)\))?", re.IGNORECASE | re.DOTALL)
_FINAL_RE = re.compile(r"FINAL:\s*(.+)", re.IGNORECASE | re.DOTALL)


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Protects downstream services from a failing tool; once open, calls
# fail fast until the reset window allows a half-open probe.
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
# Important: Exponential backoff with jitter; retries are bounded so a broken
# tool cannot burn unbounded time or money.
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
# Important: Sliding-window limiter keyed by (user, tool); each tool call counts
# against the budget even across separate REAct runs.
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
# Important: Append-only, flushed per event; reasoning, actions, denials, and
# approvals all land here for post-hoc review.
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
# Important: The full loop state (context, steps, pending action) is persisted so
# an approved run can be resumed exactly where it paused.
class CheckpointStore:
    def __init__(self, directory: str = CHECKPOINT_DIR):
        self.directory = directory
        os.makedirs(directory, exist_ok=True)

    def save(self, run_id: str, state: Dict[str, Any]) -> None:
        with open(os.path.join(self.directory, f"{run_id}.json"), "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2)

    def load(self, run_id: str) -> Optional[Dict[str, Any]]:
        path = os.path.join(self.directory, f"{run_id}.json")
        if not os.path.exists(path):
            return None
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: High-impact actions are paused until a human approves the run; a
# non-approved run simply never executes the action.
class ApprovalGate:
    def __init__(self):
        self._status: Dict[str, str] = {}

    def request(self, run_id: str) -> None:
        self._status.setdefault(run_id, "pending")

    def approve(self, run_id: str) -> None:
        self._status[run_id] = "approved"

    def is_approved(self, run_id: str) -> bool:
        return self._status.get(run_id) == "approved"


# Purpose: Define the class `SettlementLedger` and its public responsibility.
# Important: Idempotency by key (run_id) means replaying a resumed run can never
# double-settle the same transfer.
class SettlementLedger:
    def __init__(self):
        self._entries: Dict[str, Dict[str, Any]] = {}

    def apply(self, key: str, to: str, amount: float) -> Dict[str, Any]:
        if key in self._entries:
            return {"deduped": True, "entry": self._entries[key]}
        entry = {"key": key, "to": to, "amount": amount, "ts": time.time()}
        self._entries[key] = entry
        return {"deduped": False, "entry": entry}

    def total_entries(self) -> int:
        return len(self._entries)


# Purpose: Define the class `REActEngine` and its public responsibility.
# Important: Single governed execution path for every ACTION: parse -> allowlist
# -> HITL gate -> rate limit -> breaker -> retry -> audit -> sanitised observation.
class REActEngine:
    HIGH_IMPACT = ("transfer",)

    def __init__(self, model: Callable, max_iterations: int = 8,
                 max_time_seconds: int = 30):
        self.model = model
        self.max_iterations = max_iterations
        self.max_time_seconds = max_time_seconds
        self.tools: Dict[str, Callable] = {}
        self.tool_limits: Dict[str, int] = {}
        self.tool_meta: Dict[str, Dict[str, Any]] = {}
        self.audit = AuditLog()
        self.checkpoints = CheckpointStore()
        self.gate = ApprovalGate()
        self.breaker = CircuitBreaker()
        self.retry = RetryPolicy()
        self.rate = RateLimiter()
        self.ledger = SettlementLedger()

    def register_tool(self, name: str, handler: Callable, rate_limit: int = 10,
                      high_impact: bool = False, idempotent: bool = True) -> None:
        self.tools[name] = handler
        self.tool_limits[name] = rate_limit
        self.tool_meta[name] = {"high_impact": high_impact, "idempotent": idempotent}

    # ---- the loop -----------------------------------------------------------------
    def run(self, task: str, user_ref: str = "anonymous") -> Dict[str, Any]:
        run_id = f"react_{uuid.uuid4().hex[:8]}"
        state = {
            "run_id": run_id, "task": task, "user_ref": user_ref,
            "status": "running", "steps": [], "context": task,
            "started_at": time.time(), "answer": "",
        }
        self.audit.record({"event": "react_start", "run": run_id, "task": task})
        state = self._loop(state)
        self.checkpoints.save(run_id, state)
        return state

    def resume(self, run_id: str) -> Dict[str, Any]:
        state = self.checkpoints.load(run_id)
        if not state:
            raise KeyError(f"no checkpoint for {run_id}")
        if state.get("status") == "completed":
            return state  # replay of a finished run is a no-op (idempotent)
        if not self.gate.is_approved(run_id):
            raise PermissionError(f"run {run_id} not approved by a human")
        self.audit.record({"event": "approval_granted", "run": run_id,
                           "tool": state["checkpoint"]["action"]})
        state = self._loop(state)
        self.checkpoints.save(run_id, state)
        return state

    def _loop(self, state: Dict[str, Any]) -> Dict[str, Any]:
        run_id = state["run_id"]
        start = time.time()
        iteration = state.get("iteration", 1)

        # Resume path: execute the previously gated action first.
        if state.get("checkpoint"):
            cp = state["checkpoint"]
            self._execute(state, cp["iteration"], cp["action"], cp["args"])
            iteration = cp["iteration"] + 1
            state["checkpoint"] = None

        while iteration <= self.max_iterations:
            if time.time() - start > self.max_time_seconds:
                state["status"] = "budget_exceeded"
                break

            content = str(self.model(state["context"], "system")["content"])
            state["steps"].append({"iteration": iteration, "reasoning": content})

            final_m = _FINAL_RE.search(content)
            if final_m:
                state["answer"] = final_m.group(1).strip()
                state["status"] = "completed"
                break

            action_m = _ACTION_RE.search(content)
            if not action_m:
                state["status"] = "failed"
                break

            action = action_m.group(1).lower()
            args = self._parse_args(action_m.group(2))

            if action not in self.tools:
                state["status"] = "denied"
                break

            # Human-in-the-loop: park the run until the action is approved.
            if self.tool_meta[action]["high_impact"] and not self.gate.is_approved(run_id):
                self.gate.request(run_id)
                state["status"] = "awaiting_approval"
                state["checkpoint"] = {"iteration": iteration, "action": action, "args": args}
                self.audit.record({"event": "approval_requested", "run": run_id, "tool": action})
                break

            self._execute(state, iteration, action, args)
            if state["status"] in ("failed", "rate_limited", "denied"):
                break
            iteration += 1
        else:
            state["status"] = "budget_exceeded"

        state["finished_at"] = time.time()
        self.audit.record({"event": "react_finish", "run": run_id, "status": state["status"]})
        return state

    # ---- governed tool execution ----------------------------------------------------
    def _execute(self, state: Dict[str, Any], iteration: int, action: str,
                 args: Dict[str, Any]) -> None:
        run_id = state["run_id"]
        user_key = f"{state['user_ref']}:{action}"

        if not self.rate.allow(user_key, self.tool_limits.get(action, 10)):
            state["status"] = "rate_limited"
            self.audit.record({"event": "rate_limited", "run": run_id, "tool": action})
            return

        if not self.breaker.allow():
            state["status"] = "failed"
            self.audit.record({"event": "circuit_open", "run": run_id, "tool": action})
            return

        attempt = 0
        while True:
            attempt += 1
            try:
                if action == "transfer":
                    result = self.tools[action](key=run_id, **args)
                else:
                    result = self.tools[action](**args)
                self.breaker.record_success()
                observation = self._sanitize(result)
                state["steps"][-1].update(action=action, args=args, observation=observation)
                state["context"] = f"{state['context']}\n\nObservation ({action}): {observation}"
                self.audit.record({"event": "tool_success", "run": run_id,
                                   "tool": action, "attempt": attempt})
                return
            except Exception as exc:
                self.breaker.record_failure()
                self.audit.record({"event": "tool_failure", "run": run_id,
                                   "tool": action, "attempt": attempt, "error": str(exc)})
                if attempt >= self.retry.max_attempts:
                    state["status"] = "failed"
                    state["steps"][-1].update(action=action, args=args,
                                              observation=f"tool error: {self._sanitize(str(exc))}")
                    return
                time.sleep(self.retry.delay_for(attempt))

    # ---- helpers ---------------------------------------------------------------------
    def _parse_args(self, raw: Optional[str]) -> Dict[str, str]:
        args: Dict[str, str] = {}
        if not raw:
            return args
        for part in re.split(r"[,\n]", raw):
            if "=" in part:
                key, _, value = part.partition("=")
                args[key.strip()] = value.strip().strip('"').strip("'")
        return args

    def _sanitize(self, text: str) -> str:
        # Dicts are flattened to key=value text so the model sees parseable
        # markers (e.g. 'price=180.0') in the observation, not a Python repr.
        if isinstance(text, dict):
            text = " ".join(f"{k}={v}" for k, v in text.items())
        else:
            text = str(text)
        text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", " ", text)
        return text[:2000]


# Purpose: Define the function `build_model` and its public responsibility.
# Important: Deterministic model emitting genuine REAct text; its decisions depend
# on which markers already appear in the prompt (thought -> action chain).
def build_model() -> Callable:
    def model(prompt: str, system: str) -> Dict[str, Any]:
        if "spot" in prompt.lower():
            pair_match = re.search(r"\b([A-Z]{6})\b", prompt)
            pair = pair_match.group(1) if pair_match else "EURUSD"
            if "fx_spot(" in prompt or f"({pair}=" in prompt:
                return {"content": f"FINAL: spot check {pair} complete", "tokens": 6}
            return {"content": f"ACTION: fx_spot(pair={pair})", "tokens": 6}
        if "price=" not in prompt:
            return {"content": "ACTION: price_of(symbol=SPY)", "tokens": 8}
        if "total=" not in prompt:
            m = re.search(r"price=([\d.]+)", prompt)
            return {"content": f"ACTION: apply_tax(amount={m.group(1)}, rate=0.07)",
                    "tokens": 10}
        if "transfer" not in prompt:
            m = re.search(r"total=([\d.]+)", prompt)
            return {"content": f"ACTION: transfer(to=clearing-acct, amount={m.group(1)})",
                    "tokens": 10}
        return {"content": "FINAL: settlement completed once", "tokens": 6}
    return model


# Purpose: Define the class `SpotService` and its public responsibility.
# Important: Stands in for an FX spot feed; a transient first failure demonstrates
# retry-with-backoff, a persistent failure demonstrates the circuit breaker.
class SpotService:
    def __init__(self):
        self._failed_once: set = set()
        self._persistent_fail: set = set()

    def spot(self, pair: str) -> Dict[str, Any]:
        if pair in self._persistent_fail:
            raise RuntimeError("spot feed down (persistent)")
        if pair not in self._failed_once:
            self._failed_once.add(pair)
            raise RuntimeError("spot feed timeout (transient)")
        return {"pair": pair, "price": 1.19}

    def mark_persistent_failure(self, pair: str) -> None:
        self._persistent_fail.add(pair)


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point demonstrating HITL approval with idempotent resume,
# retry with backoff, the circuit breaker, and rate limiting end to end.
def main() -> None:
    engine = REActEngine(model=build_model())
    engine.register_tool("price_of", lambda symbol: {"price": 180.0}, rate_limit=3)
    engine.register_tool("apply_tax", lambda amount, rate: {"total": float(amount) * (1 + float(rate))}, rate_limit=5)
    engine.register_tool("transfer", engine.ledger.apply, rate_limit=2, high_impact=True)

    # Run 1: pricing + tax + transfer. The transfer pauses for human approval.
    run = engine.run("price SPY, apply tax, settle", user_ref="alice")
    print(f"Run {run['run_id']} status={run['status']} "
          f"pending={run.get('checkpoint', {}).get('action')}")
    engine.gate.approve(run["run_id"])
    resumed = engine.resume(run["run_id"])
    print(f"Resumed status={resumed['status']} answer={resumed['answer']}")
    engine.resume(run["run_id"])  # replay must be idempotent
    print(f"Settlement ledger entries after double resume: {engine.ledger.total_entries()} (expected 1)")

    # Run 2: spot feed down persistently -> retries exhaust, breaker opens.
    spot_service = SpotService()
    engine.register_tool("fx_spot", spot_service.spot, rate_limit=10)
    spot_service.mark_persistent_failure("EURUSD")
    run2 = engine.run("check EURUSD spot", user_ref="bob")
    print(f"Run2 status={run2['status']} breaker={engine.breaker.state}")
    run3 = engine.run("check GBPAUD spot", user_ref="carol")
    print(f"Run3 status={run3['status']} (breaker {engine.breaker.state} short-circuits)")

    # Rate limiting: 5 rapid calls against a window limit of 3 for the same
    # (user, tool); the sliding window refuses the 4th and 5th.
    allowed = [engine.rate.allow("heavy:price_of", engine.tool_limits["price_of"])
               for _ in range(5)]
    print(f"5 rapid price_of calls allowed: {allowed} "
          f"(limit = {engine.tool_limits['price_of']})")

    engine.audit.close()
    print(f"Audit trail: {AUDIT_PATH}")


if __name__ == "__main__":
    main()
