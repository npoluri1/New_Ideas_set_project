# AUTO-DOCUMENTATION: logical comments: examples/14-crewai/medium.py
# Purpose: A realistic CrewAI-style product slice: role-based agents with tools, sequential + hierarchical crews, and disk-persisted reports.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import argparse
import json
import os
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Callable, Dict, List, Optional


# Purpose: Define the class `Config` and its public responsibility.
# Important: Environment-driven knobs; no secrets are hard-coded anywhere in the module.
@dataclass
class Config:
    report_dir: str = field(default_factory=lambda: os.environ.get("CREW_REPORT_DIR", "crew_output"))
    max_agent_steps: int = int(os.environ.get("CREW_MAX_STEPS", "5"))


# Purpose: Define the class `Tool` and its public responsibility.
# Important: Named callable a role-based agent can invoke; keeps tool surface explicit like CrewAI's @tool.
class Tool:
    def __init__(self, name: str, description: str, fn: Callable):
        self.name = name
        self.description = description
        self.fn = fn


# Purpose: Define the class `Agent` and its public responsibility.
# Important: Role + goal + backstory define WHO the agent is; tools define WHAT it can do; deterministic act() stands in for an LLM.
class Agent:
    def __init__(self, role: str, goal: str, backstory: str, tools: Optional[List[Tool]] = None):
        self.role = role
        self.goal = goal
        self.backstory = backstory
        self.tools = {t.name: t for t in (tools or [])}

    def execute(self, task: str, context: str) -> str:
        for name in ("web_search", "rag_query", "analyze_data", "review_output"):
            if name in self.tools and name in task.lower():
                return str(self.tools[name].fn(context or task))
        fallback = self.tools.get("summarize") or self.tools.get("default")
        if fallback:
            return str(fallback.fn(task))
        return f"[{self.role}] processed: {task[:120]}"


# Purpose: Define the class `Task` and its public responsibility.
# Important: The unit of work CrewAI assigns to an agent; expected_output is the quality contract.
class Task:
    def __init__(self, description: str, expected_output: str, agent_role: str):
        self.description = description
        self.expected_output = expected_output
        self.agent_role = agent_role
        self.result: str = ""
        self.duration_ms: float = 0.0


# Purpose: Define the class `Crew` and its public responsibility.
# Important: Runs a task list sequentially, or hierarchically with a manager delegating to the right specialist.
class Crew:
    def __init__(self, name: str, agents: List[Agent], tasks: List[Task], process: str = "sequential"):
        self.name = name
        self.agents = agents
        self.tasks = tasks
        self.process = process
        self.results: Dict[str, str] = {}

    def _agent(self, role: str) -> Agent:
        for agent in self.agents:
            if agent.role == role:
                return agent
        raise ValueError(f"no agent with role '{role}' registered in crew {self.name}")

    def kickoff(self) -> Dict[str, str]:
        if self.process == "hierarchical":
            return self._hierarchical()
        return self._sequential()

    def _sequential(self) -> Dict[str, str]:
        context = ""
        for task in self.tasks:
            task.result = self._agent(task.agent_role).execute(task.description, context)
            self.results[task.agent_role] = task.result
            context = task.result
        return self.results

    def _hierarchical(self) -> Dict[str, str]:
        manager = self._agent("Manager")
        plan = manager.execute("plan", "; ".join(t.description for t in self.tasks))
        self.results["Manager"] = plan
        context = plan
        for task in self.tasks:
            task.result = self._agent(task.agent_role).execute(
                f"delegate: {task.description}", context
            )
            self.results[task.agent_role] = task.result
            context = task.result
        return self.results

    def save_report(self, directory: str) -> Dict[str, str]:
        out = Path(directory)
        out.mkdir(parents=True, exist_ok=True)
        json_path = out / f"{self.name}.json"
        md_path = out / f"{self.name}.md"
        json_path.write_text(json.dumps(self.results, indent=2), encoding="utf-8")
        lines = [f"# Crew report: {self.name}", ""]
        for task in self.tasks:
            lines.append(f"## {task.agent_role} — {task.description}")
            lines.append(task.result)
            lines.append("")
        md_path.write_text("\n".join(lines), encoding="utf-8")
        return {"json": str(json_path), "markdown": str(md_path)}


# Purpose: Define the function `_build_crew` and its public responsibility.
# Important: Wires the specialist agents and task list for the demo scenario.
def _build_crew() -> Crew:
    researcher = Agent(
        role="Researcher",
        goal="Gather the latest market data on the sector",
        backstory="Research desk analyst with access to market feeds.",
        tools=[
            Tool("web_search", "Search the web", lambda q: f"Search results for '{q}': 3 articles found."),
            Tool("rag_query", "Query internal knowledge base", lambda q: f"KB answer: {q[:60]} (cached)."),
        ],
    )
    analyst = Agent(
        role="Analyst",
        goal="Turn research into a fair-value recommendation",
        backstory="Quant analyst who trusts numbers over narratives.",
        tools=[
            Tool("analyze_data", "Run statistical analysis", lambda d: f"Analysis: {d[:80]} -> fair value 102.40, upside 8%."),
        ],
    )
    critic = Agent(
        role="Critic",
        goal="Challenge the recommendation before release",
        backstory="Former risk manager; finds the hole in every thesis.",
        tools=[
            Tool("review_output", "Review and score output", lambda o: f"Review scored 0.84/1.00; 1 caution: {o[:60]}..."),
        ],
    )
    manager = Agent(
        role="Manager",
        goal="Plan the work and delegate to the right specialist",
        backstory="Crew lead who owns the final deliverable.",
        tools=[Tool("plan", "Create an execution plan", lambda t: f"Plan: split into {t}.")],
    )
    tasks = [
        Task("Research the regional banking sector", "List of 3 key data points", "Researcher"),
        Task("Produce a fair-value recommendation", "Price target with upside/downside", "Analyst"),
        Task("Risk-review the recommendation", "Pass/fail with cautions", "Critic"),
    ]
    return Crew(
        "sector_review",
        agents=[manager, researcher, analyst, critic],
        tasks=tasks,
        process=os.environ.get("CREW_PROCESS", "sequential"),
    )


# Purpose: Define the function `main` and its public responsibility.
# Important: CLI entry point: builds the crew, runs it, and persists the report.
def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="CrewAI-style crew runner (stdlib)")
    parser.add_argument("--process", choices=["sequential", "hierarchical"], default=os.environ.get("CREW_PROCESS", "sequential"))
    args = parser.parse_args(argv)

    config = Config()
    crew = _build_crew()
    crew.process = args.process
    try:
        crew.kickoff()
    except ValueError as exc:
        print(f"crew error: {exc}", file=sys.stderr)
        return 1

    paths = crew.save_report(config.report_dir)
    print(f"crew '{crew.name}' ({crew.process}) completed at {datetime.now().isoformat()}")
    print("reports:", paths)
    return 0


if __name__ == "__main__":
    sys.exit(main())
