import base64
import json
import logging
import os
from typing import Any, AsyncIterator, Dict, List, Optional, Union

from .base import (
    ChunkEvent,
    CompletionResponse,
    CompletionUsage,
    LLMProvider,
    Message,
    MessageRole,
    ModelInfo,
    RateLimitConfig,
    ToolDefinition,
    retry_with_exponential_backoff,
)

logger = logging.getLogger(__name__)

try:
    import anthropic
    from anthropic import AsyncAnthropic, Anthropic
    from anthropic.types import Message as AnthropicMessage, MessageStreamEvent

    _HAS_ANTHROPIC = True
except ImportError:
    _HAS_ANTHROPIC = False
    logger.warning("anthropic SDK not installed. Install with: pip install anthropic")


MODEL_INFO_MAP: Dict[str, ModelInfo] = {
    "claude-opus-4-20250514": ModelInfo(
        model_name="claude-opus-4-20250514",
        provider="anthropic",
        context_window=200000,
        max_output_tokens=64000,
        supports_vision=True,
        supports_tools=True,
        cost_per_1k_input=15.00,
        cost_per_1k_output=75.00,
    ),
    "claude-sonnet-4-20250514": ModelInfo(
        model_name="claude-sonnet-4-20250514",
        provider="anthropic",
        context_window=200000,
        max_output_tokens=64000,
        supports_vision=True,
        supports_tools=True,
        cost_per_1k_input=3.00,
        cost_per_1k_output=15.00,
    ),
    "claude-3-5-haiku-20241022": ModelInfo(
        model_name="claude-3-5-haiku-20241022",
        provider="anthropic",
        context_window=200000,
        max_output_tokens=8192,
        supports_vision=True,
        supports_tools=True,
        cost_per_1k_input=0.80,
        cost_per_1k_output=4.00,
    ),
    "claude-opus-4-20250514:thinking": ModelInfo(
        model_name="claude-opus-4-20250514:thinking",
        provider="anthropic",
        context_window=200000,
        max_output_tokens=64000,
        supports_vision=True,
        supports_tools=True,
        cost_per_1k_input=18.75,
        cost_per_1k_output=93.75,
    ),
    "claude-sonnet-4-20250514:thinking": ModelInfo(
        model_name="claude-sonnet-4-20250514:thinking",
        provider="anthropic",
        context_window=200000,
        max_output_tokens=64000,
        supports_vision=True,
        supports_tools=True,
        cost_per_1k_input=3.75,
        cost_per_1k_output=18.75,
    ),
}


class AnthropicProvider(LLMProvider):
    def __init__(
        self,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        rate_limit_config: Optional[RateLimitConfig] = None,
        max_retries: int = 3,
    ):
        self.base_url = base_url
        self.max_retries = max_retries
        super().__init__(model=model, api_key=api_key, rate_limit_config=rate_limit_config)

        if not _HAS_ANTHROPIC:
            raise ImportError(
                "anthropic package is required. Install with: pip install anthropic"
            )

    def _default_model(self) -> str:
        return "claude-sonnet-4-20250514"

    def _env_key_name(self) -> str:
        return "ANTHROPIC_API_KEY"

    @property
    def provider_name(self) -> str:
        return "anthropic"

    def model_info(self) -> ModelInfo:
        if self.model in MODEL_INFO_MAP:
            return MODEL_INFO_MAP[self.model]
        base = self.model
        if base and ":" in base:
            base = base.split(":")[0]
        for key in sorted(MODEL_INFO_MAP.keys(), reverse=True):
            if base and key.startswith(base.replace("-", "")):
                return MODEL_INFO_MAP[key]
        return MODEL_INFO_MAP["claude-sonnet-4-20250514"]

    def _init_client(self):
        self._client = Anthropic(
            api_key=self.api_key,
            base_url=self.base_url,
            max_retries=self.max_retries,
        )

    def _init_async_client(self):
        self._async_client = AsyncAnthropic(
            api_key=self.api_key,
            base_url=self.base_url,
            max_retries=self.max_retries,
        )

    @property
    def _thinking_mode(self) -> bool:
        return self.model and ":thinking" in self.model

    @property
    def _base_model(self) -> str:
        if self.model and ":" in self.model:
            return self.model.split(":")[0]
        return self.model or "claude-sonnet-4-20250514"

    # --- Chat Completion ---

    @retry_with_exponential_backoff(max_retries=3)
    def chat_completion(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[ToolDefinition]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        thinking_budget: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        stop_sequences: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> CompletionResponse:
        self._ensure_client()
        params = self._build_message_params(
            messages=messages,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
            tools=tools,
            thinking_budget=thinking_budget,
            metadata=metadata,
            top_p=top_p,
            top_k=top_k,
            stop_sequences=stop_sequences,
            **kwargs,
        )

        response: AnthropicMessage = self._client.messages.create(**params)
        return self._parse_message_response(response)

    async def chat_completion_async(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[ToolDefinition]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        thinking_budget: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        stop_sequences: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> CompletionResponse:
        self._ensure_async_client()
        params = self._build_message_params(
            messages=messages,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
            tools=tools,
            thinking_budget=thinking_budget,
            metadata=metadata,
            top_p=top_p,
            top_k=top_k,
            stop_sequences=stop_sequences,
            **kwargs,
        )

        await self.rate_limiter.acquire(2000)
        response: AnthropicMessage = await self._async_client.messages.create(**params)
        return self._parse_message_response(response)

    async def chat_completion_stream(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[ToolDefinition]] = None,
        thinking_budget: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        stop_sequences: Optional[List[str]] = None,
        **kwargs: Any,
    ) -> AsyncIterator[ChunkEvent]:
        self._ensure_async_client()
        params = self._build_message_params(
            messages=messages,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
            tools=tools,
            thinking_budget=thinking_budget,
            metadata=metadata,
            top_p=top_p,
            top_k=top_k,
            stop_sequences=stop_sequences,
            stream=True,
            **kwargs,
        )

        await self.rate_limiter.acquire(2000)

        async with self._async_client.messages.stream(**params) as stream:
            async for event in stream:
                yield self._parse_stream_event(event)

            final_message = await stream.get_final_message()
            usage_event = self._build_usage_from_message(final_message)
            yield ChunkEvent(delta="", finish_reason="stop", usage=usage_event)

    # --- Vision ---

    def chat_with_image(
        self,
        messages: List[Message],
        image_url: str,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> CompletionResponse:
        media_type = self._detect_media_type(image_url)
        image_data = self._fetch_image_data(image_url)
        b64 = base64.b64encode(image_data).decode("utf-8")

        user_msg = Message(
            role=MessageRole.user,
            content=[
                {"type": "text", "text": messages[-1].content or ""},
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": b64,
                    },
                },
            ],
        )
        messages.pop()
        messages.append(user_msg)
        return self.chat_completion(messages=messages, system=system, temperature=temperature, max_tokens=max_tokens)

    def chat_with_image_base64(
        self,
        messages: List[Message],
        image_data: bytes,
        media_type: str = "image/png",
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> CompletionResponse:
        b64 = base64.b64encode(image_data).decode("utf-8")
        user_msg = Message(
            role=MessageRole.user,
            content=[
                {"type": "text", "text": messages[-1].content or ""},
                {
                    "type": "image",
                    "source": {
                        "type": "base64",
                        "media_type": media_type,
                        "data": b64,
                    },
                },
            ],
        )
        messages.pop()
        messages.append(user_msg)
        return self.chat_completion(messages=messages, system=system, temperature=temperature, max_tokens=max_tokens)

    # --- Context Caching ---

    def chat_with_cache(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        cache_until: str = "ephemeral",
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[ToolDefinition]] = None,
    ) -> CompletionResponse:
        self._ensure_client()
        system_blocks = []
        if system:
            system_blocks.append({
                "type": "text",
                "text": system,
                "cache_control": {"type": cache_until},
            })

        api_messages = []
        for msg in messages:
            api_messages.append(self._message_to_anthropic(msg))

        if api_messages:
            last_content = api_messages[-1].get("content", [])
            if isinstance(last_content, list):
                for item in last_content:
                    if isinstance(item, dict) and item.get("type") == "text":
                        item["cache_control"] = {"type": cache_until}

        params = {
            "model": self._base_model,
            "messages": api_messages,
            "max_tokens": max_tokens or 4096,
            "system": system_blocks if system_blocks else None,
        }
        if tools:
            params["tools"] = self._tools_to_anthropic(tools)
        if temperature is not None:
            params["temperature"] = temperature

        response = self._client.messages.create(**params)
        return self._parse_message_response(response)

    # --- Token Counting ---

    def count_tokens(self, text: str) -> int:
        self._ensure_client()
        response = self._client.messages.count_tokens(
            model=self._base_model,
            messages=[{"role": "user", "content": text}],
        )
        return response.input_tokens

    # --- Internal Helpers ---

    def _build_message_params(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[ToolDefinition]] = None,
        thinking_budget: Optional[int] = None,
        metadata: Optional[Dict[str, Any]] = None,
        top_p: Optional[float] = None,
        top_k: Optional[int] = None,
        stop_sequences: Optional[List[str]] = None,
        stream: bool = False,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        api_messages = [self._message_to_anthropic(m) for m in messages]

        params: Dict[str, Any] = {
            "model": self._base_model,
            "messages": api_messages,
            "max_tokens": max_tokens or 8192,
            **kwargs,
        }

        if system:
            params["system"] = system
        if temperature is not None:
            params["temperature"] = temperature
        if top_p is not None:
            params["top_p"] = top_p
        if top_k is not None:
            params["top_k"] = top_k
        if stop_sequences is not None:
            params["stop_sequences"] = stop_sequences
        if metadata is not None:
            params["metadata"] = metadata

        if tools:
            params["tools"] = self._tools_to_anthropic(tools)

        if self._thinking_mode:
            params["thinking"] = {
                "type": "enabled",
                "budget_tokens": thinking_budget or 16000,
            }

        if stream:
            params["stream"] = stream

        return params

    def _message_to_anthropic(self, msg: Message) -> Dict[str, Any]:
        if msg.role == MessageRole.system:
            return {"role": "user", "content": msg.content or ""}

        if msg.role == MessageRole.tool:
            return {
                "role": "user",
                "content": [
                    {
                        "type": "tool_result",
                        "tool_use_id": msg.tool_call_id or "",
                        "content": msg.content or "",
                    }
                ],
            }

        result: Dict[str, Any] = {"role": msg.role.value}

        if isinstance(msg.content, str):
            result["content"] = msg.content
        elif isinstance(msg.content, list):
            result["content"] = msg.content
        else:
            result["content"] = msg.content or ""

        if msg.tool_calls:
            content_blocks = []
            if isinstance(result["content"], str) and result["content"]:
                content_blocks.append({"type": "text", "text": result["content"]})
            for tc in msg.tool_calls:
                fn = tc.get("function", {})
                try:
                    input_data = json.loads(fn.get("arguments", "{}"))
                except (json.JSONDecodeError, TypeError):
                    input_data = {}
                content_blocks.append({
                    "type": "tool_use",
                    "id": tc.get("id", ""),
                    "name": fn.get("name", ""),
                    "input": input_data,
                })
            result["content"] = content_blocks

        return result

    def _tools_to_anthropic(self, tools: List[ToolDefinition]) -> List[Dict[str, Any]]:
        return [
            {
                "name": t.name,
                "description": t.description,
                "input_schema": {
                    "type": "object",
                    "properties": t.parameters.get("properties", {}),
                    "required": t.parameters.get("required", []),
                },
            }
            for t in tools
        ]

    def _parse_message_response(self, response: AnthropicMessage) -> CompletionResponse:
        content = None
        tool_calls = None

        for block in response.content:
            if block.type == "text":
                content = (content or "") + block.text
            elif block.type == "tool_use":
                if tool_calls is None:
                    tool_calls = []
                tool_calls.append({
                    "id": block.id,
                    "type": "function",
                    "function": {
                        "name": block.name,
                        "arguments": json.dumps(block.input),
                    },
                })

        usage = None
        if response.usage:
            info = self.model_info()
            usage = self._build_usage(
                input_tokens=response.usage.input_tokens,
                output_tokens=response.usage.output_tokens,
                cost_per_1k_input=info.cost_per_1k_input,
                cost_per_1k_output=info.cost_per_1k_output,
            )

        return CompletionResponse(
            content=content,
            tool_calls=tool_calls,
            finish_reason="stop",
            usage=usage,
            model=response.model,
            provider="anthropic",
            raw_response=response,
        )

    def _parse_stream_event(self, event: Any) -> ChunkEvent:
        if hasattr(event, "type"):
            if event.type == "content_block_delta":
                delta = event.delta
                if hasattr(delta, "text"):
                    return ChunkEvent(delta=delta.text or "")
                if hasattr(delta, "partial_json"):
                    return ChunkEvent(delta=delta.partial_json or "")
            elif event.type == "content_block_stop":
                return ChunkEvent(delta="")
            elif event.type == "message_delta":
                if hasattr(event, "usage") and event.usage:
                    usage = CompletionUsage(
                        prompt_tokens=0,
                        output_tokens=getattr(event.usage, "output_tokens", 0),
                        total_tokens=getattr(event.usage, "output_tokens", 0),
                    )
                    return ChunkEvent(delta="", finish_reason="stop", usage=usage)
        return ChunkEvent(delta="")

    def _build_usage_from_message(self, message: AnthropicMessage) -> Optional[CompletionUsage]:
        if message.usage:
            info = self.model_info()
            usage = self._build_usage(
                input_tokens=message.usage.input_tokens,
                output_tokens=message.usage.output_tokens,
                cost_per_1k_input=info.cost_per_1k_input,
                cost_per_1k_output=info.cost_per_1k_output,
            )
            return usage
        return None

    def _detect_media_type(self, url: str) -> str:
        ext = os.path.splitext(url.split("?")[0])[1].lower()
        mapping = {
            ".png": "image/png",
            ".jpg": "image/jpeg",
            ".jpeg": "image/jpeg",
            ".gif": "image/gif",
            ".webp": "image/webp",
        }
        return mapping.get(ext, "image/png")

    def _fetch_image_data(self, url: str) -> bytes:
        if url.startswith("http://") or url.startswith("https://"):
            import requests
            resp = requests.get(url, timeout=30)
            resp.raise_for_status()
            return resp.content
        with open(url, "rb") as f:
            return f.read()
