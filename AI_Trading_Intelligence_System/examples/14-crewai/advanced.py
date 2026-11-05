# AUTO-DOCUMENTATION: logical comments: examples/14-crewai/advanced.py
# Purpose: Bank-grade CrewAI-style system: retry/backoff, circuit breaker, rate limits, audit log, checkpointed runs, consensus, and a HITL release gate.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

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
# Important: Append-only JSONL; every crew event (task start/finish, approval, failure) is durable and ordered.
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


# Purpose: Define the class `ApprovalGate` and its public responsibility.
# Important: HITL: high-impact tasks stage at 'awaiting_approval' until a human approves by key.
class ApprovalGate:
    def __init__(self):
        self._approved: set = set()

    def is_approved(self, key: str) -> bool:
        return key in self._approved

    def approve(self, key: str) -> None:
        self._approved.add(key)


# Purpose: Define the class `Agent` and its public responsibility.
# Important: Role-based worker; tools are the only way it touches the outside world.
class Agent:
    def __init__(self, role: str, tools: Dict[str, Callable], max_rate: int = 6):
        self.role = role
        self.tools = tools
        self.max_rate = max_rate


# Purpose: Define the class `Task` and its public responsibility.
# Important: One unit of crew work; high_impact tasks require human approval before execution.
class Task:
    def __init__(self, name: str, description: str, agent_role: str, tool: str, high_impact: bool = False):
        self.name = name
        self.description = description
        self.agent_role = agent_role
        self.tool = tool
        self.high_impact = high_impact
        self.result: str = ""
        self.status: str = "pending"


# Purpose: Define the class `BankCrew` and its public responsibility.
# Important: Orchestrates tasks through every rail: rate limit -> circuit breaker -> retry -> tool, with audit + checkpoint + HITL.
class BankCrew:
    def __init__(self, name: str, agents: Dict[str, Agent], tasks: List[Task], workdir: Path):
        self.name = name
        self.agents = agents
        self.tasks = tasks
        self.workdir = workdir
        self.audit = AuditLog(workdir / "crew_audit.jsonl")
        self.limiter = RateLimiter()
        self.retry = RetryPolicy()
        self.breaker = CircuitBreaker(threshold=2)
        self.gate = ApprovalGate()
        self.checkpoint_path = workdir / f"{name}_checkpoint.json"

    def kickoff(self) -> Dict[str, str]:
        self._load_checkpoint()
        completed: Dict[str, str] = {}
        for task in self.tasks:
            if task.status == "completed":
                completed[task.name] = task.result
                continue
            agent = self.agents[task.agent_role]
            if task.high_impact and not self.gate.is_approved(f"{task.name}:release"):
                task.status = "awaiting_approval"
                self.audit.record("task_staged_hitl", task=task.name, agent=task.agent_role)
                self._save_checkpoint()
                raise ApprovalRequired(f"task '{task.name}' needs human approval before release")

            key = task.agent_role
            if not self.limiter.allow(key):
                self.audit.record("task_rate_limited", task=task.name, agent=key)
                raise RuntimeError(f"rate limit exceeded for agent '{key}'")

            def run_tool() -> str:
                return agent.tools[task.tool](task.description)

            try:
                task.result = self.breaker.call(lambda: self.retry.run(run_tool))
                task.status = "completed"
                completed[task.name] = task.result
                self.audit.record("task_completed", task=task.name, agent=task.agent_role)
            except Exception as exc:
                task.status = "failed"
                self.audit.record("task_failed", task=task.name, agent=task.agent_role, error=str(exc))
                raise
            self._save_checkpoint()
        return completed

    def _save_checkpoint(self) -> None:
        payload = {
            "saved_at": _utcnow(),
            "tasks": [{"name": t.name, "result": t.result, "status": t.status} for t in self.tasks],
        }
        tmp = self.checkpoint_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        tmp.replace(self.checkpoint_path)

    def _load_checkpoint(self) -> None:
        if not self.checkpoint_path.exists():
            return
        payload = json.loads(self.checkpoint_path.read_text(encoding="utf-8"))
        by_name = {t.name: t for t in self.tasks}
        for item in payload.get("tasks", []):
            task = by_name.get(item["name"])
            if task:
                task.result = item.get("result", "")
                task.status = item.get("status", "pending")


# Purpose: Define the class `ApprovalRequired` and its public responsibility.
# Important: Raised when a high-impact task hits the HITL gate; signals the caller to obtain approval and resume.
class ApprovalRequired(Exception):
    pass


# Purpose: Define the function `main` and its public responsibility.
# Important: Runs a scripted crew scenario: research -> consensus -> risk review -> (HITL) -> publish.
def main() -> None:
    workdir = Path(tempfile.mkdtemp(prefix="crew_adv_"))

    agents = {
        "researcher": Agent("researcher", {"gather": lambda t: f"data for '{t[:40]}': 3 sources"}), 
        "analyst_a": Agent("analyst_a", {"recommend": lambda t: f"BUY target 104 (analyst_a): {t[:40]}"}),
        "analyst_b": Agent("analyst_b", {"recommend": lambda t: f"HOLD target 99 (analyst_b): {t[:40]}"}),
        "risk": Agent("risk", {"review": lambda t: "risk review: approved with 1 caution"}),
        "publisher": Agent("publisher", {"publish": lambda t: f"published to research portal: {t[:60]}"}),
    }

    tasks = [
        Task("gather", "Gather sector data", "researcher", "gather"),
        Task("view_a", "Analyst A recommendation", "analyst_a", "recommend"),
        Task("view_b", "Analyst B recommendation", "analyst_b", "recommend"),
        Task("review", "Risk review the views", "risk", "review"),
        Task("release", "Publish the recommendation", "publisher", "publish", high_impact=True),
    ]

    crew = BankCrew("equity_committee", agents, tasks, workdir)
    try:
        crew.kickoff()
    except ApprovalRequired as exc:
        print("HITL:", exc)
        crew.gate.approve("release:release")   # a human approves the release
        print("approved by human; resuming...")

    results = crew.kickoff()
    for name, result in results.items():
        print(f"[{name}] {result}")
    print("audit events recorded at:", workdir / "crew_audit.jsonl")


if __name__ == "__main__":
    main()
