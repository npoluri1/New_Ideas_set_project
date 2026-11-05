# AUTO-DOCUMENTATION: logical comments: examples/08-multi-agents/medium.py
# Purpose: A realistic multi-agent orchestrator implementing five collaboration
# patterns (sequential, parallel, hierarchical, reflect, tool-call) over a team
# of role-specialised agents, with per-run traces persisted to disk.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import json
import os
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional

LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "workflows.json")


# Purpose: Define the class `Agent` and its public responsibility.
# Important: A specialist agent has one deterministic skill and a role tag the
# orchestrator uses to route work; feedback lets the reflect pattern iterate.
class Agent:
    """A role-specialised worker with a deterministic skill."""

    def __init__(self, name: str, role: str, skill):
        self.name = name
        self.role = role
        self.skill = skill
        self.calls = 0

    def run(self, task: str, feedback: str = "") -> str:
        self.calls += 1
        return self.skill(task, feedback)


def _plan_skill(task: str, feedback: str) -> str:
    return f"PLAN for '{task}': (1) gather data (2) analyse (3) publish"


def _research_skill(task: str, feedback: str) -> str:
    hint = f" revised by feedback: {feedback[:60]}" if feedback else ""
    return f"RESEARCH: 3 sources found on '{task}'{hint}"


def _analyse_skill(task: str, feedback: str) -> str:
    hint = f" revised by feedback: {feedback[:60]}" if feedback else ""
    return f"ANALYSIS: trend positive, risk medium{hint}"


def _execute_skill(task: str, feedback: str) -> str:
    return f"OUTPUT: published brief for '{task}'"


def _critic_skill(task: str, feedback: str) -> str:
    return f"CRITIQUE: coverage good; add scenario stress-test"


# Purpose: Define the class `AgentOrchestrator` and its public responsibility.
# Important: One coordinator owns routing and result merging; agents never talk
# to each other directly, which keeps control flow auditable and bounded.
class AgentOrchestrator:
    """Coordinates a team of specialist agents across five patterns."""

    def __init__(self, log_path: str = LOG_PATH):
        self.log_path = log_path
        self.agents: Dict[str, Agent] = {}
        self.history: List[Dict[str, object]] = []

    def register(self, agent: Agent) -> None:
        self.agents[agent.name] = agent

    def _by_role(self, role: str) -> List[Agent]:
        return [a for a in self.agents.values() if a.role == role]

    # ---- the five collaboration patterns ---------------------------------------
    def sequential(self, objective: str, order: List[str]) -> str:
        message = objective
        for name in order:
            message = self.agents[name].run(message)
        return message

    def parallel(self, objective: str, names: List[str]) -> str:
        results: List[Optional[str]] = [None] * len(names)

        def worker(i: int, name: str) -> None:
            results[i] = self.agents[name].run(objective)

        threads = [threading.Thread(target=worker, args=(i, n)) for i, n in enumerate(names)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        return " | ".join(r or "" for r in results)

    def hierarchical(self, objective: str) -> str:
        planner = self._by_role("planner")[0]
        plan = planner.run(objective)
        workers = self._by_role("researcher") + self._by_role("analyst")
        parts = [w.run(plan) for w in workers]
        critic = self._by_role("critic")[0]
        review = critic.run("; ".join(parts))
        return f"{plan}\n{review}\n{' | '.join(parts)}"

    def reflect(self, objective: str, names: List[str], rounds: int = 2) -> str:
        feedback = ""
        result = ""
        for r in range(rounds):
            parts = [self.agents[n].run(objective, feedback) for n in names]
            result = " | ".join(parts)
            feedback = self._by_role("critic")[0].run(result)
        return f"{result} | {feedback}"

    def tool_call(self, objective: str) -> str:
        # Router picks a worker from a keyword in the objective (tool-call pattern).
        chosen = next((n for n in ("executor", "analyst", "researcher")
                       if n in objective.lower()), "researcher")
        agent = self.agents[chosen]
        return f"ROUTED to {agent.name}: {agent.run(objective)}"

    # ---- orchestration entry point ---------------------------------------------
    def orchestrate(self, objective: str, pattern: str,
                    names: Optional[List[str]] = None) -> Dict[str, object]:
        start = time.time()
        handlers = {
            "sequential": lambda: self.sequential(objective, names or []),
            "parallel": lambda: self.parallel(objective, names or []),
            "hierarchical": lambda: self.hierarchical(objective),
            "reflect": lambda: self.reflect(objective, names or []),
            "tool-call": lambda: self.tool_call(objective),
        }
        if pattern not in handlers:
            raise ValueError(f"unknown pattern '{pattern}'")
        result = handlers[pattern]()
        record = {
            "workflow_id": f"wf_{uuid.uuid4().hex[:8]}",
            "objective": objective,
            "pattern": pattern,
            "result": result[:300],
            "latency_ms": round((time.time() - start) * 1000, 2),
            "finished_at": datetime.now().isoformat(),
        }
        self.history.append(record)
        self._persist()
        return record

    def _persist(self) -> None:
        with open(self.log_path, "w", encoding="utf-8") as fh:
            json.dump(self.history, fh, indent=2)


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point exercising all five patterns over one agent team.
def main() -> None:
    team = AgentOrchestrator()
    for spec in (
        ("planner", _plan_skill),
        ("researcher", _research_skill),
        ("analyst", _analyse_skill),
        ("executor", _execute_skill),
        ("critic", _critic_skill),
    ):
        team.register(Agent(spec[0], spec[0], spec[1]))

    for pattern in ("sequential", "parallel", "hierarchical", "reflect", "tool-call"):
        names = [n for n in ("planner", "researcher", "analyst", "executor", "critic")
                 if n in team.agents and pattern in ("sequential", "parallel", "reflect")
                 and n in ("researcher", "analyst")]
        if pattern == "sequential":
            names = ["researcher", "analyst", "executor"]
        if pattern == "parallel":
            names = ["researcher", "analyst"]
        if pattern == "reflect":
            names = ["researcher", "analyst"]
        record = team.orchestrate("APAC equities outlook", pattern, names)
        print(f"[{record['pattern']:>12}] {record['result'][:90]}")

    print(f"Workflow history persisted to {team.log_path}")


if __name__ == "__main__":
    main()
