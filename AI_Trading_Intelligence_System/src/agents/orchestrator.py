"""
Agent Orchestrator — Coordinates multi-agent systems with hierarchical,
parallel, and federated execution patterns.
"""
# AUTO-DOCUMENTATION: logical comments: src/agents/orchestrator.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
# ── Guide mapping (Enterprise & Banking AI Implementation Guide) ─────────────
# #1 Agent / Multi-Agent System → coordinator over specialist agents
# #10 Agent Orchestrator        → sequence/parallel/hierarchical/reflect/tool-call
# #3 AI Design Patterns         → coordination patterns as first-class enum
# #6 Tool/Function Calling      → tool-call pattern routing
# ─────────────────────────────────────────────────────────────────────────────

import uuid
import time
import asyncio
import json
import logging
from typing import Any, Dict, List, Optional, Callable
from datetime import datetime
from enum import Enum

from pydantic import BaseModel, Field

from .base_agent import BaseAgent, AgentState, AgentRole

log = logging.getLogger("orchestrator")


# Purpose: Define the class `CoordinationPattern` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CoordinationPattern(str, Enum):
    HIERARCHICAL = "hierarchical"
    PARALLEL = "parallel"
    SEQUENTIAL = "sequential"
    FEDERATED = "federated"
    DEBATE = "debate"


# Purpose: Define the class `WorkflowState` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class WorkflowState(BaseModel):
    workflow_id: str = Field(default_factory=lambda: f"wf_{uuid.uuid4().hex[:10]}")
    objective: str = ""
    pattern: str = CoordinationPattern.HIERARCHICAL
    status: str = "pending"
    agents: List[Dict[str, Any]] = []
    agent_results: Dict[str, Dict] = {}
    final_result: str = ""
    consensus_score: float = 0.0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    started_at: str = ""
    completed_at: str = ""
    execution_trace: List[Dict] = []


# Purpose: Define the class `AgentOrchestrator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AgentOrchestrator:
    """
    Orchestrates multi-agent systems for complex problem solving.

    Supports:
    - Hierarchical: Planner → Workers → Critic → Synthesizer
    - Parallel: All agents work simultaneously, results merged
    - Sequential: Agents work one after another, each building on previous
    - Federated: Independent agents with periodic consensus
    - Debate: Agents argue different positions, synthesizer decides
    """

    def __init__(self, llm_caller=None, memory_manager=None, guardrails=None, observability=None):
        self.llm_caller = llm_caller
        self.memory = memory_manager
        self.guardrails = guardrails
        self.observability = observability
        self._agent_registry: Dict[str, BaseAgent] = {}
        self._workflow_history: List[WorkflowState] = []

    def register_agent(self, agent: BaseAgent):
        self._agent_registry[agent.name] = agent
        log.info(f"[ORCHESTRATOR] Registered agent: {agent.name} ({agent.role})")

    def get_agent(self, name: str) -> Optional[BaseAgent]:
        return self._agent_registry.get(name)

    def list_agents(self) -> List[Dict]:
        return [
            {"name": a.name, "role": a.role, "tools": a.state.tools_available}
            for a in self._agent_registry.values()
        ]

    async def orchestrate(
        self,
        objective: str,
        pattern: CoordinationPattern = CoordinationPattern.HIERARCHICAL,
        agent_names: List[str] = None,
        context: Dict = None,
        max_rounds: int = 3,
    ) -> WorkflowState:
        """Main orchestration entry point."""
        state = WorkflowState(
            objective=objective, pattern=pattern, status="running",
            started_at=datetime.now().isoformat(),
        )

        agents = [self._agent_registry[n] for n in (agent_names or []) if n in self._agent_registry]
        if not agents:
            agents = list(self._agent_registry.values())[:5]

        state.agents = [{"name": a.name, "role": a.role} for a in agents]

        if self.observability:
            await self.observability.trace("orchestration_start", {
                "workflow_id": state.workflow_id, "objective": objective,
                "pattern": pattern, "agents": len(agents),
            })

        try:
            if pattern == CoordinationPattern.HIERARCHICAL:
                result = await self._hierarchical(objective, agents, context, state)
            elif pattern == CoordinationPattern.PARALLEL:
                result = await self._parallel(objective, agents, context, state)
            elif pattern == CoordinationPattern.SEQUENTIAL:
                result = await self._sequential(objective, agents, context, state)
            elif pattern == CoordinationPattern.FEDERATED:
                result = await self._federated(objective, agents, context, state, max_rounds)
            elif pattern == CoordinationPattern.DEBATE:
                result = await self._debate(objective, agents, context, state, max_rounds)
            else:
                result = await self._parallel(objective, agents, context, state)

            state.final_result = result
            state.status = "completed"
        except Exception as e:
            state.final_result = f"Orchestration error: {str(e)}"
            state.status = "error"
            log.error(f"[ORCHESTRATOR] Error: {e}")

        state.completed_at = datetime.now().isoformat()
        self._workflow_history.append(state)

        if self.observability:
            await self.observability.trace("orchestration_complete", {
                "workflow_id": state.workflow_id, "status": state.status,
            })

        if self.memory:
            self.memory.episodic.store(
                f"Orchestration: {objective[:80]} → {state.final_result[:80]}",
                importance=0.8,
                metadata={"workflow_id": state.workflow_id, "pattern": pattern},
                tags=["orchestration", pattern],
            )

        return state

    async def _hierarchical(self, objective: str, agents: List[BaseAgent], context: Dict, state: WorkflowState) -> str:
        """Plan → Delegate to workers → Critic reviews → Synthesize"""
        planner = next((a for a in agents if a.role == AgentRole.PLANNER), agents[0] if agents else None)
        workers = [a for a in agents if a.role in (AgentRole.RESEARCHER, AgentRole.ANALYST, AgentRole.EXECUTOR)]
        critic = next((a for a in agents if a.role == AgentRole.CRITIC), None)

        if planner:
            plan_state = await planner.execute(
                f"Create a plan for: {objective}",
                objective=objective, context=context,
            )
            state.execution_trace.append({"agent": planner.name, "action": "plan", "result": plan_state.result[:200]})
            plan = plan_state.result
        else:
            plan = objective

        worker_results = []
        for worker in (workers or agents[:3]):
            w_state = await worker.execute(
                f"Execute your part of this plan:\nPlan: {plan[:1000]}\nYour role: {worker.description}",
                objective=objective, context={**(context or {}), "plan": plan},
            )
            worker_results.append(w_state.result)
            state.execution_trace.append({"agent": worker.name, "action": "work", "result": w_state.result[:200]})

        if critic and worker_results:
            critique_state = await critic.execute(
                f"Review these results:\nObjective: {objective}\nResults:\n" +
                "\n".join(f"- Worker {i+1}: {r[:300]}" for i, r in enumerate(worker_results)),
                objective=objective, context={"results": worker_results},
            )
            state.execution_trace.append({"agent": critic.name, "action": "critique", "result": critique_state.result[:200]})

        combined = "\n\n".join(f"Result {i+1}: {r[:500]}" for i, r in enumerate(worker_results))
        if self.llm_caller:
            try:
                response = await self.llm_caller(
                    f"Synthesize these results into one comprehensive answer:\nObjective: {objective}\nResults:\n{combined[:2000]}"
                )
                return response.get("content", combined) if isinstance(response, dict) else str(response)
            except Exception:
                pass
        return combined

    async def _parallel(self, objective: str, agents: List[BaseAgent], context: Dict, state: WorkflowState) -> str:
        """All agents work simultaneously, results merged."""
        tasks = []
        for agent in agents:
            tasks.append(agent.execute(
                f"Work on this objective: {objective}",
                objective=objective, context=context,
            ))
        results = await asyncio.gather(*tasks, return_exceptions=True)
        valid_results = []
        for i, r in enumerate(results):
            if isinstance(r, AgentState):
                valid_results.append(r.result)
                state.execution_trace.append({"agent": agents[i].name, "action": "parallel_work", "result": r.result[:200]})
            elif isinstance(r, Exception):
                state.execution_trace.append({"agent": agents[i].name, "action": "error", "result": str(r)[:200]})
        merged = "\n\n".join(f"Agent {i+1}: {r[:500]}" for i, r in enumerate(valid_results))
        return merged or "No results from parallel execution."

    async def _sequential(self, objective: str, agents: List[BaseAgent], context: Dict, state: WorkflowState) -> str:
        """Agents work one after another, each building on the previous result."""
        current_input = objective
        for agent in agents:
            agent_state = await agent.execute(
                current_input, objective=objective, context=context,
            )
            state.execution_trace.append({"agent": agent.name, "action": "sequential", "result": agent_state.result[:200]})
            current_input = f"Previous agent ({agent.name}) produced: {agent_state.result}\n\nContinue with: {objective}"
        return agent_state.result if agents else "No agents available."

    async def _federated(self, objective: str, agents: List[BaseAgent], context: Dict, state: WorkflowState, rounds: int) -> str:
        """Independent agents with periodic consensus."""
        all_results = []
        for round_num in range(rounds):
            round_results = []
            for agent in agents:
                agent_state = await agent.execute(
                    f"Round {round_num+1}: {objective}",
                    objective=objective, context={**(context or {}), "round": round_num + 1, "previous_results": all_results[-3:]},
                )
                round_results.append({"agent": agent.name, "result": agent_state.result})
            all_results.append(round_results)
        latest = all_results[-1] if all_results else []
        combined = "\n".join(f"- {r['agent']}: {r['result'][:300]}" for r in latest)
        return combined or "Federated execution complete."

    async def _debate(self, objective: str, agents: List[BaseAgent], context: Dict, state: WorkflowState, rounds: int) -> str:
        """Agents argue different positions, synthesizer decides."""
        positions = {}
        for i, agent in enumerate(agents):
            stance = "for" if i % 2 == 0 else "against"
            positions[agent.name] = stance
        debate_history = []
        for round_num in range(rounds):
            for agent in agents:
                stance = positions[agent.name]
                other_views = [f"{dh['agent']} ({dh['stance']}): {dh['argument'][:200]}" for dh in debate_history[-3:]]
                agent_state = await agent.execute(
                    f"Debate round {round_num+1}. You are arguing {stance}: {objective}\n"
                    f"Other views:\n" + "\n".join(other_views),
                    objective=objective, context={"stance": stance, "round": round_num + 1},
                )
                debate_history.append({
                    "agent": agent.name, "stance": stance,
                    "argument": agent_state.result, "round": round_num + 1,
                })
        if self.llm_caller:
            try:
                debate_summary = "\n".join(f"- {dh['agent']} ({dh['stance']}): {dh['argument'][:300]}" for dh in debate_history)
                response = await self.llm_caller(
                    f"Based on this debate, provide a balanced conclusion:\nObjective: {objective}\nDebate:\n{debate_summary[:2000]}"
                )
                return response.get("content", debate_summary) if isinstance(response, dict) else str(response)
            except Exception:
                pass
        return "\n".join(f"{dh['agent']} ({dh['stance']}): {dh['argument'][:200]}" for dh in debate_history)

    def get_history(self) -> List[Dict]:
        return [
            {"workflow_id": w.workflow_id, "objective": w.objective, "pattern": w.pattern,
             "status": w.status, "agents": w.agents, "trace": w.execution_trace,
             "started_at": w.started_at, "completed_at": w.completed_at}
            for w in self._workflow_history[-20:]
        ]

    def stats(self) -> Dict[str, Any]:
        return {
            "registered_agents": len(self._agent_registry),
            "total_workflows": len(self._workflow_history),
            "agents": self.list_agents(),
        }

