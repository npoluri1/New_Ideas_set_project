from __future__ import annotations

import logging
import time
from typing import Any, Dict

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from .models import (
    AgentResponse,
    AgentsResponse,
    AutoGenChatRequest,
    CrewAICrewRequest,
    HaystackPipelineRequest,
    LangChainAgentRequest,
    LangChainChainRequest,
    LangGraphRunRequest,
    LangGraphStreamRequest,
    LlamaIndexChatRequest,
    LlamaIndexQueryRequest,
    PydanticAIAgentRequest,
    SemanticKernelInvokeRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


@router.get("", response_model=AgentsResponse)
async def list_agent_frameworks():
    from ..agent_frameworks import get_available_frameworks
    return AgentsResponse(frameworks=get_available_frameworks())


@router.post("/langchain/chain", response_model=AgentResponse)
async def langchain_chain(req: LangChainChainRequest):
    start = time.perf_counter()
    try:
        from ..agent_frameworks.langchain_integration import LLMFactory
        llm = LLMFactory.create_chat_openai(model=req.model, temperature=req.temperature, max_tokens=req.max_tokens)
        from langchain.prompts import ChatPromptTemplate
        from langchain.schema import HumanMessage

        prompt = ChatPromptTemplate.from_messages([("human", req.prompt)])
        chain = prompt | llm
        result = chain.invoke({})
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(
            framework="langchain", action="chain", success=True,
            result={"content": str(result.content) if hasattr(result, "content") else str(result)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(framework="langchain", action="chain", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/langchain/agent", response_model=AgentResponse)
async def langchain_agent(req: LangChainAgentRequest):
    start = time.perf_counter()
    try:
        from ..agent_frameworks.langchain_integration import LLMFactory
        from langchain.agents import create_react_agent, AgentExecutor
        from langchain.tools import Tool
        from langchain.prompts import PromptTemplate

        llm = LLMFactory.create_chat_openai(model=req.model, temperature=req.temperature)
        tools = [Tool(name=t.get("name", "default"), func=lambda x: x, description=t.get("description", "")) for t in req.tools] if req.tools else []

        prompt = PromptTemplate.from_template("{input}")
        agent = create_react_agent(llm, tools, prompt)
        executor = AgentExecutor(agent=agent, tools=tools)
        result = executor.invoke({"input": req.prompt})
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(
            framework="langchain", action="agent", success=True,
            result={"output": result.get("output", str(result))},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(framework="langchain", action="agent", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/langgraph/graph", response_model=AgentResponse)
async def langgraph_graph(req: LangGraphRunRequest):
    start = time.perf_counter()
    try:
        from ..agent_frameworks.langgraph_integration import GraphBuilder
        from ..agent_frameworks.langgraph_integration import AgentState

        builder = GraphBuilder()
        graph_config = req.graph_config

        def node_a(state: AgentState) -> AgentState:
            return {**state, "messages": state.get("messages", []) + ["processed_a"]}

        def node_b(state: AgentState) -> AgentState:
            return {**state, "messages": state.get("messages", []) + ["processed_b"]}

        builder.add_node("node_a", node_a)
        builder.add_node("node_b", node_b)
        builder.set_entry_point("node_a")
        builder.add_edge("node_a", "node_b")
        builder.set_finish_point("node_b")

        graph = builder.graph.compile()
        result = await graph.ainvoke(req.input_data)
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(
            framework="langgraph", action="graph", success=True,
            result=result, duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(framework="langgraph", action="graph", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/langgraph/stream")
async def langgraph_stream(req: LangGraphStreamRequest):
    try:
        from ..agent_frameworks.langgraph_integration import GraphBuilder, AgentState
        builder = GraphBuilder()
        config = req.graph_config

        def node_a(state: AgentState) -> AgentState:
            return {**state, "messages": state.get("messages", []) + ["a"]}

        builder.add_node("node_a", node_a)
        builder.set_entry_point("node_a")
        builder.set_finish_point("node_a")
        graph = builder.graph.compile()

        async def event_stream():
            async for event in graph.astream(req.input_data):
                yield f"data: {event}\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(event_stream(), media_type="text/event-stream")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/llamaindex/query", response_model=AgentResponse)
async def llamaindex_query(req: LlamaIndexQueryRequest):
    start = time.perf_counter()
    try:
        from ..agent_frameworks.llamaindex_integration import SettingsConfig

        SettingsConfig.configure_openai()

        if req.index_path:
            from llama_index.core import StorageContext, load_index_from_storage
            from pathlib import Path
            storage = StorageContext.from_defaults(persist_dir=req.index_path)
            index = load_index_from_storage(storage)
        else:
            from llama_index.core import VectorStoreIndex, Document
            index = VectorStoreIndex.from_documents([Document(text="Sample document for querying.")])

        query_engine = index.as_query_engine(similarity_top_k=req.top_k)
        response = query_engine.query(req.query)
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(
            framework="llamaindex", action="query", success=True,
            result={"response": str(response), "source_nodes": [n.node.get_content() if hasattr(n, "node") else str(n) for n in response.source_nodes]} if hasattr(response, "source_nodes") else {"response": str(response)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(framework="llamaindex", action="query", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/llamaindex/chat", response_model=AgentResponse)
async def llamaindex_chat(req: LlamaIndexChatRequest):
    start = time.perf_counter()
    try:
        from ..agent_frameworks.llamaindex_integration import SettingsConfig

        SettingsConfig.configure_openai()
        from llama_index.core.chat_engine import SimpleChatEngine
        from llama_index.core.memory import ChatMemoryBuffer

        memory = ChatMemoryBuffer.from_defaults(token_limit=4096)
        chat_engine = SimpleChatEngine.from_defaults(memory=memory, verbose=False)
        response = chat_engine.chat(req.message)
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(
            framework="llamaindex", action="chat", success=True,
            result={"response": str(response)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(framework="llamaindex", action="chat", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/haystack/pipeline", response_model=AgentResponse)
async def haystack_pipeline(req: HaystackPipelineRequest):
    start = time.perf_counter()
    try:
        from ..agent_frameworks.haystack_integration import HaystackPipelineBuilder

        builder = HaystackPipelineBuilder()
        pipeline = builder.build(req.pipeline_config)
        result = pipeline.run({"query": req.query})
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(
            framework="haystack", action="pipeline", success=True,
            result={"output": str(result)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(framework="haystack", action="pipeline", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/autogen/chat", response_model=AgentResponse)
async def autogen_chat(req: AutoGenChatRequest):
    start = time.perf_counter()
    try:
        from ..agent_frameworks.autogen_integration import AutoGenOrchestrator, get_default_llm_config

        llm_config = req.agent_config or get_default_llm_config()
        orchestrator = AutoGenOrchestrator(llm_config=llm_config)
        result = orchestrator.run_chat(req.message)
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(
            framework="autogen", action="chat", success=True,
            result={"response": str(result)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(framework="autogen", action="chat", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/crewai/crew", response_model=AgentResponse)
async def crewai_crew(req: CrewAICrewRequest):
    start = time.perf_counter()
    try:
        from ..agent_frameworks.crewai_integration import CrewOrchestrator, AgentConfig, TaskConfig

        agents = [AgentConfig(**a) for a in req.agents]
        tasks = [TaskConfig(**t) for t in req.tasks]
        orchestrator = CrewOrchestrator()
        result = orchestrator.run_crew(agents, tasks, process=req.process)
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(
            framework="crewai", action="crew", success=True,
            result={"raw": result.raw if hasattr(result, "raw") else str(result)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(framework="crewai", action="crew", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/pydantic-ai/agent", response_model=AgentResponse)
async def pydantic_ai_agent(req: PydanticAIAgentRequest):
    start = time.perf_counter()
    try:
        from ..agent_frameworks.pydantic_ai_integration import AgentFactory, ModelConfig

        model_config = ModelConfig(model_name=req.model, provider="openai")
        from pydantic import BaseModel

        result_type = None
        if req.result_type:
            result_type = type(req.result_type, (BaseModel,), {"__annotations__": {}})

        agent = AgentFactory.create_agent(
            result_type=result_type, system_prompt=req.system_prompt,
        )
        result = agent.run_sync(req.user_message)
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(
            framework="pydantic-ai", action="agent", success=True,
            result={"data": result.data if hasattr(result, "data") else str(result)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(framework="pydantic-ai", action="agent", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/semantic-kernel/invoke", response_model=AgentResponse)
async def semantic_kernel_invoke(req: SemanticKernelInvokeRequest):
    start = time.perf_counter()
    try:
        from ..agent_frameworks.semantic_kernel_integration import KernelBuilder

        builder = KernelBuilder()
        builder.add_openai_chat()
        kernel = builder.build()
        result = await kernel.invoke_function(req.plugin, req.function, req.arguments)
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(
            framework="semantic-kernel", action="invoke", success=True,
            result={"output": str(result)}, duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return AgentResponse(framework="semantic-kernel", action="invoke", success=False, duration_ms=round(elapsed, 2), error=str(e))
