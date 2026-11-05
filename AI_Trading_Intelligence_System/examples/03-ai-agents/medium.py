# AUTO-DOCUMENTATION: logical comments: examples/03-ai-agents/medium.py
# Purpose: A realistic single-agent framework: role-specialised agents that each
# run their own ReAct loop against a tool allowlist, with step logging, error
# handling, a coordinator that chains roles, and a session log persisted to disk
# so runs are replayable and auditable.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import json
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "session_log.json")


# Purpose: Define the class `AgentConfig` and its public responsibility.
# Important: The allowlist is the only tool surface the agent may touch; a role
# can never invoke a tool that is not listed here.
@dataclass
class AgentConfig:
    role: str
    name: str
    description: str
    max_steps: int = 6
    allowlist: List[str] = field(default_factory=list)


# Purpose: Define the class `Tool` and its public responsibility.
# Important: Tools return error strings rather than raising, so a failure inside
# one tool is treated as an observation instead of crashing the agent loop.
class Tool:
    """A named, describable callable; the only thing an agent may invoke."""

    def __init__(self, name: str, description: str, func: Callable,
                 requires: Optional[List[str]] = None):
        self.name = name
        self.description = description
        self.func = func
        self.requires = requires or []

    def run(self, **kwargs: Any) -> str:
        missing = [k for k in self.requires if k not in kwargs]
        if missing:
            return f"error: missing arguments {missing}"
        try:
            return str(self.func(**kwargs))
        except Exception as exc:
            return f"error: {exc}"


# Purpose: Define the class `ScriptedModel` and its public responsibility.
# Important: Deterministic stand-in for a hosted LLM; decides per role whether to
# call a tool or emit the final answer, based on how many steps have run.
class ScriptedModel:
    """Returns a ReAct decision {thought, action, action_input} for a role."""

    def decide(self, role: str, task: str, context: Dict[str, Any],
               steps_taken: int) -> Dict[str, Any]:
        if role == "planner":
            return {
                "thought": "Decompose the objective into ordered phases.",
                "action": "final_answer",
                "action_input": {
                    "answer": f"1) Research: {task}\n2) Analyse findings\n3) Publish brief",
                },
            }
        if role == "researcher":
            if steps_taken == 0:
                return {"thought": "Look up the topic first.",
                        "action": "search", "action_input": {"query": task}}
            return {"thought": "Enough evidence gathered.",
                    "action": "final_answer",
                    "action_input": {"answer": f"Findings on '{task}': market grew 12% YoY."}}
        if role == "analyst":
            if steps_taken == 0:
                return {"thought": "Run analysis over the findings.",
                        "action": "analyze",
                        "action_input": {"data": context.get("last_output", "")}}
            return {"thought": "Analysis complete.",
                    "action": "final_answer",
                    "action_input": {"answer": "Growth trend confirmed; risk factor: volatility."}}
        # executor
        if steps_taken == 0:
            return {"thought": "Draft the final deliverable.",
                    "action": "write_brief",
                    "action_input": {"content": context.get("last_output", "")}}
        return {"thought": "Deliverable written.",
                "action": "final_answer",
                "action_input": {"answer": context.get("last_output", "Brief ready.")}}


# Purpose: Define the class `RoleAgent` and its public responsibility.
# Important: One agent instance runs one bounded ReAct loop and records every
# step (think/act/final) with a timestamp so the run is fully auditable.
class RoleAgent:
    """A role-specialised agent running its own ReAct loop."""

    def __init__(self, config: AgentConfig, tools: Dict[str, Tool],
                 model: ScriptedModel):
        self.config = config
        self.tools = tools
        self.model = model
        self.steps: List[Dict[str, Any]] = []

    def run(self, task: str, context: Dict[str, Any]) -> str:
        steps_taken = 0
        for _ in range(self.config.max_steps):
            decision = self.model.decide(self.config.role, task, context, steps_taken)
            step: Dict[str, Any] = {
                "type": "think",
                "thought": decision["thought"],
                "ts": datetime.now().isoformat(),
            }
            action = decision["action"]

            if action == "final_answer":
                answer = decision["action_input"]["answer"]
                step.update(type="final", answer=answer)
                self.steps.append(step)
                return answer

            # Deny out-of-allowlist actions before any side effect.
            if action not in self.config.allowlist:
                step.update(type="denied", action=action,
                            reason=f"action not in allowlist {self.config.allowlist}")
                self.steps.append(step)
                return f"BLOCKED: {action} not allowed"

            result = self.tools[action].run(**decision["action_input"])
            steps_taken += 1
            step.update(type="act", action=action,
                        action_input=decision["action_input"], observation=result)
            self.steps.append(step)
            context["last_output"] = result

            # Tool errors are observations the agent must absorb, not crashes.
            if result.lower().startswith("error"):
                return f"tool failed: {result}"

        return "MAX_STEPS_REACHED"


# Purpose: Define the class `Coordinator` and its public responsibility.
# Important: Runs roles in sequence, passing each agent's answer forward in a
# shared context (hand-off), and persists every session to a JSON log.
class Coordinator:
    """Chains role agents in order and persists session transcripts."""

    def __init__(self, log_path: str = LOG_PATH):
        self.log_path = log_path
        self.agents: Dict[str, RoleAgent] = {}
        self.sessions: List[Dict[str, Any]] = []

    def add_agent(self, agent: RoleAgent) -> None:
        self.agents[agent.config.role] = agent

    def run_pipeline(self, task: str, roles: List[str]) -> Dict[str, Any]:
        session: Dict[str, Any] = {
            "session_id": f"sess_{uuid.uuid4().hex[:8]}",
            "task": task,
            "started_at": datetime.now().isoformat(),
            "steps": [],
        }
        context: Dict[str, Any] = {}
        for role in roles:
            agent = self.agents[role]
            answer = agent.run(task, context)
            context["last_output"] = answer
            session["steps"].append({"agent": role, "answer": answer, "trace": agent.steps})
        session["finished_at"] = datetime.now().isoformat()
        self.sessions.append(session)
        self._persist()
        return session

    def _persist(self) -> None:
        with open(self.log_path, "w", encoding="utf-8") as fh:
            json.dump(self.sessions, fh, indent=2)


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point wiring roles, tools, and the coordinator together.
def main() -> None:
    tools = {
        "search": Tool("search", "search the web for a topic",
                       lambda query: f"[web] {query} -> 3 relevant sources found"),
        "analyze": Tool("analyze", "statistically analyse provided data",
                        lambda data: "[analysis] trend=+12% std=0.4 n=250"),
        "write_brief": Tool("write_brief", "write the final deliverable",
                            lambda content: f"[brief] {content} (signed by analyst desk)"),
    }

    coordinator = Coordinator()
    coordinator.add_agent(RoleAgent(
        AgentConfig(role="planner", name="planner", description="decomposes objectives",
                    allowlist=[]),
        tools, ScriptedModel(),
    ))
    coordinator.add_agent(RoleAgent(
        AgentConfig(role="researcher", name="researcher", description="gathers evidence",
                    allowlist=["search"]),
        tools, ScriptedModel(),
    ))
    coordinator.add_agent(RoleAgent(
        AgentConfig(role="analyst", name="analyst", description="analyses evidence",
                    allowlist=["analyze"]),
        tools, ScriptedModel(),
    ))
    coordinator.add_agent(RoleAgent(
        AgentConfig(role="executor", name="executor", description="publishes output",
                    allowlist=["write_brief"]),
        tools, ScriptedModel(),
    ))

    session = coordinator.run_pipeline(
        "Q2 APAC consumer lending outlook",
        roles=["planner", "researcher", "analyst", "executor"],
    )

    print(f"Session {session['session_id']} finished:")
    for step in session["steps"]:
        print(f"  [{step['agent']:>10}] {step['answer'][:70]}")
    print(f"Transcript written to {coordinator.log_path}")


if __name__ == "__main__":
    main()
