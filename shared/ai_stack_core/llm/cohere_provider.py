import json
import logging
import os
from typing import Any, AsyncIterator, Dict, List, Optional, Union

from .base import (
    ChunkEvent, CompletionResponse, CompletionUsage, LLMProvider,
    Message, MessageRole, ModelInfo, RateLimitConfig, ToolDefinition,
    retry_with_exponential_backoff,
)

logger = logging.getLogger(__name__)

try:
    import cohere
    from cohere import ClientV2, AsyncClientV2
    from cohere.types import (
        ChatMessage, ToolCall as CohereToolCall, ToolResult,
        Tool as CohereTool, ToolFunction, Source,
        ChatStreamRequest, ChatRequest,
    )
    _HAS_COHERE = True
except ImportError:
    _HAS_COHERE = False
    logger.warning("cohere SDK not installed. Install with: pip install cohere")

MODEL_INFO_MAP: Dict[str, ModelInfo] = {
    "command-r-plus-08-2024": ModelInfo(
        model_name="command-r-plus-08-2024", provider="cohere",
        context_window=128000, max_output_tokens=4096,
        supports_vision=False, supports_tools=True,
        cost_per_1k_input=3.00, cost_per_1k_output=15.00,
    ),
    "command-r-08-2024": ModelInfo(
        model_name="command-r-08-2024", provider="cohere",
        context_window=128000, max_output_tokens=4096,
        supports_vision=False, supports_tools=True,
        cost_per_1k_input=0.50, cost_per_1k_output=1.50,
    ),
    "command-r7b-12-2024": ModelInfo(
        model_name="command-r7b-12-2024", provider="cohere",
        context_window=128000, max_output_tokens=4096,
        supports_vision=False, supports_tools=False,
        cost_per_1k_input=0.0375, cost_per_1k_output=0.15,
    ),
    "embed-english-v3.0": ModelInfo(
        model_name="embed-english-v3.0", provider="cohere",
        context_window=512, max_output_tokens=1,
        cost_per_1k_input=0.10, cost_per_1k_output=0.0,
    ),
    "embed-multilingual-v3.0": ModelInfo(
        model_name="embed-multilingual-v3.0", provider="cohere",
        context_window=512, max_output_tokens=1,
        cost_per_1k_input=0.10, cost_per_1k_output=0.0,
    ),
}

class CohereProvider(LLMProvider):
    def __init__(self, model=None, api_key=None, rate_limit_config=None):
        super().__init__(model=model, api_key=api_key, rate_limit_config=rate_limit_config)
        if not _HAS_COHERE:
            raise ImportError("cohere package required. Install with: pip install cohere")

    def _default_model(self) -> str:
        return "command-r-plus-08-2024"

    def _env_key_name(self) -> str:
        return "COHERE_API_KEY"

    @property
    def provider_name(self) -> str:
        return "cohere"

    def model_info(self) -> ModelInfo:
        if self.model in MODEL_INFO_MAP:
            return MODEL_INFO_MAP[self.model]
        for key in sorted(MODEL_INFO_MAP.keys(), reverse=True):
            if self.model and key.split("-")[0] in self.model:
                return MODEL_INFO_MAP[key]
        return MODEL_INFO_MAP["command-r-plus-08-2024"]

    def _init_client(self):
        self._client = cohere.ClientV2(api_key=self.api_key)

    def _init_async_client(self):
        self._async_client = cohere.AsyncClientV2(api_key=self.api_key)

    def chat_completion(self, messages, system=None, temperature=0.7, max_tokens=None,
                         tools=None, response_format=None, top_p=0.95, stop_sequences=None,
                         frequency_penalty=0.0, presence_penalty=0.0, seed=None,
                         documents=None, citation_mode=None, **kw):
        self._ensure_client()
        params = self._build_chat_params(messages=messages, system=system, temperature=temperature,
            max_tokens=max_tokens, tools=tools, top_p=top_p, stop_sequences=stop_sequences,
            frequency_penalty=frequency_penalty, presence_penalty=presence_penalty,
            seed=seed, documents=documents, citation_mode=citation_mode, **kw)
        response = self._client.chat(**params)
        return self._parse_response(response)

    async def chat_completion_async(self, messages, system=None, temperature=0.7, max_tokens=None,
                                     tools=None, response_format=None, top_p=0.95, stop_sequences=None,
                                     frequency_penalty=0.0, presence_penalty=0.0, seed=None,
                                     documents=None, citation_mode=None, **kw):
        self._ensure_async_client()
        params = self._build_chat_params(messages=messages, system=system, temperature=temperature,
            max_tokens=max_tokens, tools=tools, top_p=top_p, stop_sequences=stop_sequences,
            frequency_penalty=frequency_penalty, presence_penalty=presence_penalty,
            seed=seed, documents=documents, citation_mode=citation_mode, **kw)
        await self.rate_limiter.acquire(2000)
        response = await self._async_client.chat(**params)
        return self._parse_response(response)

    async def chat_completion_stream(self, messages, system=None, temperature=0.7, max_tokens=None,
                                      tools=None, top_p=0.95, stop_sequences=None,
                                      frequency_penalty=0.0, presence_penalty=0.0, seed=None,
                                      documents=None, citation_mode=None, **kw):
        self._ensure_async_client()
        params = self._build_chat_params(messages=messages, system=system, temperature=temperature,
            max_tokens=max_tokens, tools=tools, top_p=top_p, stop_sequences=stop_sequences,
            frequency_penalty=frequency_penalty, presence_penalty=presence_penalty,
            seed=seed, documents=documents, citation_mode=citation_mode, stream=True, **kw)
        await self.rate_limiter.acquire(2000)
        async for event in self._async_client.chat_stream(**params):
            yield self._parse_stream_event(event)

    def _build_chat_params(self, messages, system=None, temperature=0.7, max_tokens=None,
                           tools=None, top_p=0.95, stop_sequences=None,
                           frequency_penalty=0.0, presence_penalty=0.0, seed=None,
                           documents=None, citation_mode=None, stream=False, **kw):
        api_messages = []
        for msg in messages:
            api_messages.append(self._message_to_cohere(msg))
        params: Dict[str, Any] = {
            "model": self.model,
            "messages": api_messages,
            "temperature": temperature,
            "top_p": top_p,
            **kw,
        }
        if system:
            params["system"] = system
        if max_tokens is not None: params["max_tokens"] = max_tokens
        if stop_sequences: params["stop_sequences"] = stop_sequences
        if frequency_penalty: params["frequency_penalty"] = frequency_penalty
        if presence_penalty: params["presence_penalty"] = presence_penalty
        if seed is not None: params["seed"] = seed
        if documents:
            if isinstance(documents[0], str):
                params["documents"] = [{"text": d} for d in documents]
            else:
                params["documents"] = documents
        if citation_mode:
            params["citation_mode"] = citation_mode
        if tools:
            params["tools"] = [CohereTool(function=ToolFunction(name=t.name, description=t.description, parameters=t.parameters)) for t in tools]
        if stream:
            params["stream"] = stream
        return params

    def _message_to_cohere(self, msg):
        if msg.role == MessageRole.system:
            return {"role": "system", "content": msg.content or ""}
        if msg.role == MessageRole.tool:
            return {"role": "tool", "tool_call_id": msg.tool_call_id or "", "content": msg.content or ""}
        if msg.role == MessageRole.assistant and msg.tool_calls:
            tc_list = []
            for tc in msg.tool_calls:
                fn = tc.get("function", {})
                tc_list.append({"id": tc.get("id", ""), "type": "function", "function": {"name": fn.get("name", ""), "arguments": fn.get("arguments", "{}")}})
            return {"role": "assistant", "content": msg.content or "", "tool_calls": tc_list}
        return {"role": msg.role.value, "content": msg.content or ""}

    def _parse_response(self, response):
        content = None
        tool_calls = None
        finish_reason = None
        usage = None
        if hasattr(response, "message"):
            msg = response.message
            if hasattr(msg, "content"):
                if isinstance(msg.content, list):
                    content = "".join(c.text if hasattr(c, "text") else str(c) for c in msg.content)
                else:
                    content = msg.content
            if hasattr(msg, "tool_calls") and msg.tool_calls:
                tool_calls = [{"id": tc.id, "type": "function",
                               "function": {"name": tc.function.name, "arguments": json.dumps(tc.function.arguments)}}
                              for tc in msg.tool_calls]
        finish_reason = getattr(response, "finish_reason", None)
        if hasattr(response, "usage") and response.usage:
            u = response.usage
            if hasattr(u, "billed_units"):
                usage = self._build_usage(u.billed_units.input_tokens or 0, u.billed_units.output_tokens or 0)
        citations = None
        if hasattr(response, "citations") and response.citations:
            citations = [{"text": c.text, "start": c.start, "end": c.end} if hasattr(c, "text") else c for c in response.citations]
        documents = None
        if hasattr(response, "documents") and response.documents:
            documents = [d.to_dict() if hasattr(d, "to_dict") else d for d in response.documents]
        return CompletionResponse(content=content, tool_calls=tool_calls,
            finish_reason=finish_reason, usage=usage,
            model=getattr(response, "model", self.model), provider="cohere", raw_response=response)

    def _parse_stream_event(self, event):
        event_type = getattr(event, "type", None) or getattr(event, "event_type", "")
        delta = ""
        finish_reason = None
        if event_type in ("content-delta", "text-generation"):
            if hasattr(event, "delta") and hasattr(event.delta, "message"):
                delta = event.delta.message.content or ""
            elif hasattr(event, "text"):
                delta = event.text or ""
        if event_type in ("stream-end", "complete"):
            finish_reason = getattr(event, "finish_reason", "complete")
        return ChunkEvent(delta=delta, finish_reason=finish_reason)

    def create_embeddings(self, input, model=None, input_type="search_document"):
        self._ensure_client()
        model = model or "embed-english-v3.0"
        inputs = input if isinstance(input, list) else [input]
        response = self._client.embed(model=model, texts=inputs, input_type=input_type)
        return [e for e in response.embeddings]

    async def create_embeddings_async(self, input, model=None, input_type="search_document"):
        self._ensure_async_client()
        model = model or "embed-english-v3.0"
        inputs = input if isinstance(input, list) else [input]
        response = await self._async_client.embed(model=model, texts=inputs, input_type=input_type)
        return [e for e in response.embeddings]

    def tokenize(self, text: str, model=None) -> List[int]:
        self._ensure_client()
        response = self._client.tokenize(text=text, model=model or self.model)
        return response.tokens

    def detokenize(self, tokens: List[int], model=None) -> str:
        self._ensure_client()
        response = self._client.detokenize(tokens=tokens, model=model or self.model)
        return response.text

    def rerank(self, query: str, documents: List[str], model="rerank-english-v3.0", top_n: int = 5):
        self._ensure_client()
        response = self._client.rerank(query=query, documents=documents, model=model, top_n=top_n)
        return [{"index": r.index, "relevance_score": r.relevance_score, "text": documents[r.index]} for r in response.results]

    def classify(self, inputs, examples=None, model="embed-english-v3.0"):
        self._ensure_client()
        response = self._client.classify(inputs=inputs, examples=examples or [], model=model)
        return [{"prediction": c.prediction, "confidence": c.confidence} for c in response.classifications]
