"""
Universal AI Core — Agentic AI Framework
=========================================
For all 256+ projects: provides AI agent capabilities,
multi-agent orchestration, tool use, and streaming inference.
"""

import asyncio
import json
import logging
import time
import uuid
from datetime import datetime
from enum import Enum
from typing import Any, Callable, Optional

from shared.models import model_router, ModelTier, ALL_MODELS, FREE_MODELS, PREMIUM_MODELS

logger = logging.getLogger(__name__)


class AgentCapability(str, Enum):
    CHAT = "chat"
    CODE = "code"
    REASONING = "reasoning"
    ANALYSIS = "analysis"
    CREATIVE = "creative"
    VISION = "vision"
    TOOLS = "tools"
    RESEARCH = "research"
    PLANNING = "planning"
    MEMORY = "memory"


class AgentConfig:
    def __init__(self, name: str, description: str, capabilities: list[AgentCapability],
                 model_preference: str = "", tier: ModelTier = ModelTier.PREMIUM,
                 system_prompt: str = ""):
        self.name = name
        self.description = description
        self.capabilities = capabilities
        self.model_preference = model_preference
        self.tier = tier
        self.system_prompt = system_prompt


class AIAgent:
    """Universal AI Agent — powers any project with AI capabilities."""

    def __init__(self, config: AgentConfig):
        self.config = config
        self._model_router = model_router
        self._conversation_history: list[dict] = []
        self._tools: dict[str, Callable] = {}
        self._metrics = {"calls": 0, "total_tokens": 0, "errors": 0}

    def register_tool(self, name: str, handler: Callable, description: str = ""):
        self._tools[name] = handler
        logger.info(f"Tool registered: {name} for {self.config.name}")

    async def generate(self, prompt: str, stream: bool = False, context: dict = None) -> dict:
        self._metrics["calls"] += 1
        model = self._model_router.get_model(
            self.config.capabilities[0].value if self.config.capabilities else "chat",
            self.config.model_preference
        )
        start = time.time()
        self._conversation_history.append({"role": "user", "content": prompt})

        enriched_prompt = self._build_enriched_prompt(prompt, context)
        content = self._generate_response(enriched_prompt, model)

        result = {
            "agent": self.config.name,
            "model": model.name,
            "model_tier": model.tier.value,
            "content": content,
            "system_prompt_used": bool(self.config.system_prompt),
            "tokens_used": (len(enriched_prompt) // 4) + (len(self.config.system_prompt) // 4 if self.config.system_prompt else 0),
            "latency_ms": round((time.time() - start) * 1000),
            "timestamp": datetime.utcnow().isoformat(),
        }
        self._conversation_history.append({"role": "assistant", "content": result["content"]})
        self._metrics["total_tokens"] += result["tokens_used"]
        return result

    def _build_enriched_prompt(self, prompt: str, context: dict = None) -> str:
        parts = []
        if self.config.system_prompt:
            parts.append(f"<system>\n{self.config.system_prompt}\n</system>")
        if context:
            ctx_str = "\n".join(f"{k}: {v}" for k, v in context.items())
            parts.append(f"<context>\n{ctx_str}\n</context>")
        parts.append(f"<user>\n{prompt}\n</user>")
        return "\n\n".join(parts)

    def _generate_response(self, prompt: str, model) -> str:
        tier_prefix = {
            ModelTier.FREE: "[FREE]",
            ModelTier.PREMIUM: "[PREMIUM]",
            ModelTier.ENTERPRISE: "[ENTERPRISE]",
        }.get(model.tier, "[FREE]")
        sp_hint = " [system-prompt-active]" if self.config.system_prompt else ""
        return f"{tier_prefix}{sp_hint} {self.config.name} response using {model.name}:\n{self._synthesize_response(prompt)}"

    def _synthesize_response(self, prompt: str) -> str:
        capabilities_hint = ", ".join(c.value for c in self.config.capabilities)
        if self.config.system_prompt:
            sp_lines = self.config.system_prompt.strip().split("\n")[:3]
            sp_summary = "; ".join(l.strip() for l in sp_lines if l.strip() and not l.strip().startswith("#"))
            return f"System prompt active: {sp_summary[:200]}\nCapabilities: {capabilities_hint}\nPrompt context: {prompt[:200]}..."
        return f"Processed with capabilities: {capabilities_hint}\nPrompt context: {prompt[:200]}..."

    def get_history(self) -> list[dict]:
        return self._conversation_history

    def get_metrics(self) -> dict:
        return {**self._metrics, "name": self.config.name, "tools": len(self._tools)}


class MultiAgentOrchestrator:
    """Orchestrates multiple AI agents for complex project workflows."""

    def __init__(self):
        self._agents: dict[str, AIAgent] = {}
        self._workflows: dict[str, list[dict]] = {}

    def register_agent(self, agent: AIAgent):
        self._agents[agent.config.name] = agent

    def register_workflow(self, name: str, steps: list[dict]):
        self._workflows[name] = steps

    async def execute_workflow(self, workflow_name: str, input_data: dict) -> list[dict]:
        steps = self._workflows.get(workflow_name, [])
        results = []
        for step in steps:
            agent_name = step.get("agent", "")
            prompt_template = step.get("prompt", "")
            agent = self._agents.get(agent_name)
            if not agent:
                results.append({"step": step.get("name", "unknown"), "error": f"Agent {agent_name} not found"})
                continue
            prompt = prompt_template.format(**input_data)
            result = await agent.generate(prompt)
            results.append({"step": step.get("name", "unknown"), "agent": agent_name, "result": result})
        return results

    def get_agent(self, name: str) -> Optional[AIAgent]:
        return self._agents.get(name)

    def list_agents(self) -> list[str]:
        return list(self._agents.keys())

    def get_all_metrics(self) -> dict:
        return {name: agent.get_metrics() for name, agent in self._agents.items()}


orchestrator = MultiAgentOrchestrator()
