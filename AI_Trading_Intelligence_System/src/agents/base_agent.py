"""
Base Agent — Foundation for all agents with ReAct (Reason + Act) pattern.

Agent Loop: Plan → Act → Observe → Reflect → Improve → Repeat
Each agent has memory, tools, guardrails, and can delegate to sub-agents.
"""
# AUTO-DOCUMENTATION: logical comments: src/agents/base_agent.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
# ── Guide mapping (Enterprise & Banking AI Implementation Guide) ─────────────
# #1 Agent / Multi-Agent System → role-based specialist agents with ReAct loop
# #5 REAct Pattern           → Plan → Act → Observe → Reflect loop below
# #2 Agent Awareness         → role + capabilities carried per agent (see src/core/awareness.py)
# #4 Agent Loops             → bounded iterative loop with state (see src/core/loops.py)
# #9 Memory Management       → per-agent memory + delegation
# #16 Guardrails & Safety    → guardrail hook on every generation
# ─────────────────────────────────────────────────────────────────────────────

import uuid
import time
import json
import logging
from enum import Enum
from typing import Any, Dict, List, Optional, Callable, Awaitable
from datetime import datetime

from pydantic import BaseModel, Field

log = logging.getLogger("agent")


# Purpose: Define the class `AgentRole` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AgentRole(str, Enum):
    ORCHESTRATOR = "orchestrator"
    PLANNER = "planner"
    RESEARCHER = "researcher"
    ANALYST = "analyst"
    EXECUTOR = "executor"
    CRITIC = "critic"
    SUBAGENT = "subagent"


# Purpose: Define the class `AgentStepType` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AgentStepType(str, Enum):
    THINK = "think"
    ACT = "act"
    OBSERVE = "observe"
    REFLECT = "reflect"
    DELEGATE = "delegate"
    FINAL_ANSWER = "final_answer"


# Purpose: Define the class `AgentStep` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AgentStep(BaseModel):
    step_number: int
    step_type: str
    thought: str = ""
    action: str = ""
    action_input: Dict[str, Any] = {}
    observation: str = ""
    reflection: str = ""
    tool_used: str = ""
    tool_output: str = ""
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    duration_ms: float = 0.0
    tokens_used: int = 0


# Purpose: Define the class `AgentState` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AgentState(BaseModel):
    agent_id: str = Field(default_factory=lambda: f"agent_{uuid.uuid4().hex[:8]}")
    agent_role: str = AgentRole.SUBAGENT
    task: str = ""
    objective: str = ""
    status: str = "idle"
    steps: List[Dict[str, Any]] = []
    current_step: int = 0
    max_steps: int = 15
    context: Dict[str, Any] = {}
    shared_memory: Dict[str, Any] = {}
    result: str = ""
    confidence: float = 0.0
    tools_available: List[str] = []
    tools_used: List[str] = []
    model_used: str = ""
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    errors: List[str] = []
    started_at: str = ""
    completed_at: str = ""


# Purpose: Define the class `ToolDefinition` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ToolDefinition(BaseModel):
    name: str
    description: str
    parameters: Dict[str, Any] = {}
    function: Optional[str] = None


# Purpose: Define the class `BaseAgent` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class BaseAgent:
    """
    Base agent implementing the ReAct pattern:
    1. Plan — break down the task into steps
    2. Act — execute the next step using tools
    3. Observe — evaluate the result
    4. Reflect — assess progress and adjust
    5. Improve — refine approach based on reflection
    Repeat until task is complete or max steps reached.
    """

    def __init__(
        self,
        role: AgentRole = AgentRole.SUBAGENT,
        name: str = "base_agent",
        description: str = "",
        llm_caller: Callable = None,
        tools: Dict[str, Callable] = None,
        memory_manager=None,
        guardrails=None,
        observability=None,
        max_steps: int = 15,
    ):
        self.role = role
        self.name = name
        self.description = description
        self.llm_caller = llm_caller
        self.tools = tools or {}
        self.memory = memory_manager
        self.guardrails = guardrails
        self.observability = observability
        self.max_steps = max_steps
        self._state = AgentState(agent_role=role, max_steps=max_steps)
        self._tool_definitions = []

    @property
    def state(self) -> AgentState:
        return self._state

    def register_tool(self, name: str, func: Callable, description: str = ""):
        self.tools[name] = func
        self._tool_definitions.append(ToolDefinition(name=name, description=description))
        self._state.tools_available.append(name)

    def get_tool_descriptions(self) -> str:
        lines = []
        for td in self._tool_definitions:
            lines.append(f"- {td.name}: {td.description}")
        return "\n".join(lines) if lines else "No tools available."

    async def think(self, task: str, context: Dict = None) -> str:
        """Reason about the current task and decide next action."""
        prompt = (
            f"You are {self.name}, a {self.role} agent.\n"
            f"Task: {task}\n"
            f"Context: {json.dumps(context or {}, default=str)[:2000]}\n"
            f"Available tools:\n{self.get_tool_descriptions()}\n\n"
            f"Think step by step. What should you do next? "
            f"Respond with JSON: {{\"thought\": \"...\", \"action\": \"tool_name or think or final_answer\", "
            f"\"action_input\": {{...}}}}"
        )

        if self.llm_caller:
            try:
                response = await self.llm_caller(prompt)
                content = response.get("content", "") if isinstance(response, dict) else str(response)
                try:
                    parsed = json.loads(content)
                    return json.dumps(parsed)
                except json.JSONDecodeError:
                    return json.dumps({"thought": content, "action": "final_answer", "action_input": {"answer": content}})
            except Exception as e:
                log.error(f"[{self.name}] Think error: {e}")

        return json.dumps({
            "thought": f"Processing: {task[:100]}",
            "action": "final_answer",
            "action_input": {"answer": f"Agent {self.name} processed the task."},
        })

    async def act(self, action: str, action_input: Dict) -> str:
        """Execute an action using available tools."""
        if action == "final_answer" or action == "think":
            return json.dumps(action_input)

        tool = self.tools.get(action)
        if not tool:
            return f"Error: Tool '{action}' not found. Available: {list(self.tools.keys())}"

        try:
            if self.guardrails:
                check = await self.guardrails.check_tool(action)
                if not check.get("passed", True):
                    return f"Blocked by guardrails: {check.get('message', 'tool not permitted')}"

            start = time.time()
            if callable(tool):
                import inspect
                if inspect.iscoroutinefunction(tool):
                    result = await tool(**action_input)
                else:
                    result = tool(**action_input)
            else:
                result = str(tool)

            duration = (time.time() - start) * 1000
            self._state.tools_used.append(action)
            log.info(f"[{self.name}] Tool '{action}' executed in {duration:.1f}ms")
            return str(result)[:2000]

        except Exception as e:
            error_msg = f"Tool '{action}' error: {str(e)}"
            log.error(f"[{self.name}] {error_msg}")
            self._state.errors.append(error_msg)
            return error_msg

    async def observe(self, action: str, action_input: Dict, tool_output: str) -> str:
        """Evaluate the result of an action."""
        observation = f"Action '{action}' completed. Output length: {len(tool_output)} chars."
        if "error" in tool_output.lower():
            observation = f"Action '{action}' produced an error. Need to retry or try different approach."
        elif len(tool_output) > 100:
            observation = f"Action '{action}' produced substantial output. Evaluating relevance..."
        return observation

    async def reflect(self, task: str, steps: List[AgentStep]) -> str:
        """Reflect on progress and decide if task is complete or needs adjustment."""
        step_summary = "\n".join([
            f"Step {s.step_number}: {s.step_type} — {s.thought[:100]}" for s in steps[-3:]
        ])
        prompt = (
            f"Reflect on progress for task: {task}\n"
            f"Recent steps:\n{step_summary}\n"
            f"Total steps taken: {len(steps)}\n"
            f"Is the task complete? What should be improved? "
            f"Respond with JSON: {{\"complete\": true/false, \"reflection\": \"...\", \"improvement\": \"...\"}}"
        )
        if self.llm_caller:
            try:
                response = await self.llm_caller(prompt)
                content = response.get("content", "") if isinstance(response, dict) else str(response)
                try:
                    parsed = json.loads(content)
                    return json.dumps(parsed)
                except json.JSONDecodeError:
                    return json.dumps({"complete": len(steps) >= self.max_steps, "reflection": content, "improvement": "continue"})
            except Exception:
                pass
        return json.dumps({"complete": len(steps) >= self.max_steps, "reflection": "auto-eval", "improvement": "continue"})

    async def execute(self, task: str, objective: str = "", context: Dict = None) -> AgentState:
        """Execute the full ReAct loop: Plan → Act → Observe → Reflect → Improve"""
        self._state = AgentState(
            agent_role=self.role, task=task, objective=objective or task,
            status="running", max_steps=self.max_steps, context=context or {},
            started_at=datetime.now().isoformat(),
        )

        if self.memory:
            self.memory.working.push(f"Starting task: {task}", task_id=self._state.agent_id, importance=0.8)

        steps: List[AgentStep] = []
        for i in range(self.max_steps):
            step_num = i + 1
            self._state.current_step = step_num

            thought_raw = await self.think(task, self._state.context)
            try:
                thought_parsed = json.loads(thought_raw)
            except json.JSONDecodeError:
                thought_parsed = {"thought": thought_raw, "action": "final_answer", "action_input": {"answer": thought_raw}}

            action = thought_parsed.get("action", "final_answer")
            action_input = thought_parsed.get("action_input", {})
            thought = thought_parsed.get("thought", "")

            step = AgentStep(
                step_number=step_num, step_type=AgentStepType.THINK,
                thought=thought, action=action, action_input=action_input,
            )

            if action == "final_answer":
                answer = action_input.get("answer", action_input.get("result", ""))
                step.step_type = AgentStepType.FINAL_ANSWER
                step.observation = "Task complete."
                steps.append(step.model_dump())
                self._state.steps = steps
                self._state.result = answer
                self._state.confidence = min(0.95, 0.6 + (step_num / self.max_steps) * 0.35)
                self._state.status = "completed"
                self._state.completed_at = datetime.now().isoformat()
                break

            if action == "think":
                step.step_type = AgentStepType.THINK
                step.observation = thought
                steps.append(step.model_dump())
                continue

            tool_start = time.time()
            tool_output = await self.act(action, action_input)
            tool_duration = (time.time() - tool_start) * 1000
            step.step_type = AgentStepType.ACT
            step.tool_used = action
            step.tool_output = tool_output[:500]
            step.duration_ms = tool_duration

            observation = await self.observe(action, action_input, tool_output)
            step.observation = observation

            reflection_raw = await self.reflect(task, steps + [step])
            try:
                reflection_parsed = json.loads(reflection_raw)
            except json.JSONDecodeError:
                reflection_parsed = {"complete": False, "reflection": reflection_raw, "improvement": "continue"}
            step.reflection = reflection_parsed.get("reflection", "")

            steps.append(step.model_dump())

            self._state.context["last_tool_output"] = tool_output[:1000]
            self._state.context["step_count"] = step_num

            if reflection_parsed.get("complete", False):
                self._state.result = reflection_parsed.get("reflection", "Task completed based on reflection.")
                self._state.confidence = 0.9
                self._state.status = "completed"
                self._state.completed_at = datetime.now().isoformat()
                break

            if self.memory:
                self.memory.working.push(
                    f"Step {step_num}: {action} → {observation[:100]}",
                    task_id=self._state.agent_id, importance=0.5,
                )

        if self._state.status != "completed":
            self._state.status = "max_steps_reached"
            self._state.result = f"Reached maximum steps ({self.max_steps}). Partial results available."
            self._state.confidence = 0.5
            self._state.completed_at = datetime.now().isoformat()

        self._state.steps = steps
        self._state.total_tokens = sum(s.get("tokens_used", 0) for s in steps if isinstance(s, dict))

        if self.memory:
            self.memory.episodic.store(
                f"Agent {self.name} completed: {task[:100]} → {self._state.result[:100]}",
                importance=self._state.confidence,
                metadata={"agent": self.name, "task": task, "confidence": self._state.confidence},
                tags=[self.name, self.role],
            )

        log.info(f"[{self.name}] Execution complete: status={self._state.status}, confidence={self._state.confidence:.2f}")
        return self._state

    def get_trace(self) -> Dict[str, Any]:
        return {
            "agent_id": self._state.agent_id,
            "name": self.name,
            "role": self.role,
            "task": self._state.task,
            "status": self._state.status,
            "steps": self._state.steps,
            "result": self._state.result,
            "confidence": self._state.confidence,
            "tools_used": self._state.tools_used,
            "errors": self._state.errors,
            "duration_ms": self._calculate_duration(),
        }

    def _calculate_duration(self) -> float:
        if not self._state.started_at or not self._state.completed_at:
            return 0.0
        try:
            start = datetime.fromisoformat(self._state.started_at)
            end = datetime.fromisoformat(self._state.completed_at)
            return (end - start).total_seconds() * 1000
        except Exception:
            return 0.0
