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
    from mistralai import Mistral
    from mistralai.models import (
        ChatCompletionResponse, AssistantMessage, ToolMessage, UserMessage,
        FunctionCall, ToolCall, Tool as MistralTool, Function as MistralFunction,
    )
    from mistralai.models.sdkerror import SDKError
    _HAS_MISTRAL = True
except ImportError:
    _HAS_MISTRAL = False
    logger.warning("mistralai SDK not installed. Install with: pip install mistralai")

MODEL_INFO_MAP: Dict[str, ModelInfo] = {
    "mistral-large-latest": ModelInfo(
        model_name="mistral-large-latest", provider="mistral",
        context_window=128000, max_output_tokens=8192,
        supports_vision=True, supports_tools=True,
        cost_per_1k_input=2.00, cost_per_1k_output=6.00,
    ),
    "mistral-small-latest": ModelInfo(
        model_name="mistral-small-latest", provider="mistral",
        context_window=32000, max_output_tokens=8192,
        supports_vision=False, supports_tools=True,
        cost_per_1k_input=1.00, cost_per_1k_output=3.00,
    ),
    "mistral-embed": ModelInfo(
        model_name="mistral-embed", provider="mistral",
        context_window=8000, max_output_tokens=1,
        supports_vision=False, supports_tools=False,
        cost_per_1k_input=0.10, cost_per_1k_output=0.0,
    ),
    "open-mistral-nemo": ModelInfo(
        model_name="open-mistral-nemo", provider="mistral",
        context_window=128000, max_output_tokens=8192,
        supports_vision=False, supports_tools=True,
        cost_per_1k_input=0.30, cost_per_1k_output=0.30,
    ),
    "codestral-latest": ModelInfo(
        model_name="codestral-latest", provider="mistral",
        context_window=256000, max_output_tokens=8192,
        supports_vision=False, supports_tools=True,
        cost_per_1k_input=1.00, cost_per_1k_output=3.00,
    ),
}

class MistralProvider(LLMProvider):
    def __init__(self, model=None, api_key=None, server_url=None, rate_limit_config=None):
        self.server_url = server_url
        super().__init__(model=model, api_key=api_key, rate_limit_config=rate_limit_config)
        if not _HAS_MISTRAL:
            raise ImportError("mistralai package required. Install with: pip install mistralai")

    def _default_model(self) -> str:
        return "mistral-large-latest"

    def _env_key_name(self) -> str:
        return "MISTRAL_API_KEY"

    @property
    def provider_name(self) -> str:
        return "mistral"

    def model_info(self) -> ModelInfo:
        if self.model in MODEL_INFO_MAP:
            return MODEL_INFO_MAP[self.model]
        for key in sorted(MODEL_INFO_MAP.keys(), reverse=True):
            if self.model and self.model.startswith(key.split("-")[0]):
                return MODEL_INFO_MAP[key]
        return MODEL_INFO_MAP["mistral-large-latest"]

    def _init_client(self):
        kw = {"api_key": self.api_key}
        if self.server_url: kw["server_url"] = self.server_url
        self._client = Mistral(**kw)

    def _init_async_client(self):
        kw = {"api_key": self.api_key}
        if self.server_url: kw["server_url"] = self.server_url
        self._async_client = Mistral(async_client=True, **kw)

    def chat_completion(self, messages, system=None, temperature=0.7, max_tokens=None,
                         tools=None, response_format=None, top_p=1.0, stop=None,
                         random_seed=None, safe_prompt=False, **kw):
        self._ensure_client()
        params = self._build_chat_params(messages=messages, system=system, temperature=temperature,
            max_tokens=max_tokens, tools=tools, response_format=response_format, top_p=top_p,
            stop=stop, random_seed=random_seed, safe_prompt=safe_prompt, **kw)
        response = self._client.chat.complete(**params)
        return self._parse_response(response)

    async def chat_completion_async(self, messages, system=None, temperature=0.7, max_tokens=None,
                                     tools=None, response_format=None, top_p=1.0, stop=None,
                                     random_seed=None, safe_prompt=False, **kw):
        self._ensure_async_client()
        params = self._build_chat_params(messages=messages, system=system, temperature=temperature,
            max_tokens=max_tokens, tools=tools, response_format=response_format, top_p=top_p,
            stop=stop, random_seed=random_seed, safe_prompt=safe_prompt, **kw)
        await self.rate_limiter.acquire(2000)
        response = await self._async_client.chat.complete(**params)
        return self._parse_response(response)

    async def chat_completion_stream(self, messages, system=None, temperature=0.7, max_tokens=None,
                                      tools=None, top_p=1.0, stop=None, random_seed=None,
                                      safe_prompt=False, **kw):
        self._ensure_async_client()
        params = self._build_chat_params(messages=messages, system=system, temperature=temperature,
            max_tokens=max_tokens, tools=tools, top_p=top_p, stop=stop, random_seed=random_seed,
            safe_prompt=safe_prompt, stream=True, **kw)
        await self.rate_limiter.acquire(2000)
        async for chunk in await self._async_client.chat.stream(**params):
            yield self._parse_stream_chunk(chunk)

    def _build_chat_params(self, messages, system=None, temperature=0.7, max_tokens=None,
                           tools=None, response_format=None, top_p=1.0, stop=None,
                           random_seed=None, safe_prompt=False, stream=False, **kw):
        api_messages = []
        if system:
            api_messages.append({"role": "system", "content": system})
        for msg in messages:
            api_messages.append(self._message_to_mistral(msg))
        params: Dict[str, Any] = {
            "model": self.model,
            "messages": api_messages,
            "temperature": temperature,
            "top_p": top_p,
            "safe_prompt": safe_prompt,
            **kw,
        }
        if max_tokens is not None: params["max_tokens"] = max_tokens
        if stop is not None: params["stop"] = stop if isinstance(stop, list) else [stop]
        if random_seed is not None: params["random_seed"] = random_seed
        if tools:
            params["tools"] = [MistralTool(function=MistralFunction(name=t.name, description=t.description, parameters=t.parameters)) for t in tools]
        if response_format:
            params["response_format"] = response_format
        if stream:
            params["stream"] = stream
        return params

    def _message_to_mistral(self, msg):
        if msg.role == MessageRole.tool:
            return {"role": "tool", "name": msg.name or "function", "content": msg.content or "", "tool_call_id": msg.tool_call_id or ""}
        d = msg.to_dict()
        if msg.tool_calls:
            d["tool_calls"] = [
                {"id": tc["id"], "type": "function",
                 "function": {"name": tc["function"]["name"], "arguments": tc["function"]["arguments"]}}
                for tc in msg.tool_calls
            ]
        return d

    def _parse_response(self, response):
        choice = response.choices[0]
        msg = choice.message
        content = msg.content
        tool_calls = None
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            tool_calls = [{"id": tc.id, "type": "function",
                           "function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                          for tc in msg.tool_calls]
        usage = None
        if response.usage:
            usage = self._build_usage(response.usage.prompt_tokens or 0, response.usage.completion_tokens or 0)
        return CompletionResponse(content=content, tool_calls=tool_calls,
            finish_reason=choice.finish_reason, usage=usage,
            model=response.model, provider="mistral", raw_response=response)

    def _parse_stream_chunk(self, chunk):
        delta = ""
        finish_reason = None
        if chunk.data and chunk.data.choices:
            choice = chunk.data.choices[0]
            delta_obj = choice.delta
            if delta_obj and delta_obj.content:
                delta = delta_obj.content
            finish_reason = choice.finish_reason
        return ChunkEvent(delta=delta, finish_reason=finish_reason)

    def create_embeddings(self, input, model=None):
        self._ensure_client()
        model = model or "mistral-embed"
        inputs = input if isinstance(input, list) else [input]
        response = self._client.embeddings.create(model=model, inputs=inputs)
        return [d.embedding for d in response.data]

    async def create_embeddings_async(self, input, model=None):
        self._ensure_async_client()
        model = model or "mistral-embed"
        inputs = input if isinstance(input, list) else [input]
        response = await self._async_client.embeddings.create(model=model, inputs=inputs)
        return [d.embedding for d in response.data]

    def chat_with_agent(self, agent_id, messages, temperature=0.7, max_tokens=None):
        self._ensure_client()
        api_messages = [{"role": "user", "content": m.content or ""} for m in messages if m.content]
        response = self._client.agents.complete(
            agent_id=agent_id, messages=api_messages,
            temperature=temperature, max_tokens=max_tokens or 4096,
        )
        return self._parse_response(response)

    async def chat_with_agent_async(self, agent_id, messages, temperature=0.7, max_tokens=None):
        self._ensure_async_client()
        api_messages = [{"role": "user", "content": m.content or ""} for m in messages if m.content]
        response = await self._async_client.agents.complete(
            agent_id=agent_id, messages=api_messages,
            temperature=temperature, max_tokens=max_tokens or 4096,
        )
        return self._parse_response(response)
