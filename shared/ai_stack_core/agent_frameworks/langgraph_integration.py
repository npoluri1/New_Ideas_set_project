import asyncio
import json
import logging
import os
from typing import Any, AsyncGenerator, Callable, Dict, List, Optional, Sequence, Tuple, Type, Union

logger = logging.getLogger(__name__)

try:
    from langgraph.graph import StateGraph, MessageGraph, END
    from langgraph.graph.graph import CompiledGraph
    from langgraph.checkpoint import MemorySaver, BaseCheckpointSaver
    from langgraph.prebuilt import ToolExecutor, ToolInvocation
    from langgraph.prebuilt.chat_agent_executor import create_chat_agent_executor, create_tool_calling_executor
    LANGGRAPH_AVAILABLE = True
    logger.debug("LangGraph imports successful")
except ImportError as e:
    LANGGRAPH_AVAILABLE = False
    logger.warning(f"LangGraph not available: {e}")

try:
    from langchain.schema import BaseMessage, HumanMessage, SystemMessage, AIMessage
    from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
    from langgraph.prebuilt import chat_agent_executor
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False

try:
    from typing_extensions import TypedDict
except ImportError:
    TypedDict = dict


class AgentState(TypedDict):
    messages: List[BaseMessage]
    next: str
    context: Dict[str, Any]
    iteration: int


class GraphBuilder:
    def __init__(self, state_schema: Optional[Type] = None):
        if not LANGGRAPH_AVAILABLE:
            raise ImportError("langgraph is not installed")
        self.state_schema = state_schema or AgentState
        self.graph = StateGraph(self.state_schema)
        self._nodes: Dict[str, Callable] = {}
        self._edges: List[Tuple[str, str]] = []
        self._conditional_edges: List[Tuple[str, str, Callable, Dict[str, str]]] = []

    def add_node(self, name: str, func: Callable) -> "GraphBuilder":
        self.graph.add_node(name, func)
        self._nodes[name] = func
        logger.debug(f"Added node: {name}")
        return self

    def add_edge(self, source: str, target: str) -> "GraphBuilder":
        self.graph.add_edge(source, target)
        self._edges.append((source, target))
        return self

    def add_conditional_edges(
        self,
        source: str,
        router: Callable,
        path_map: Dict[str, str],
    ) -> "GraphBuilder":
        self.graph.add_conditional_edges(source, router, path_map)
        self._conditional_edges.append((source, source, router, path_map))
        return self

    def set_entry_point(self, node: str) -> "GraphBuilder":
        self.graph.set_entry_point(node)
        return self

    def set_finish_point(self, node: str) -> "GraphBuilder":
        self.graph.set_finish_point(node)
        return self

    def compile(
        self,
        checkpointer: Optional[Any] = None,
        interrupt_before: Optional[List[str]] = None,
        interrupt_after: Optional[List[str]] = None,
    ) -> CompiledGraph:
        try:
            compiled = self.graph.compile(
                checkpointer=checkpointer,
                interrupt_before=interrupt_before,
                interrupt_after=interrupt_after,
            )
            logger.info("Graph compiled successfully")
            return compiled
        except Exception as e:
            logger.error(f"Failed to compile graph: {e}")
            raise


class CheckpointFactory:
    @staticmethod
    def create_memory_saver() -> Any:
        if not LANGGRAPH_AVAILABLE:
            raise ImportError("langgraph is not installed")
        return MemorySaver()

    @staticmethod
    def create_sqlite_saver(path: str = "./checkpoints.db") -> Any:
        try:
            from langgraph.checkpoint.sqlite import SqliteSaver
            return SqliteSaver.from_conn_string(path)
        except ImportError:
            logger.warning("SqliteSaver not available, falling back to MemorySaver")
            return MemorySaver()

    @staticmethod
    def create_postgres_saver(connection_string: Optional[str] = None) -> Any:
        try:
            from langgraph.checkpoint.postgres import PostgresSaver
            return PostgresSaver(connection_string=connection_string)
        except ImportError:
            logger.warning("PostgresSaver not available, falling back to MemorySaver")
            return MemorySaver()


class HumanInTheLoop:
    @staticmethod
    def request_input(message: str = "Human input required: ") -> str:
        return input(message)

    @staticmethod
    async def arequest_input(message: str = "Human input required: ") -> str:
        return await asyncio.to_thread(input, message)

    @staticmethod
    def create_approval_node(approval_prompt: str = "Approve this action? (yes/no): ") -> Callable:
        def approval_node(state: AgentState) -> Dict[str, Any]:
            decision = input(approval_prompt)
            if decision.lower() not in ("yes", "y"):
                logger.info("Action rejected by human")
                return {"next": "end", "messages": [SystemMessage(content="Action was rejected.")]}
            logger.info("Action approved by human")
            return {}
        return approval_node


class MultiAgentWorkflow:
    def __init__(self):
        if not LANGGRAPH_AVAILABLE:
            raise ImportError("langgraph is not installed")
        self.graph_builder = GraphBuilder()
        self._agents: Dict[str, Any] = {}

    def add_agent_node(
        self,
        name: str,
        agent_func: Callable,
        tool_list: Optional[List[Any]] = None,
    ) -> "MultiAgentWorkflow":
        self._agents[name] = {"func": agent_func, "tools": tool_list or []}
        self.graph_builder.add_node(name, agent_func)
        return self

    def add_supervisor_node(self, supervisor_func: Callable) -> "MultiAgentWorkflow":
        self.graph_builder.add_node("supervisor", supervisor_func)
        return self

    def create_router(self, agent_names: List[str], default: str = "end") -> Callable:
        def router(state: AgentState) -> str:
            next_agent = state.get("next", default)
            return next_agent if next_agent in agent_names or next_agent == "end" else default
        return router

    def build_supervisor_chain(
        self,
        supervisor_llm: Any,
        agent_names: List[str],
        system_prompt: Optional[str] = None,
    ) -> "MultiAgentWorkflow":
        if not LANGCHAIN_AVAILABLE:
            raise ImportError("langchain is required for supervisor chain")

        prompt = system_prompt or (
            "You are a supervisor managing these agents: {agents}. "
            "Decide which agent should act next or say 'FINISH' to end."
        )

        def supervisor_node(state: AgentState) -> Dict[str, Any]:
            last_message = state["messages"][-1] if state["messages"] else ""
            response = supervisor_llm.invoke(
                prompt.format(agents=", ".join(agent_names)) + f"\nLast: {last_message}"
            )
            content = response.content.strip() if hasattr(response, "content") else str(response)
            if "FINISH" in content:
                return {"next": "end"}
            for name in agent_names:
                if name.lower() in content.lower():
                    return {"next": name}
            return {"next": agent_names[0]}

        self.add_supervisor_node(supervisor_node)
        for name in agent_names:
            self.graph_builder.add_edge(name, "supervisor")
        return self

    def compile_team(self, checkpointer: Optional[Any] = None) -> CompiledGraph:
        self.graph_builder.set_entry_point("supervisor")
        return self.graph_builder.compile(checkpointer=checkpointer)


class LangGraphIntegration:
    def __init__(self):
        self.builder = GraphBuilder
        self.checkpoint = CheckpointFactory()
        self.human_in_loop = HumanInTheLoop()
        self.multi_agent = MultiAgentWorkflow

    def check_availability(self) -> Dict[str, bool]:
        return {
            "langgraph": LANGGRAPH_AVAILABLE,
            "langchain": LANGCHAIN_AVAILABLE,
        }

    async def run_graph(
        self,
        compiled_graph: CompiledGraph,
        inputs: Dict[str, Any],
        config: Optional[Dict[str, Any]] = None,
        stream: bool = False,
    ) -> Union[Dict[str, Any], AsyncGenerator[Dict[str, Any], None]]:
        run_config = config or {"configurable": {"thread_id": "1"}}

        if stream:

            async def gen():
                async for event in compiled_graph.astream(inputs, run_config):
                    yield event
            return gen()

        try:
            result = await compiled_graph.ainvoke(inputs, run_config)
            return result
        except Exception as e:
            logger.error(f"Graph execution failed: {e}")
            raise

    async def run_with_resume(
        self,
        compiled_graph: CompiledGraph,
        inputs: Dict[str, Any],
        thread_id: str = "1",
    ) -> Dict[str, Any]:
        config = {"configurable": {"thread_id": thread_id}}
        result = await compiled_graph.ainvoke(inputs, config)
        if compiled_graph.checkpointer:
            state = compiled_graph.checkpointer.get(config)
            if state and "next" in state and state["next"] == "__interrupt__":
                logger.info("Graph interrupted, waiting for human input...")
                human_response = await HumanInTheLoop.arequest_input()
                result = await compiled_graph.ainvoke(
                    {"messages": [HumanMessage(content=human_response)]},
                    config,
                )
        return result

    @staticmethod
    def create_chat_agent_executor(
        llm: Any,
        tools: List[Any],
        system_prompt: Optional[str] = None,
        checkpointer: Optional[Any] = None,
        **kwargs: Any,
    ) -> CompiledGraph:
        if not LANGGRAPH_AVAILABLE:
            raise ImportError("langgraph is not installed")
        return create_chat_agent_executor(
            llm=llm,
            tools=tools,
            system_prompt=system_prompt,
            checkpointer=checkpointer,
            **kwargs,
        )

    @staticmethod
    def create_tool_calling_executor(
        llm: Any,
        tools: List[Any],
        **kwargs: Any,
    ) -> CompiledGraph:
        if not LANGGRAPH_AVAILABLE:
            raise ImportError("langgraph is not installed")
        return create_tool_calling_executor(llm=llm, tools=tools, **kwargs)
