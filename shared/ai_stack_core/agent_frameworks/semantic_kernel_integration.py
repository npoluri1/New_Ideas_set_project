import asyncio
import logging
import os
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Type, Union
from dataclasses import dataclass, field
from pathlib import Path

logger = logging.getLogger(__name__)

try:
    from semantic_kernel import Kernel
    from semantic_kernel.connectors.ai.open_ai import OpenAIChatCompletion, AzureChatCompletion
    from semantic_kernel.connectors.ai.open_ai import OpenAITextEmbedding, AzureTextEmbedding
    from semantic_kernel.functions import KernelFunction, KernelPlugin, KernelArguments
    from semantic_kernel.prompt_template import PromptTemplateConfig, PromptTemplate
    from semantic_kernel.contents import ChatHistory, ChatMessageContent, AuthorRole
    from semantic_kernel.connectors.ai.function_call_behavior import FunctionCallBehavior
    from semantic_kernel.connectors.ai.chat_completion_client_base import ChatCompletionClientBase
    SEMANTIC_KERNEL_AVAILABLE = True
    logger.debug("Semantic Kernel imports successful")
except ImportError as e:
    SEMANTIC_KERNEL_AVAILABLE = False
    logger.warning(f"Semantic Kernel not available: {e}")

try:
    from semantic_kernel.planners.sequential_planner import SequentialPlanner
    from semantic_kernel.planners.stepwise_planner import StepwisePlanner
    from semantic_kernel.planners.function_calling_stepwise_planner import FunctionCallingStepwisePlanner
    SK_PLANNER_AVAILABLE = True
except ImportError:
    SK_PLANNER_AVAILABLE = False

try:
    from semantic_kernel.memory import SemanticTextMemory, MemoryQueryResult
    from semantic_kernel.memory.volatile_memory_store import VolatileMemoryStore
    from semantic_kernel.core_plugins.text_memory_plugin import TextMemoryPlugin
    SK_MEMORY_AVAILABLE = True
except ImportError:
    SK_MEMORY_AVAILABLE = False

try:
    from semantic_kernel.core_plugins import (
        TimePlugin, HttpPlugin, FileIOPlugin, MathPlugin, TextPlugin,
        ConversationSummaryPlugin,
    )
    SK_CORE_PLUGINS_AVAILABLE = True
except ImportError:
    SK_CORE_PLUGINS_AVAILABLE = False


class KernelBuilder:
    def __init__(self):
        if not SEMANTIC_KERNEL_AVAILABLE:
            raise ImportError("semantic-kernel is not installed")
        self._kernel = Kernel()
        self._services: Dict[str, str] = {}

    def add_openai_chat(
        self,
        model: str = "gpt-4o",
        api_key: Optional[str] = None,
        service_id: str = "default",
        **kwargs: Any,
    ) -> "KernelBuilder":
        service = OpenAIChatCompletion(
            ai_model_id=model,
            api_key=api_key or os.getenv("OPENAI_API_KEY", ""),
            **kwargs,
        )
        self._kernel.add_service(service)
        self._services[service_id] = model
        logger.info(f"Added OpenAI chat service: {model} (id={service_id})")
        return self

    def add_azure_chat(
        self,
        deployment_name: str,
        endpoint: Optional[str] = None,
        api_key: Optional[str] = None,
        service_id: str = "azure-default",
        **kwargs: Any,
    ) -> "KernelBuilder":
        service = AzureChatCompletion(
            deployment_name=deployment_name,
            endpoint=endpoint or os.getenv("AZURE_OPENAI_ENDPOINT", ""),
            api_key=api_key or os.getenv("AZURE_OPENAI_API_KEY", ""),
            **kwargs,
        )
        self._kernel.add_service(service)
        self._services[service_id] = deployment_name
        logger.info(f"Added Azure chat service: {deployment_name} (id={service_id})")
        return self

    def build(self) -> Kernel:
        return self._kernel


class PluginRegistry:
    def __init__(self, kernel: Kernel):
        self._kernel = kernel
        self._plugins: Dict[str, KernelPlugin] = {}

    def add_semantic_plugin(
        self,
        plugin_name: str,
        prompt_template: str,
        function_name: str = "execute",
        description: str = "",
        temperature: float = 0.7,
        max_tokens: int = 2000,
        **kwargs: Any,
    ) -> "PluginRegistry":
        config = PromptTemplateConfig(
            template=prompt_template,
            description=description,
            execution_settings={"temperature": temperature, "max_tokens": max_tokens, **kwargs},
        )
        prompt_template_obj = PromptTemplate(prompt_template, config)
        function = KernelFunction.from_prompt(
            function_name=function_name,
            plugin_name=plugin_name,
            prompt_template=prompt_template_obj,
            description=description,
        )
        plugin = KernelPlugin(name=plugin_name, functions=[function])
        self._kernel.add_plugin(plugin)
        self._plugins[plugin_name] = plugin
        logger.info(f"Added semantic plugin: {plugin_name}.{function_name}")
        return self

    def add_native_plugin(
        self,
        plugin_name: str,
        plugin_instance: Any,
    ) -> "PluginRegistry":
        self._kernel.add_plugin(plugin_instance, plugin_name)
        self._plugins[plugin_name] = plugin_instance
        logger.info(f"Added native plugin: {plugin_name}")
        return self

    def add_core_plugin(self, plugin_name: str) -> "PluginRegistry":
        if not SK_CORE_PLUGINS_AVAILABLE:
            raise ImportError("semantic_kernel core_plugins not available")
        plugin_map = {
            "time": TimePlugin(),
            "http": HttpPlugin(),
            "file_io": FileIOPlugin(),
            "math": MathPlugin(),
            "text": TextPlugin(),
            "conversation_summary": ConversationSummaryPlugin(),
        }
        instance = plugin_map.get(plugin_name)
        if not instance:
            raise ValueError(f"Unknown core plugin: {plugin_name}. Available: {list(plugin_map.keys())}")
        return self.add_native_plugin(plugin_name, instance)

    def get_plugin(self, name: str) -> Optional[KernelPlugin]:
        return self._plugins.get(name)


class MemoryOrchestrator:
    def __init__(self, kernel: Kernel):
        if not SK_MEMORY_AVAILABLE:
            raise ImportError("semantic_kernel memory not available")
        self._kernel = kernel
        self._memory_store = VolatileMemoryStore()
        self._text_embedding_gen: Optional[Any] = None

    def configure_embeddings(
        self,
        model: str = "text-embedding-3-small",
        api_key: Optional[str] = None,
    ) -> "MemoryOrchestrator":
        self._text_embedding_gen = OpenAITextEmbedding(
            ai_model_id=model,
            api_key=api_key or os.getenv("OPENAI_API_KEY", ""),
        )
        return self

    def build_memory(self, collection_name: str = "default") -> SemanticTextMemory:
        if not self._text_embedding_gen:
            self.configure_embeddings()
        memory = SemanticTextMemory(
            storage=self._memory_store,
            embeddings_generator=self._text_embedding_gen,
        )
        self._kernel.add_plugin(TextMemoryPlugin(memory), "memory")
        return memory

    async def save_information(
        self,
        memory: SemanticTextMemory,
        collection: str,
        text: str,
            id: str,
        description: Optional[str] = None,
    ) -> None:
        await memory.save_information(
            collection=collection,
            text=text,
            id=id,
            description=description or "",
        )

    async def search(
        self,
        memory: SemanticTextMemory,
        collection: str,
        query: str,
        limit: int = 10,
        min_relevance_score: float = 0.0,
    ) -> List[Any]:
        results = await memory.search(
            collection=collection,
            query=query,
            limit=limit,
            min_relevance_score=min_relevance_score,
        )
        return results


class PlannerFactory:
    @staticmethod
    def create_sequential_planner(kernel: Kernel, **kwargs: Any) -> Any:
        if not SK_PLANNER_AVAILABLE:
            raise ImportError("semantic_kernel planners not available")
        return SequentialPlanner(kernel=kernel, **kwargs)

    @staticmethod
    def create_stepwise_planner(kernel: Kernel, **kwargs: Any) -> Any:
        if not SK_PLANNER_AVAILABLE:
            raise ImportError("semantic_kernel planners not available")
        return StepwisePlanner(kernel=kernel, **kwargs)

    @staticmethod
    def create_function_calling_stepwise_planner(kernel: Kernel, **kwargs: Any) -> Any:
        if not SK_PLANNER_AVAILABLE:
            raise ImportError("semantic_kernel planners not available")
        return FunctionCallingStepwisePlanner(kernel=kernel, **kwargs)

    @staticmethod
    async def create_plan(planner: Any, goal: str) -> Any:
        try:
            plan = await planner.create_plan(goal=goal)
            logger.info(f"Plan created for goal: {goal}")
            return plan
        except Exception as e:
            logger.error(f"Plan creation failed: {e}")
            raise

    @staticmethod
    async def execute_plan(planner: Any, goal: str, kernel: Kernel, **kwargs: Any) -> Any:
        try:
            result = await planner.invoke(goal=goal, kernel=kernel, **kwargs)
            return result
        except Exception as e:
            logger.error(f"Plan execution failed: {e}")
            raise


class ChatCompletion:
    def __init__(self, kernel: Kernel):
        self._kernel = kernel

    async def chat(
        self,
        user_message: str,
        system_message: Optional[str] = None,
        chat_history: Optional[ChatHistory] = None,
        service_id: str = "default",
        **kwargs: Any,
    ) -> str:
        history = chat_history or ChatHistory()
        if system_message:
            history.add_system_message(system_message)
        history.add_user_message(user_message)
        try:
            response = await self._kernel.invoke_prompt(
                function_name="chat",
                prompt=user_message,
               **kwargs,
            )
            return str(response)
        except Exception as e:
            logger.error(f"Chat completion failed: {e}")
            raise

    async def chat_stream(
        self,
        user_message: str,
        system_message: Optional[str] = None,
        chat_history: Optional[ChatHistory] = None,
        **kwargs: Any,
    ) -> AsyncGenerator[str, None]:
        history = chat_history or ChatHistory()
        if system_message:
            history.add_system_message(system_message)
        history.add_user_message(user_message)
        try:
            response = await self._kernel.invoke_prompt_stream(
                function_name="chat_stream",
                prompt=user_message,
                **kwargs,
            )
            async for chunk in response:
                yield str(chunk)
        except Exception as e:
            logger.error(f"Chat streaming failed: {e}")
            yield f"Error: {e}"


class SemanticKernelIntegration:
    def __init__(self):
        self._kernel: Optional[Kernel] = None
        self.builder = KernelBuilder
        self.plugins: Optional[PluginRegistry] = None
        self.memory: Optional[MemoryOrchestrator] = None
        self.planner = PlannerFactory()
        self.chat: Optional[ChatCompletion] = None

    def initialize(self) -> "SemanticKernelIntegration":
        if not SEMANTIC_KERNEL_AVAILABLE:
            raise ImportError("semantic-kernel is not installed")
        builder = self.builder()
        builder.add_openai_chat()
        self._kernel = builder.build()
        self.plugins = PluginRegistry(self._kernel)
        self.memory = MemoryOrchestrator(self._kernel)
        self.chat = ChatCompletion(self._kernel)
        return self

    def get_kernel(self) -> Optional[Kernel]:
        return self._kernel

    def check_availability(self) -> Dict[str, bool]:
        return {
            "core": SEMANTIC_KERNEL_AVAILABLE,
            "planner": SK_PLANNER_AVAILABLE,
            "memory": SK_MEMORY_AVAILABLE,
            "core_plugins": SK_CORE_PLUGINS_AVAILABLE,
        }
