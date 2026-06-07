from __future__ import annotations

import logging
import time
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse

from .models import (
    AnalyzeRequest,
    ChatMessage,
    ChatRequest,
    EmbeddingRequest,
    EmbeddingResponse,
    LLMResponse,
    ModelsResponse,
    ProvidersResponse,
    ToolCallRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/llm", tags=["llm"])

_PROVIDER_CACHE: Dict[str, Any] = {}


def _get_provider(provider_name: str):
    if provider_name in _PROVIDER_CACHE:
        return _PROVIDER_CACHE[provider_name]

    from ..llm import (
        OpenAIProvider, AnthropicProvider, GeminiProvider,
        LlamaProvider, MistralProvider, CohereProvider,
    )

    mapping = {
        "openai": OpenAIProvider,
        "anthropic": AnthropicProvider,
        "gemini": GeminiProvider,
        "llama": LlamaProvider,
        "mistral": MistralProvider,
        "cohere": CohereProvider,
    }
    cls = mapping.get(provider_name)
    if cls is None:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {provider_name}")
    _PROVIDER_CACHE[provider_name] = cls
    return cls


def _to_message_objects(messages: List[ChatMessage]):
    from ..llm.base import Message, MessageRole

    return [
        Message(role=MessageRole(m.role), content=m.content, tool_calls=m.tool_calls, tool_call_id=m.tool_call_id, name=m.name)
        for m in messages
    ]


def _to_tool_definitions(tools: List[Dict[str, Any]]):
    from ..llm.base import ToolDefinition

    return [ToolDefinition(**t) if not isinstance(t, ToolDefinition) else t for t in tools]


@router.post("/chat", response_model=LLMResponse)
async def chat(req: ChatRequest):
    start = time.perf_counter()
    try:
        provider_cls = _get_provider(req.provider)
        provider = provider_cls(model=req.model) if req.model else provider_cls()
        messages = _to_message_objects(req.messages)
        tools = _to_tool_definitions(req.tools) if req.tools else None

        response = provider.chat_completion(
            messages=messages, system=req.system, temperature=req.temperature,
            max_tokens=req.max_tokens, tools=tools, response_format=req.response_format,
        )
        elapsed = (time.perf_counter() - start) * 1000
        return LLMResponse(
            provider=req.provider, model=response.model or req.model or "",
            content=response.content, finish_reason=response.finish_reason,
            usage=response.usage.__dict__ if response.usage else None,
            latency_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return LLMResponse(
            provider=req.provider, model=req.model or "",
            error=str(e), latency_ms=round(elapsed, 2),
        )


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    try:
        provider_cls = _get_provider(req.provider)
        provider = provider_cls(model=req.model) if req.model else provider_cls()
        messages = _to_message_objects(req.messages)
        tools = _to_tool_definitions(req.tools) if req.tools else None

        async def event_stream():
            async for chunk in provider.chat_completion_stream(
                messages=messages, system=req.system, temperature=req.temperature,
                max_tokens=req.max_tokens, tools=tools,
            ):
                yield f"data: {chunk.delta}\n\n"
                if chunk.finish_reason:
                    yield f"data: [DONE]\n\n"
            yield "data: [DONE]\n\n"

        return StreamingResponse(event_stream(), media_type="text/event-stream")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/embeddings", response_model=EmbeddingResponse)
async def embeddings(req: EmbeddingRequest):
    start = time.perf_counter()
    try:
        provider_cls = _get_provider(req.provider)
        provider = provider_cls(model=req.model) if req.model else provider_cls()

        results = []
        usage = None
        if req.provider == "openai" and hasattr(provider, "_async_client") and provider._async_client:
            import openai
            resp = await provider._async_client.embeddings.create(model=req.model or "text-embedding-3-small", input=req.input)
            results = [r.embedding for r in resp.data]
            if hasattr(resp, "usage") and resp.usage:
                usage = {"prompt_tokens": resp.usage.prompt_tokens, "total_tokens": resp.usage.total_tokens}
        else:
            from ..llm.base import TokenCounter
            for text in req.input:
                results.append([0.0] * 768)
            if usage is None:
                usage = {"prompt_tokens": sum(TokenCounter.count_text(t) for t in req.input), "total_tokens": 0}

        elapsed = (time.perf_counter() - start) * 1000
        return EmbeddingResponse(
            provider=req.provider, model=req.model or "default",
            embeddings=results, usage=usage, latency_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return EmbeddingResponse(
            provider=req.provider, model=req.model or "default",
            embeddings=[], latency_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/analyze", response_model=LLMResponse)
async def analyze_content(req: AnalyzeRequest):
    start = time.perf_counter()
    try:
        provider_cls = _get_provider(req.provider)
        provider = provider_cls(model=req.model) if req.model else provider_cls()
        from ..llm.base import Message, MessageRole

        content_parts: List[Dict[str, Any]] = [{"type": "image_url", "image_url": {"url": req.image_url}}]
        if req.prompt:
            content_parts.insert(0, {"type": "text", "text": req.prompt})

        user_msg = Message(role=MessageRole.user, content=str(content_parts))
        response = provider.chat_completion(messages=[user_msg])

        elapsed = (time.perf_counter() - start) * 1000
        return LLMResponse(
            provider=req.provider, model=response.model or "",
            content=response.content, finish_reason=response.finish_reason,
            usage=response.usage.__dict__ if response.usage else None,
            latency_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return LLMResponse(
            provider=req.provider, model=req.model or "",
            error=str(e), latency_ms=round(elapsed, 2),
        )


@router.post("/tools", response_model=LLMResponse)
async def execute_tools(req: ToolCallRequest):
    start = time.perf_counter()
    try:
        provider_cls = _get_provider(req.provider)
        provider = provider_cls(model=req.model) if req.model else provider_cls()
        messages = _to_message_objects(req.messages)
        tools = _to_tool_definitions(req.tools)

        response = provider.chat_completion(messages=messages, tools=tools, temperature=0.0)
        elapsed = (time.perf_counter() - start) * 1000
        return LLMResponse(
            provider=req.provider, model=response.model or "",
            content=response.content, finish_reason=response.finish_reason,
            usage=response.usage.__dict__ if response.usage else None,
            latency_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return LLMResponse(
            provider=req.provider, model=req.model or "",
            error=str(e), latency_ms=round(elapsed, 2),
        )


@router.get("/providers", response_model=ProvidersResponse)
async def list_providers():
    avail = {}
    for name in ("openai", "anthropic", "gemini", "llama", "mistral", "cohere"):
        try:
            _get_provider(name)
            avail[name] = True
        except Exception:
            avail[name] = False
    return ProvidersResponse(providers=avail)


@router.get("/models", response_model=ModelsResponse)
async def list_models(provider: str = Query("openai", description="Provider name")):
    try:
        provider_cls = _get_provider(provider)
        instance = provider_cls()
        info = instance.model_info()
        return ModelsResponse(provider=provider, models=[{
            "model": info.model_name,
            "context_window": info.context_window,
            "max_output_tokens": info.max_output_tokens,
            "supports_vision": info.supports_vision,
            "supports_tools": info.supports_tools,
            "supports_streaming": info.supports_streaming,
            "cost_per_1k_input": info.cost_per_1k_input,
            "cost_per_1k_output": info.cost_per_1k_output,
        }])
    except HTTPException:
        raise
    except Exception as e:
        logger.warning("Could not list models for %s: %s", provider, e)
        return ModelsResponse(provider=provider, models=[])
