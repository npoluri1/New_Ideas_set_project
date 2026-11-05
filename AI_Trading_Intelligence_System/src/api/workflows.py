"""Workflow API Routes — LangGraph workflow execution and management."""
# AUTO-DOCUMENTATION: logical comments: src/api/workflows.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import Any, Dict, List, Optional
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/workflows", tags=["workflows"])

_workflows = None


# Purpose: Define the function `init_workflows_routes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def init_workflows_routes(workflows):
    global _workflows
    _workflows = workflows


# Purpose: Define the class `WorkflowRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class WorkflowRequest(BaseModel):
    objective: str
    workflow_type: str = "research"
    parameters: Dict[str, Any] = {}


# Purpose: Define the async function `execute_workflow` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/execute")
async def execute_workflow(req: WorkflowRequest):
    if not _workflows:
        return {"status": "error", "message": "Workflows not initialized"}
    graph = _workflows.get(req.workflow_type)
    if not graph:
        return {"status": "error", "message": f"Unknown workflow: {req.workflow_type}"}
    result = await graph.execute(req.objective)
    return {"status": "success", **result, "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `list_workflow_types` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/types")
async def list_workflow_types():
    if not _workflows:
        return {"types": []}
    return {"types": list(_workflows.keys())}
