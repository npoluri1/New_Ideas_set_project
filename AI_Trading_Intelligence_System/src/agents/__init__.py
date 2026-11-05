"""Multi-Agent System: base agent, orchestrator, and specialized sub-agents."""
# AUTO-DOCUMENTATION: logical comments: src/agents/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from .base_agent import BaseAgent, AgentState, AgentStep
from .orchestrator import AgentOrchestrator
from .planner_agent import PlannerAgent
from .researcher_agent import ResearcherAgent
from .analyst_agent import AnalystAgent
from .executor_agent import ExecutorAgent
from .critic_agent import CriticAgent
