from fastapi import APIRouter, HTTPException

from kernel.scheduler import AgentTask

router = APIRouter()


@router.post("/objectives")
async def submit_objective(objective: dict):
    from main import kernel
    task = AgentTask(
        task_id=None,
        objective=objective.get("description", ""),
        assigned_agent="orchestrator",
        priority=objective.get("priority", 3),
        payload=objective,
    )
    task_id = await kernel.scheduler.submit_task(task)
    return {"task_id": task_id, "status": "submitted", "objective": objective.get("description")}


@router.get("/objectives/{task_id}")
async def get_objective_status(task_id: str):
    from main import kernel
    completed = kernel.scheduler.completed_tasks.get(task_id)
    if completed:
        return {"task_id": task_id, "status": "completed", "result": completed.result}
    failed = kernel.scheduler.failed_tasks.get(task_id)
    if failed:
        return {"task_id": task_id, "status": "failed", "error": failed.error}
    for task in kernel.scheduler.task_queue:
        if task.id == task_id:
            return {"task_id": task_id, "status": task.status.value}
    raise HTTPException(status_code=404, detail="Task not found")


@router.get("/agents")
async def list_agents():
    from main import kernel
    return {
        "agents": [
            {
                "id": a.id,
                "type": a.type,
                "status": a.status.value,
                "tasks_completed": a.total_tasks_completed,
                "tokens_used": a.total_tokens_used,
                "consecutive_failures": a.consecutive_failures,
            }
            for a in kernel.scheduler.active_agents.values()
        ],
        "total": len(kernel.scheduler.active_agents),
    }


@router.post("/agents/spawn")
async def spawn_agent(request: dict):
    from main import kernel
    agent_type = request.get("agent_type", "execution")
    instance = await kernel.scheduler.spawn_agent(agent_type)
    return {"agent_id": instance.id, "type": agent_type, "status": "spawned"}


@router.delete("/agents/{agent_id}")
async def terminate_agent(agent_id: str):
    from main import kernel
    await kernel.scheduler.terminate_agent(agent_id)
    return {"agent_id": agent_id, "status": "terminated"}


@router.post("/workflows/execute")
async def execute_workflow(request: dict):
    from main import kernel
    from runtime.workflow_engine import WorkflowDefinition, WorkflowNode

    wf = WorkflowDefinition(request.get("name", "adhoc"), request.get("description", ""))
    for node_def in request.get("nodes", []):
        async def make_handler(nd):
            async def handler(state):
                return {"node": nd["name"], "result": "executed", "input": state.get("context")}
            return handler
        handler = await make_handler(node_def)
        wf.add_node(WorkflowNode(node_def["name"], handler))
    kernel.runtime.workflow_engine.register(wf)
    result = await kernel.runtime.workflow_engine.execute(wf.name, request.get("context", {}))
    return result


@router.get("/workflows/{workflow_id}")
async def get_workflow_status(workflow_id: str):
    from main import kernel
    status = kernel.runtime.workflow_engine.get_status(workflow_id)
    if not status:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return status


@router.get("/memory/{agent_id}/{key}")
async def get_memory(agent_id: str, key: str):
    from main import kernel
    value = await kernel.memory.retrieve("ephemeral", agent_id, key)
    return {"agent_id": agent_id, "key": key, "value": value}


@router.post("/memory/{agent_id}/{key}")
async def store_memory(agent_id: str, key: str, request: dict):
    from main import kernel
    await kernel.memory.store("ephemeral", agent_id, key, request.get("value"))
    return {"status": "stored"}


@router.get("/mcp/tools")
async def list_mcp_tools():
    from main import kernel
    return kernel.mcp.get_manifest()


@router.post("/mcp/call")
async def call_mcp_tool(request: dict):
    from main import kernel
    result = await kernel.mcp.call_tool(request["tool"], request.get("arguments", {}))
    return result


@router.get("/queue/status")
async def queue_status():
    from main import kernel
    return kernel.scheduler.scheduler.queue_size()


@router.get("/metrics")
async def get_metrics():
    from main import kernel
    return {
        "messages": kernel.message_bus.metrics,
        "agents": len(kernel.scheduler.active_agents),
        "queue": kernel.scheduler.queue_size(),
        "plugins": len(kernel.plugins.loaded),
        "mcp_tools": len(kernel.mcp.tools),
    }


@router.post("/plugins/load")
async def load_plugin(request: dict):
    from main import kernel
    await kernel.plugins.load(request["name"])
    return {"status": "loaded", "plugin": request["name"]}


@router.post("/plugins/unload")
async def unload_plugin(request: dict):
    from main import kernel
    await kernel.plugins.unload(request["name"])
    return {"status": "unloaded", "plugin": request["name"]}
