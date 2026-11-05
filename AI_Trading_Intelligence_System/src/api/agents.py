"""Agent API Routes — Endpoints for multi-agent execution and management."""
# AUTO-DOCUMENTATION: logical comments: src/api/agents.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import Any, Dict, List, Optional
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel, Field

router = APIRouter(prefix="/agents", tags=["agents"])


# Purpose: Define the class `AgentExecuteRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AgentExecuteRequest(BaseModel):
    task: str
    objective: str = ""
    agent_role: str = "executor"
    max_steps: int = 15
    context: Dict[str, Any] = {}
    tools: List[str] = []


# Purpose: Define the class `MultiAgentRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MultiAgentRequest(BaseModel):
    objective: str
    pattern: str = "hierarchical"
    agent_names: List[str] = []
    max_rounds: int = 3
    context: Dict[str, Any] = {}


_agents_system = None


# Purpose: Define the function `init_agents_routes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def init_agents_routes(agents_system):
    global _agents_system
    _agents_system = agents_system


# Purpose: Define the async function `execute_agent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/execute")
async def execute_agent(req: AgentExecuteRequest):
    if not _agents_system:
        return {"status": "error", "message": "Agent system not initialized"}
    agent = _agents_system.get_agent(req.agent_role) or list(_agents_system._agent_registry.values())[0]
    state = await agent.execute(req.task, req.objective, req.context)
    return {
        "status": "success", "agent_id": state.agent_id,
        "agent_role": state.agent_role, "task": state.task,
        "result": state.result, "confidence": state.confidence,
        "status_detail": state.status, "steps_taken": len(state.steps),
        "tools_used": state.tools_used, "errors": state.errors,
        "trace": agent.get_trace(),
        "timestamp": datetime.now().isoformat(),
    }


# Purpose: Define the async function `orchestrate_agents` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/orchestrate")
async def orchestrate_agents(req: MultiAgentRequest):
    if not _agents_system:
        return {"status": "error", "message": "Orchestrator not initialized"}
    workflow = await _agents_system.orchestrate(
        req.objective, req.pattern, req.agent_names, req.context, req.max_rounds,
    )
    return {
        "status": "success", "workflow_id": workflow.workflow_id,
        "objective": workflow.objective, "pattern": workflow.pattern,
        "agents": workflow.agents, "final_result": workflow.final_result,
        "execution_trace": workflow.execution_trace,
        "started_at": workflow.started_at, "completed_at": workflow.completed_at,
        "timestamp": datetime.now().isoformat(),
    }


# Purpose: Define the async function `list_agents` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/list")
async def list_agents():
    if not _agents_system:
        return {"agents": []}
    return {"agents": _agents_system.list_agents(), "count": len(_agents_system._agent_registry)}


# Purpose: Define the async function `agent_history` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/history")
async def agent_history():
    if not _agents_system:
        return {"history": []}
    return {"history": _agents_system.get_history()}


# Purpose: Define the async function `agent_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/stats")
async def agent_stats():
    if not _agents_system:
        return {"stats": {}}
    return _agents_system.stats()
