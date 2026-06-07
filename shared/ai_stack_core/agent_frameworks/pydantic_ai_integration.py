import asyncio
import logging
import os
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Type, TypeVar, Union

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

T = TypeVar("T")

try:
    from pydantic_ai import Agent, RunContext, Tool as PydanticTool
    from pydantic_ai.agent import AgentRunResult
    from pydantic_ai.result import StreamedRunResult
    from pydantic_ai.models.openai import OpenAIModel
    from pydantic_ai.models.anthropic import AnthropicModel
    from pydantic_ai.models.gemini import GeminiModel
    from pydantic_ai.models.vertexai import VertexAIModel
    from pydantic_ai.models.test import TestModel
    from pydantic_ai.settings import ModelSettings
    from pydantic_ai.usage import Usage
    PYDANTIC_AI_AVAILABLE = True
    logger.debug("Pydantic AI imports successful")
except ImportError as e:
    PYDANTIC_AI_AVAILABLE = False
    logger.warning(f"Pydantic AI not available: {e}")


class AgentResult(BaseModel):
    data: Optional[Any] = None
    output: Optional[Any] = None
    usage: Optional[Dict[str, int]] = None
    duration_ms: float = 0.0
    error: Optional[str] = None


class ModelConfig(BaseModel):
    provider: str = "openai"
    model_name: str = "gpt-4o"
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: Optional[int] = None
    top_p: float = 1.0


class AgentFactory:
    @staticmethod
    def create_agent(
        result_type: Optional[Type[BaseModel]] = None,
        model: Optional[Any] = None,
        system_prompt: Optional[str] = None,
        deps_type: Optional[Type] = None,
        **kwargs: Any,
    ) -> Any:
        if not PYDANTIC_AI_AVAILABLE:
            raise ImportError("pydantic-ai is not installed")

        agent_kwargs: Dict[str, Any] = {}
        if result_type:
            agent_kwargs["result_type"] = result_type
        if model:
            agent_kwargs["model"] = model
        if system_prompt:
            agent_kwargs["system_prompt"] = system_prompt
        if deps_type:
            agent_kwargs["deps_type"] = deps_type
        agent_kwargs.update(kwargs)

        return Agent(**agent_kwargs)

    @staticmethod
    def from_config(
        config: ModelConfig,
        result_type: Optional[Type[BaseModel]] = None,
        system_prompt: Optional[str] = None,
        deps_type: Optional[Type] = None,
    ) -> Any:
        if not PYDANTIC_AI_AVAILABLE:
            raise ImportError("pydantic-ai is not installed")

        model = AgentFactory._build_model(config)
        return AgentFactory.create_agent(
            result_type=result_type,
            model=model,
            system_prompt=system_prompt,
            deps_type=deps_type,
        )

    @staticmethod
    def _build_model(config: ModelConfig) -> Any:
        provider = config.provider.lower()
        if provider == "openai":
            return OpenAIModel(
                model_name=config.model_name,
                api_key=config.api_key or os.getenv("OPENAI_API_KEY"),
                base_url=config.base_url,
            )
        elif provider == "anthropic":
            return AnthropicModel(
                model_name=config.model_name,
                api_key=config.api_key or os.getenv("ANTHROPIC_API_KEY"),
            )
        elif provider == "gemini":
            return GeminiModel(
                model_name=config.model_name,
                api_key=config.api_key or os.getenv("GEMINI_API_KEY"),
            )
        elif provider == "vertexai":
            return VertexAIModel(
                model_name=config.model_name,
            )
        else:
            raise ValueError(f"Unsupported provider: {provider}")


class ToolRegistry:
    def __init__(self):
        self._tools: Dict[str, PydanticTool] = {}

    def register(
        self,
        func: Callable,
        name: Optional[str] = None,
        description: Optional[str] = None,
        takes_ctx: bool = False,
    ) -> "ToolRegistry":
        if not PYDANTIC_AI_AVAILABLE:
            raise ImportError("pydantic-ai is not installed")

        tool_name = name or func.__name__
        tool_desc = description or func.__doc__ or ""

        if takes_ctx:
            tool = PydanticTool(func, name=tool_name, description=tool_desc)
        else:
            tool = PydanticTool(func, name=tool_name, description=tool_desc)

        self._tools[tool_name] = tool
        logger.debug(f"Registered tool: {tool_name}")
        return self

    def get_tools(self) -> List[PydanticTool]:
        return list(self._tools.values())

    def remove(self, name: str) -> None:
        self._tools.pop(name, None)


class AgentRunner:
    @staticmethod
    async def arun(
        agent: Agent,
        prompt: str,
        deps: Optional[Any] = None,
        model_settings: Optional[ModelSettings] = None,
        **kwargs: Any,
    ) -> AgentResult:
        if not PYDANTIC_AI_AVAILABLE:
            raise ImportError("pydantic-ai is not installed")

        import time
        start = time.time()
        try:
            result = await agent.run(
                prompt,
                deps=deps,
                model_settings=model_settings,
                **kwargs,
            )
            duration = (time.time() - start) * 1000

            response = AgentResult(
                data=result.data if hasattr(result, "data") else None,
                output=str(result.data) if hasattr(result, "data") else str(result),
                duration_ms=duration,
            )
            if hasattr(result, "usage") and result.usage:
                response.usage = {
                    "request_tokens": result.usage.request_tokens,
                    "response_tokens": result.usage.response_tokens,
                    "total_tokens": result.usage.total_tokens,
                }
            return response

        except Exception as e:
            duration = (time.time() - start) * 1000
            logger.error(f"Agent run failed: {e}")
            return AgentResult(error=str(e), duration_ms=duration)

    @staticmethod
    async def arun_stream(
        agent: Agent,
        prompt: str,
        deps: Optional[Any] = None,
    ) -> AsyncGenerator[str, None]:
        if not PYDANTIC_AI_AVAILABLE:
            raise ImportError("pydantic-ai is not installed")

        try:
            async with agent.run_stream(prompt, deps=deps) as stream_result:
                async for chunk in stream_result.stream():
                    yield str(chunk)
        except Exception as e:
            logger.error(f"Streaming failed: {e}")
            yield f"Error: {e}"

    @staticmethod
    def run(
        agent: Agent,
        prompt: str,
        deps: Optional[Any] = None,
        **kwargs: Any,
    ) -> AgentResult:
        if not PYDANTIC_AI_AVAILABLE:
            raise ImportError("pydantic-ai is not installed")

        import time
        start = time.time()
        try:
            result = agent.run_sync(prompt, deps=deps, **kwargs)
            duration = (time.time() - start) * 1000

            response = AgentResult(
                data=result.data if hasattr(result, "data") else None,
                output=str(result.data) if hasattr(result, "data") else str(result),
                duration_ms=duration,
            )
            if hasattr(result, "usage") and result.usage:
                response.usage = {
                    "request_tokens": result.usage.request_tokens,
                    "response_tokens": result.usage.response_tokens,
                    "total_tokens": result.usage.total_tokens,
                }
            return response

        except Exception as e:
            duration = (time.time() - start) * 1000
            logger.error(f"Agent sync run failed: {e}")
            return AgentResult(error=str(e), duration_ms=duration)


class DependencyInjection:
    @staticmethod
    def with_deps(deps: Any) -> Callable:
        def decorator(func: Callable) -> Callable:
            func.__deps__ = deps
            return func
        return decorator

    @staticmethod
    def inject_context(agent: Agent, deps: Any) -> RunContext:
        return RunContext[type(deps)](deps=deps, agent=agent, usage=Usage())


class ResultValidation:
    @staticmethod
    def validate_result(result: AgentResult, schema: Type[BaseModel]) -> Optional[BaseModel]:
        if result.data and isinstance(result.data, dict):
            try:
                return schema.model_validate(result.data)
            except Exception as e:
                logger.error(f"Result validation failed: {e}")
                return None
        return result.data if isinstance(result.data, BaseModel) else None

    @staticmethod
    def safe_parse(result: AgentResult, schema: Type[T]) -> Optional[T]:
        try:
            raw = result.data or result.output
            if isinstance(raw, str):
                import json
                raw = json.loads(raw)
            return schema.model_validate(raw)
        except Exception as e:
            logger.error(f"Safe parse failed: {e}")
            return None


class PydanticAIIntegration:
    def __init__(self):
        self.agent = AgentFactory()
        self.tools = ToolRegistry()
        self.runner = AgentRunner()
        self.di = DependencyInjection()
        self.validation = ResultValidation()

    def check_availability(self) -> bool:
        return PYDANTIC_AI_AVAILABLE
