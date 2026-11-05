# AUTO-DOCUMENTATION: logical comments: examples/27-autogen/advanced.py
# Purpose: Bank-grade AutoGen-style system: every tool call rides rate-limit -> circuit-breaker -> retry rails, messages are idempotency-deduped, tool calls are audit-logged and costed, high-impact actions sit behind a HITL gate, and the whole conversation checkpoints so it can resume after a crash.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import hashlib
import json
import os
import tempfile
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional


def _utcnow() -> str:
    return datetime.utcnow().isoformat()


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Append-only JSONL; every chat/tool/approval event is durable and ordered (IM8 evidence trail).
class AuditLog:
    def __init__(self, path: Path):
        self.path = path

    def record(self, event: str, **detail) -> None:
        with self.path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps({"ts": _utcnow(), "event": event, **detail}) + "\n")


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Sliding-window limit per agent so no single agent can burn the shared tool budget.
class RateLimiter:
    def __init__(self, max_per_minute: int = 6):
        self.max_per_minute = max_per_minute
        self._hits: Dict[str, List[float]] = {}

    def allow(self, key: str) -> bool:
        now = time.monotonic()
        bucket = self._hits.setdefault(key, [])
        bucket[:] = [t for t in bucket if now - t < 60.0]
        if len(bucket) >= self.max_per_minute:
            return False
        bucket.append(now)
        return True


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Exponential backoff for transient tool failures; permanent errors still escalate after the budget.
class RetryPolicy:
    def __init__(self, attempts: int = 3, base_delay: float = 0.05, max_delay: float = 0.4):
        self.attempts = attempts
        self.base_delay = base_delay
        self.max_delay = max_delay

    def run(self, fn: Callable[[], str]) -> str:
        last: Optional[Exception] = None
        for attempt in range(self.attempts):
            try:
                return fn()
            except Exception as exc:
                last = exc
                time.sleep(min(self.base_delay * (2 ** attempt), self.max_delay))
        raise RuntimeError(f"tool call failed after {self.attempts} attempts: {last}")


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: Trips on repeated tool failures; protects downstream services from a storm of retries.
class CircuitBreaker:
    def __init__(self, threshold: int = 3, cooldown: float = 1.5):
        self.threshold = threshold
        self.cooldown = cooldown
        self.failures = 0
        self.state = "closed"
        self.opened_at = 0.0

    def call(self, fn: Callable[[], str]) -> str:
        if self.state == "open":
            if time.monotonic() - self.opened_at > self.cooldown:
                self.state = "half_open"
            else:
                raise RuntimeError("circuit open: tool surface unavailable")
        try:
            result = fn()
        except Exception as exc:
            self.failures += 1
            if self.failures >= self.threshold:
                self.state = "open"
                self.opened_at = time.monotonic()
            raise exc
        self.failures = 0
        self.state = "closed"
        return result


# Purpose: Define the class `IdempotencyGuard` and its public responsibility.
# Important: Dedups by a deterministic content hash so replaying a checkpoint never double-executes a tool call.
class IdempotencyGuard:
    def __init__(self):
        self._seen: Dict[str, str] = {}

    def fingerprint(self, *parts: str) -> str:
        raw = "|".join(parts)
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]

    def apply(self, key: str, fn: Callable[[], str]) -> str:
        if key in self._seen:
            return self._seen[key]
        result = fn()
        self._seen[key] = result
        return result


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: HITL: high-impact tool calls stage as 'awaiting_approval' until a human approves by key.
class ApprovalGate:
    def __init__(self):
        self._approved: set = set()

    def is_approved(self, key: str) -> bool:
        return key in self._approved

    def approve(self, key: str) -> None:
        self._approved.add(key)


# Purpose: Define the class `CostTracker` and its public responsibility.
# Important: Estimates per-turn token/cost so a runaway conversation is billable and bounded.
class CostTracker:
    def __init__(self, per_turn: float = 0.001):
        self.per_turn = per_turn
        self.turns = 0
        self.cost = 0.0

    def add_turn(self) -> None:
        self.turns += 1
        self.cost += self.per_turn


# Purpose: Define the class `ToolCall` and its public responsibility.
# Important: A named tool invocation with arguments; high_impact calls require human approval before execution.
@dataclass
class ToolCall:
    name: str
    arg: str
    high_impact: bool = False


# Purpose: Define the class `Agent` and its public responsibility.
# Important: A role-based participant; tools are the only way it touches the outside world.
class Agent:
    def __init__(self, name: str, role: str, tools: List[ToolCall]):
        self.name = name
        self.role = role
        self.tools = tools


# Purpose: Define the class `GroupChatManager` and its public responsibility.
# Important: Orchestrates the conversation through every rail: rate limit -> idempotency -> circuit breaker -> retry -> tool, with audit + HITL + checkpoint + cost.
class GroupChatManager:
    def __init__(self, name: str, agents: List[Agent], workdir: Path, max_turns: int = 8):
        self.name = name
        self.agents = {agent.name: agent for agent in agents}
        self.workdir = workdir
        self.max_turns = max_turns
        self.audit = AuditLog(workdir / "chat_audit.jsonl")
        self.limiter = RateLimiter()
        self.retry = RetryPolicy()
        self.breaker = CircuitBreaker(threshold=2)
        self.guard = IdempotencyGuard()
        self.gate = ApprovalGate()
        self.cost = CostTracker()
        self.messages: List[Dict[str, str]] = []
        self.agenda = ["researcher", "analyst", "risk", "trader"]
        self.step = 0
        self.checkpoint_path = workdir / f"{name}_checkpoint.json"
        self._tools: Dict[str, Callable[[str], str]] = {}

    def register_tool(self, call: ToolCall, fn: Callable[[str], str]) -> None:
        self._tools[call.name] = fn

    def run(self, first_message: str) -> List[Dict[str, str]]:
        self._load_checkpoint()
        if not self.messages:
            self.messages.append({"sender": "user_proxy", "content": first_message})
        for _turn in range(1, self.max_turns + 1):
            speaker = self._next_speaker()
            if speaker is None:
                self.messages.append({"sender": "user_proxy", "content": "TERMINATE: session budget reached."})
                break
            latest = self.messages[-1]["content"]
            call = self._plan_call(speaker, latest)
            if call is None:
                self.messages.append({"sender": speaker.name, "content": "TERMINATE: no further action."})
                break

            if not self.limiter.allow(speaker.name):
                self.audit.record("rate_limited", agent=speaker.name, tool=call.name)
                raise RuntimeError(f"rate limit exceeded for agent '{speaker.name}'")

            if call.high_impact and not self.gate.is_approved(call.name):
                self.messages.append(
                    {"sender": speaker.name, "content": f"HITL: '{call.name}' awaits human approval."}
                )
                self.audit.record("hitl_staged", agent=speaker.name, tool=call.name)
                self._save_checkpoint()
                raise ApprovalRequired(f"tool '{call.name}' needs human approval before execution")

            key = self.guard.fingerprint(speaker.name, call.name, call.arg)
            def execute() -> str:
                return self._tools[call.name](call.arg)

            try:
                result = self.breaker.call(lambda: self.retry.run(lambda: self.guard.apply(key, execute)))
                self.cost.add_turn()
                self.audit.record("tool_ok", agent=speaker.name, tool=call.name, result=result[:80])
            except Exception as exc:
                self.audit.record("tool_failed", agent=speaker.name, tool=call.name, error=str(exc))
                raise

            self.messages.append({"sender": speaker.name, "content": f"[{speaker.role}] {result}"})
            self.step += 1
            self._save_checkpoint()

        return self.messages

    def _next_speaker(self) -> Optional[Agent]:
        if self.step >= len(self.agenda):
            return None
        return self.agents[self.agenda[self.step]]

    def _plan_call(self, agent: Agent, latest: str) -> Optional[ToolCall]:
        history = " ".join(m["content"] for m in self.messages).lower()
        for call in agent.tools:
            if call.name in history:
                return call
        return agent.tools[0] if agent.tools else None

    def _save_checkpoint(self) -> None:
        payload = {
            "saved_at": _utcnow(),
            "messages": self.messages,
            "step": self.step,
            "seen": self.guard._seen,
        }
        tmp = self.checkpoint_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(self.checkpoint_path)

    def _load_checkpoint(self) -> None:
        if not self.checkpoint_path.exists():
            return
        payload = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        self.messages = payload.get("messages", [])
        self.step = payload.get("step", 0)
        self.guard._seen = payload.get("seen", {})


# Purpose: Define the class `ApprovalRequired` and its public responsibility.
# Important: Raised when a high-impact tool hits the HITL gate; signals the caller to obtain approval and resume.
class ApprovalRequired(Exception):
    pass


# Purpose: Define the function `main` and its public responsibility.
# Important: Runs a scripted trading-desk conversation: research -> analyze -> risk review -> (HITL) -> place order, then resumes from the checkpoint after approval.
def main() -> None:
    workdir = Path(tempfile.mkdtemp(prefix="autogen_adv_"))

    tools = {
        "web_search": lambda q: f"data for '{q}': 3 sources",
        "analyze_data": lambda d: "fair value 102.40, upside 8%",
        "review_output": lambda o: "risk review: approved with 1 caution",
        "place_order": lambda o: "order 1,000 shares @ 101.90 accepted",
    }

    agents = [
        Agent("researcher", "Research", [ToolCall("web_search", "search")]),
        Agent("analyst", "Quant", [ToolCall("analyze_data", "analyze")]),
        Agent("risk", "Risk", [ToolCall("review_output", "review")]),
        Agent("trader", "Execution", [ToolCall("place_order", "place_order", high_impact=True)]),
    ]

    manager = GroupChatManager("trading_desk", agents, workdir, max_turns=6)
    for call in agents[0].tools + agents[1].tools + agents[2].tools + agents[3].tools:
        manager.register_tool(call, tools[call.name])

    try:
        manager.run("search regional banks, analyze the data, review it, then place_order a small position")
    except ApprovalRequired as exc:
        print("HITL:", exc)
        manager.gate.approve("place_order")
        print("approved by human; resuming from checkpoint...")

    for message in manager.run("search regional banks, analyze the data, review it, then place_order a small position"):
        print(f"[{message['sender']}] {message['content']}")
    print("estimated cost: ${:.3f} across {} turns".format(manager.cost.cost, manager.cost.turns))
    print("audit events recorded at:", workdir / "chat_audit.jsonl")


if __name__ == "__main__":
    main()
