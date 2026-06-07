import asyncio
import json
import logging
import os
import sys
from typing import Any, Callable, Dict, List, Optional, Type, Union

logger = logging.getLogger(__name__)

try:
    from autogen import (
        ConversableAgent, AssistantAgent, UserProxyAgent,
        GroupChat, GroupManager,
        Agent as AutoGenAgent,
        runtime_logging,
    )
    from autogen.agentchat.contrib.math_user_proxy_agent import MathUserProxyAgent
    from autogen.code_utils import execute_code
    AUTOGEN_AVAILABLE = True
    logger.debug("AutoGen imports successful")
except ImportError as e:
    AUTOGEN_AVAILABLE = False
    logger.warning(f"AutoGen not available: {e}")

try:
    from autogen.agentchat.contrib.retrieve_user_proxy_agent import RetrieveUserProxyAgent
    AUTOGEN_RETRIEVAL_AVAILABLE = True
except ImportError:
    AUTOGEN_RETRIEVAL_AVAILABLE = False

try:
    from autogen.agentchat.contrib.web_surfer import WebSurferAgent
    AUTOGEN_WEB_AVAILABLE = True
except ImportError:
    AUTOGEN_WEB_AVAILABLE = False


DEFAULT_LLM_CONFIG = {
    "config_list": [
        {
            "model": os.getenv("AUTOGEN_MODEL", "gpt-4o"),
            "api_key": os.getenv("OPENAI_API_KEY", "sk-placeholder"),
            "base_url": os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"),
        }
    ],
    "temperature": 0.7,
}


def get_default_llm_config(model: Optional[str] = None, api_key: Optional[str] = None) -> Dict[str, Any]:
    return {
        "config_list": [
            {
                "model": model or os.getenv("AUTOGEN_MODEL", "gpt-4o"),
                "api_key": api_key or os.getenv("OPENAI_API_KEY", ""),
            }
        ],
        "temperature": 0.7,
    }


class AgentFactory:
    @staticmethod
    def create_assistant_agent(
        name: str = "Assistant",
        system_message: str = "You are a helpful AI assistant.",
        llm_config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> AssistantAgent:
        if not AUTOGEN_AVAILABLE:
            raise ImportError("autogen is not installed")
        return AssistantAgent(
            name=name,
            system_message=system_message,
            llm_config=llm_config or get_default_llm_config(),
            **kwargs,
        )

    @staticmethod
    def create_user_proxy_agent(
        name: str = "UserProxy",
        human_input_mode: str = "NEVER",
        max_consecutive_auto_reply: int = 10,
        code_execution_config: Optional[Union[Dict, bool]] = None,
        **kwargs: Any,
    ) -> UserProxyAgent:
        if not AUTOGEN_AVAILABLE:
            raise ImportError("autogen is not installed")
        return UserProxyAgent(
            name=name,
            human_input_mode=human_input_mode,
            max_consecutive_auto_reply=max_consecutive_auto_reply,
            code_execution_config=code_execution_config or {"work_dir": "coding", "use_docker": False},
            **kwargs,
        )

    @staticmethod
    def create_conversable_agent(
        name: str = "ConversableAgent",
        llm_config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> ConversableAgent:
        if not AUTOGEN_AVAILABLE:
            raise ImportError("autogen is not installed")
        return ConversableAgent(
            name=name,
            llm_config=llm_config or get_default_llm_config(),
            **kwargs,
        )

    @staticmethod
    def create_retrieval_agent(
        name: str = "RetrieveAgent",
        human_input_mode: str = "NEVER",
        retrieve_config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> Any:
        if not AUTOGEN_RETRIEVAL_AVAILABLE:
            raise ImportError("autogen retrieval contrib not available")
        return RetrieveUserProxyAgent(
            name=name,
            human_input_mode=human_input_mode,
            retrieve_config=retrieve_config or {},
            **kwargs,
        )

    @staticmethod
    def create_web_surfer_agent(
        name: str = "WebSurfer",
        llm_config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> Any:
        if not AUTOGEN_WEB_AVAILABLE:
            raise ImportError("autogen web surfer not available")
        return WebSurferAgent(
            name=name,
            llm_config=llm_config or get_default_llm_config(),
            **kwargs,
        )


class GroupChatFactory:
    @staticmethod
    def create_group_chat(
        agents: List[AutoGenAgent],
        messages: Optional[List[Dict[str, Any]]] = None,
        max_round: int = 12,
        speaker_selection_method: str = "auto",
        **kwargs: Any,
    ) -> GroupChat:
        if not AUTOGEN_AVAILABLE:
            raise ImportError("autogen is not installed")
        return GroupChat(
            agents=agents,
            messages=messages or [],
            max_round=max_round,
            speaker_selection_method=speaker_selection_method,
            **kwargs,
        )

    @staticmethod
    def create_group_manager(
        groupchat: GroupChat,
        llm_config: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> GroupManager:
        if not AUTOGEN_AVAILABLE:
            raise ImportError("autogen is not installed")
        return GroupManager(
            groupchat=groupchat,
            llm_config=llm_config or get_default_llm_config(),
            **kwargs,
        )


class ToolExecution:
    @staticmethod
    def register_function(
        agent: ConversableAgent,
        func: Callable,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        if not AUTOGEN_AVAILABLE:
            raise ImportError("autogen is not installed")
        agent.register_for_llm(name=name or func.__name__, description=description or func.__doc__)(func)
        agent.register_for_execution(name=name or func.__name__)(func)
        logger.info(f"Registered function '{name or func.__name__}' for agent '{agent.name}'")

    @staticmethod
    def register_function_pair(
        executor: ConversableAgent,
        executor_func: Callable,
        caller: ConversableAgent,
        name: Optional[str] = None,
        description: Optional[str] = None,
    ) -> None:
        if not AUTOGEN_AVAILABLE:
            raise ImportError("autogen is not installed")
        caller.register_for_llm(name=name or executor_func.__name__, description=description or executor_func.__doc__)(executor_func)
        executor.register_for_execution(name=name or executor_func.__name__)(executor_func)
        logger.info(f"Registered function pair '{name or executor_func.__name__}'")

    @staticmethod
    def register_code_execution(
        agent: UserProxyAgent,
        work_dir: str = "coding",
        use_docker: bool = False,
    ) -> None:
        agent.code_execution_config = {
            "work_dir": work_dir,
            "use_docker": use_docker,
        }
        logger.info(f"Code execution configured for '{agent.name}' in {work_dir}")


class AsyncMessaging:
    @staticmethod
    async def a_initiate_chat(
        agent: ConversableAgent,
        recipient: ConversableAgent,
        message: str,
        max_turns: int = 10,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        if not AUTOGEN_AVAILABLE:
            raise ImportError("autogen is not installed")
        try:
            result = await agent.a_initiate_chat(
                recipient=recipient,
                message=message,
                max_turns=max_turns,
                **kwargs,
            )
            return result
        except Exception as e:
            logger.error(f"Async chat failed: {e}")
            raise

    @staticmethod
    async def a_send(
        agent: ConversableAgent,
        message: Union[Dict[str, Any], str],
        recipient: ConversableAgent,
        **kwargs: Any,
    ) -> None:
        try:
            await agent.a_send(message=message, recipient=recipient, **kwargs)
        except Exception as e:
            logger.error(f"Async send failed: {e}")
            raise

    @staticmethod
    async def a_receive(
        agent: ConversableAgent,
        message: Union[Dict[str, Any], str],
        sender: ConversableAgent,
        **kwargs: Any,
    ) -> None:
        try:
            await agent.a_receive(message=message, sender=sender, **kwargs)
        except Exception as e:
            logger.error(f"Async receive failed: {e}")
            raise


class MultiAgentOrchestrator:
    def __init__(self, llm_config: Optional[Dict[str, Any]] = None):
        if not AUTOGEN_AVAILABLE:
            raise ImportError("autogen is not installed")
        self.llm_config = llm_config or get_default_llm_config()
        self.agents: Dict[str, ConversableAgent] = {}
        self.group_chat: Optional[GroupChat] = None
        self.manager: Optional[GroupManager] = None

    def add_assistant(self, name: str, system_message: str = "You are a helpful assistant.", **kwargs: Any) -> "MultiAgentOrchestrator":
        agent = AgentFactory.create_assistant_agent(
            name=name, system_message=system_message, llm_config=self.llm_config, **kwargs
        )
        self.agents[name] = agent
        return self

    def add_user_proxy(self, name: str = "UserProxy", **kwargs: Any) -> "MultiAgentOrchestrator":
        agent = AgentFactory.create_user_proxy_agent(name=name, **kwargs)
        self.agents[name] = agent
        return self

    def build_group_chat(
        self,
        max_round: int = 12,
        speaker_selection_method: str = "auto",
        **kwargs: Any,
    ) -> "MultiAgentOrchestrator":
        agent_list = list(self.agents.values())
        self.group_chat = GroupChatFactory.create_group_chat(
            agents=agent_list,
            max_round=max_round,
            speaker_selection_method=speaker_selection_method,
            **kwargs,
        )
        self.manager = GroupChatFactory.create_group_manager(
            groupchat=self.group_chat, llm_config=self.llm_config
        )
        return self

    async def arun(self, message: str, **kwargs: Any) -> Dict[str, Any]:
        if not self.manager:
            raise RuntimeError("Group chat not built. Call build_group_chat first.")
        user_proxy = self.agents.get("UserProxy") or next(iter(self.agents.values()))
        try:
            result = await user_proxy.a_initiate_chat(
                recipient=self.manager,
                message=message,
                **kwargs,
            )
            return result
        except Exception as e:
            logger.error(f"Multi-agent orchestration failed: {e}")
            raise

    def run(self, message: str, **kwargs: Any) -> Dict[str, Any]:
        if not self.manager:
            raise RuntimeError("Group chat not built. Call build_group_chat first.")
        user_proxy = self.agents.get("UserProxy") or next(iter(self.agents.values()))
        try:
            result = user_proxy.initiate_chat(
                recipient=self.manager,
                message=message,
                **kwargs,
            )
            return result
        except Exception as e:
            logger.error(f"Multi-agent orchestration failed: {e}")
            raise


class AutoGenIntegration:
    def __init__(self):
        self.agent = AgentFactory()
        self.group_chat = GroupChatFactory()
        self.tools = ToolExecution()
        self.messaging = AsyncMessaging()
        self.orchestrator = MultiAgentOrchestrator

    def check_availability(self) -> Dict[str, bool]:
        return {
            "core": AUTOGEN_AVAILABLE,
            "retrieval": AUTOGEN_RETRIEVAL_AVAILABLE,
            "web_surfer": AUTOGEN_WEB_AVAILABLE,
        }
