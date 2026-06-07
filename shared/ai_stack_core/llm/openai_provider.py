import base64
import json
import logging
import os
import time
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple, Union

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
    import openai
    from openai import AsyncOpenAI, OpenAI
    from openai.types.chat import ChatCompletion, ChatCompletionChunk
    from openai.types.chat.chat_completion_chunk import ChoiceDelta
    from openai.types.embedding import Embedding
    from openai.types.beta.assistant import Assistant
    from openai.types.beta.thread import Thread
    from openai.types.beta.threads.run import Run
    from openai.types.beta.threads.message import Message as BetaMessage

    _HAS_OPENAI = True
except ImportError:
    _HAS_OPENAI = False
    logger.warning("openai SDK not installed. Install with: pip install openai")


MODEL_INFO_MAP: Dict[str, ModelInfo] = {
    "gpt-4o": ModelInfo(
        model_name="gpt-4o",
        provider="openai",
        context_window=128000,
        max_output_tokens=16384,
        supports_vision=True,
        supports_tools=True,
        supports_structured_output=True,
        cost_per_1k_input=2.50,
        cost_per_1k_output=10.00,
    ),
    "gpt-4o-mini": ModelInfo(
        model_name="gpt-4o-mini",
        provider="openai",
        context_window=128000,
        max_output_tokens=16384,
        supports_vision=True,
        supports_tools=True,
        supports_structured_output=True,
        cost_per_1k_input=0.15,
        cost_per_1k_output=0.60,
    ),
    "o3": ModelInfo(
        model_name="o3",
        provider="openai",
        context_window=200000,
        max_output_tokens=100000,
        supports_vision=True,
        supports_tools=True,
        supports_structured_output=True,
        cost_per_1k_input=10.00,
        cost_per_1k_output=40.00,
    ),
    "o4-mini": ModelInfo(
        model_name="o4-mini",
        provider="openai",
        context_window=200000,
        max_output_tokens=100000,
        supports_vision=True,
        supports_tools=True,
        supports_structured_output=True,
        cost_per_1k_input=1.10,
        cost_per_1k_output=4.40,
    ),
    "text-embedding-3-large": ModelInfo(
        model_name="text-embedding-3-large",
        provider="openai",
        context_window=8191,
        max_output_tokens=1,
        cost_per_1k_input=0.13,
        cost_per_1k_output=0.0,
    ),
    "text-embedding-3-small": ModelInfo(
        model_name="text-embedding-3-small",
        provider="openai",
        context_window=8191,
        max_output_tokens=1,
        cost_per_1k_input=0.02,
        cost_per_1k_output=0.0,
    ),
}


class OpenAIProvider(LLMProvider):
    def __init__(
        self,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        organization: Optional[str] = None,
        rate_limit_config: Optional[RateLimitConfig] = None,
        default_headers: Optional[Dict[str, str]] = None,
    ):
        self.base_url = base_url
        self.organization = organization
        self.default_headers = default_headers
        super().__init__(model=model, api_key=api_key, rate_limit_config=rate_limit_config)

        if not _HAS_OPENAI:
            raise ImportError(
                "openai package is required. Install with: pip install openai"
            )

    def _default_model(self) -> str:
        return "gpt-4o"

    def _env_key_name(self) -> str:
        return "OPENAI_API_KEY"

    @property
    def provider_name(self) -> str:
        return "openai"

    def model_info(self) -> ModelInfo:
        base = self.model.split("-")[0] if self.model else "gpt"
        if self.model in MODEL_INFO_MAP:
            return MODEL_INFO_MAP[self.model]
        for key in sorted(MODEL_INFO_MAP.keys(), reverse=True):
            if self.model and self.model.startswith(key):
                return MODEL_INFO_MAP[key]
        return MODEL_INFO_MAP["gpt-4o"]

    def _init_client(self):
        self._client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            organization=self.organization,
            default_headers=self.default_headers,
        )

    def _init_async_client(self):
        self._async_client = AsyncOpenAI(
            api_key=self.api_key,
            base_url=self.base_url,
            organization=self.organization,
            default_headers=self.default_headers,
        )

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
        top_p: float = 1.0,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0,
        stop: Optional[Union[str, List[str]]] = None,
        seed: Optional[int] = None,
        user: Optional[str] = None,
        **kwargs: Any,
    ) -> CompletionResponse:
        self._ensure_client()
        params = self._build_chat_params(
            messages=messages,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
            tools=tools,
            response_format=response_format,
            top_p=top_p,
            frequency_penalty=frequency_penalty,
            presence_penalty=presence_penalty,
            stop=stop,
            seed=seed,
            user=user,
            **kwargs,
        )

        estimated_tokens = TokenCounter.count_messages(messages, self.model) + 500
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                import asyncio as _asyncio
                _asyncio.ensure_future(self.rate_limiter.acquire(estimated_tokens))
            else:
                pass
        except RuntimeError:
            pass

        response: ChatCompletion = self._client.chat.completions.create(**params)
        return self._parse_chat_response(response)

    async def chat_completion_async(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[ToolDefinition]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        top_p: float = 1.0,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0,
        stop: Optional[Union[str, List[str]]] = None,
        seed: Optional[int] = None,
        user: Optional[str] = None,
        **kwargs: Any,
    ) -> CompletionResponse:
        self._ensure_async_client()
        params = self._build_chat_params(
            messages=messages,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
            tools=tools,
            response_format=response_format,
            top_p=top_p,
            frequency_penalty=frequency_penalty,
            presence_penalty=presence_penalty,
            stop=stop,
            seed=seed,
            user=user,
            **kwargs,
        )

        estimated_tokens = TokenCounter.count_messages(messages, self.model) + 500
        await self.rate_limiter.acquire(estimated_tokens)

        response: ChatCompletion = await self._async_client.chat.completions.create(**params)
        return self._parse_chat_response(response)

    async def chat_completion_stream(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[ToolDefinition]] = None,
        top_p: float = 1.0,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0,
        stop: Optional[Union[str, List[str]]] = None,
        seed: Optional[int] = None,
        **kwargs: Any,
    ) -> AsyncIterator[ChunkEvent]:
        self._ensure_async_client()
        params = self._build_chat_params(
            messages=messages,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
            tools=tools,
            top_p=top_p,
            frequency_penalty=frequency_penalty,
            presence_penalty=presence_penalty,
            stop=stop,
            seed=seed,
            stream=True,
            stream_options={"include_usage": True},
            **kwargs,
        )

        estimated_tokens = TokenCounter.count_messages(messages, self.model) + 500
        await self.rate_limiter.acquire(estimated_tokens)

        stream = await self._async_client.chat.completions.create(**params)
        async for chunk in stream:
            yield self._parse_chunk(chunk)

    # --- Embeddings ---

    def create_embeddings(
        self,
        input: Union[str, List[str]],
        model: Optional[str] = None,
        dimensions: Optional[int] = None,
        user: Optional[str] = None,
    ) -> List[List[float]]:
        self._ensure_client()
        model = model or self.model
        params: Dict[str, Any] = {
            "model": model,
            "input": input if isinstance(input, list) else [input],
        }
        if dimensions:
            params["dimensions"] = dimensions
        if user:
            params["user"] = user

        response = self._client.embeddings.create(**params)
        embeddings = [item.embedding for item in response.data]
        usage = CompletionUsage(
            prompt_tokens=response.usage.prompt_tokens,
            completion_tokens=0,
            total_tokens=response.usage.total_tokens,
        )
        info = MODEL_INFO_MAP.get(model, self.model_info())
        self.cost_tracker.add(usage.prompt_tokens, 0, info.cost_per_1k_input, 0)
        return embeddings

    async def create_embeddings_async(
        self,
        input: Union[str, List[str]],
        model: Optional[str] = None,
        dimensions: Optional[int] = None,
    ) -> List[List[float]]:
        self._ensure_async_client()
        model = model or self.model
        params: Dict[str, Any] = {
            "model": model,
            "input": input if isinstance(input, list) else [input],
        }
        if dimensions:
            params["dimensions"] = dimensions

        response = await self._async_client.embeddings.create(**params)
        embeddings = [item.embedding for item in response.data]
        usage = CompletionUsage(
            prompt_tokens=response.usage.prompt_tokens,
            completion_tokens=0,
            total_tokens=response.usage.total_tokens,
        )
        info = MODEL_INFO_MAP.get(model, self.model_info())
        self.cost_tracker.add(usage.prompt_tokens, 0, info.cost_per_1k_input, 0)
        return embeddings

    # --- Vision ---

    def chat_with_image(
        self,
        messages: List[Message],
        image_url: str,
        image_detail: str = "auto",
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> CompletionResponse:
        user_msg = Message(role=MessageRole.user, content=[
            {"type": "text", "text": m.content or ""},
            {
                "type": "image_url",
                "image_url": {"url": image_url, "detail": image_detail},
            },
        ])
        messages.append(user_msg)
        return self.chat_completion(
            messages=messages,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def chat_with_image_async(
        self,
        messages: List[Message],
        image_url: str,
        image_detail: str = "auto",
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> CompletionResponse:
        user_msg = Message(role=MessageRole.user, content=[
            {"type": "text", "text": m.content or ""},
            {
                "type": "image_url",
                "image_url": {"url": image_url, "detail": image_detail},
            },
        ])
        messages.append(user_msg)
        return self.chat_completion_async(
            messages=messages,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def chat_with_image_base64(
        self,
        messages: List[Message],
        image_data: bytes,
        image_detail: str = "auto",
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> CompletionResponse:
        b64 = base64.b64encode(image_data).decode("utf-8")
        data_url = f"data:image/png;base64,{b64}"
        return self.chat_with_image(
            messages, data_url, image_detail, system, temperature, max_tokens
        )

    # --- Assistants API ---

    def create_assistant(
        self,
        name: str,
        instructions: str,
        model: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        tool_resources: Optional[Dict[str, Any]] = None,
        temperature: float = 0.7,
        top_p: float = 1.0,
        metadata: Optional[Dict[str, str]] = None,
    ) -> Assistant:
        self._ensure_client()
        return self._client.beta.assistants.create(
            model=model or self.model,
            name=name,
            instructions=instructions,
            tools=tools or [],
            tool_resources=tool_resources,
            temperature=temperature,
            top_p=top_p,
            metadata=metadata,
        )

    def create_thread(
        self,
        messages: Optional[List[Dict[str, Any]]] = None,
        metadata: Optional[Dict[str, str]] = None,
    ) -> Thread:
        self._ensure_client()
        return self._client.beta.threads.create(
            messages=messages,
            metadata=metadata,
        )

    def create_run(
        self,
        thread_id: str,
        assistant_id: str,
        instructions: Optional[str] = None,
        additional_instructions: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        temperature: Optional[float] = None,
        top_p: Optional[float] = None,
        stream: bool = False,
        max_completion_tokens: Optional[int] = None,
        max_prompt_tokens: Optional[int] = None,
        response_format: Optional[Dict[str, Any]] = None,
    ) -> Run:
        self._ensure_client()
        return self._client.beta.threads.runs.create(
            thread_id=thread_id,
            assistant_id=assistant_id,
            instructions=instructions,
            additional_instructions=additional_instructions,
            tools=tools,
            temperature=temperature,
            top_p=top_p,
            stream=stream,
            max_completion_tokens=max_completion_tokens,
            max_prompt_tokens=max_prompt_tokens,
            response_format=response_format,
        )

    def run_thread(
        self,
        thread_id: str,
        assistant_id: str,
        poll_interval: float = 1.0,
        max_poll_time: float = 300.0,
        **run_kwargs: Any,
    ) -> str:
        run = self.create_run(thread_id=thread_id, assistant_id=assistant_id, **run_kwargs)
        start = time.time()
        while run.status in ("queued", "in_progress", "requires_action"):
            if time.time() - start > max_poll_time:
                raise TimeoutError(f"Run {run.id} did not complete within {max_poll_time}s")
            time.sleep(poll_interval)
            run = self._client.beta.threads.runs.retrieve(
                thread_id=thread_id, run_id=run.id
            )
        if run.status == "completed":
            messages = self._client.beta.threads.messages.list(thread_id=thread_id)
            return messages.data[0].content[0].text.value
        raise RuntimeError(f"Run failed with status: {run.status}")

    def add_message_to_thread(
        self,
        thread_id: str,
        content: str,
        role: str = "user",
        attachments: Optional[List[Dict[str, Any]]] = None,
        metadata: Optional[Dict[str, str]] = None,
    ) -> BetaMessage:
        self._ensure_client()
        return self._client.beta.threads.messages.create(
            thread_id=thread_id,
            role=role,
            content=content,
            attachments=attachments,
            metadata=metadata,
        )

    # --- Whisper / Audio ---

    def transcribe(
        self,
        audio_file_path: str,
        model: str = "whisper-1",
        language: Optional[str] = None,
        prompt: Optional[str] = None,
        response_format: str = "text",
        temperature: float = 0.0,
    ) -> str:
        self._ensure_client()
        with open(audio_file_path, "rb") as f:
            transcript = self._client.audio.transcriptions.create(
                file=f,
                model=model,
                language=language,
                prompt=prompt,
                response_format=response_format,
                temperature=temperature,
            )
        return transcript.text if hasattr(transcript, "text") else str(transcript)

    # --- Image Generation ---

    def generate_image(
        self,
        prompt: str,
        model: str = "dall-e-3",
        n: int = 1,
        size: str = "1024x1024",
        quality: str = "standard",
        style: str = "vivid",
    ) -> List[str]:
        self._ensure_client()
        response = self._client.images.generate(
            model=model,
            prompt=prompt,
            n=n,
            size=size,
            quality=quality,
            style=style,
        )
        return [img.url for img in response.data]

    # --- Moderation ---

    def moderate(
        self,
        input: Union[str, List[str]],
        model: str = "omni-moderation-latest",
    ) -> Dict[str, Any]:
        self._ensure_client()
        response = self._client.moderations.create(model=model, input=input)
        return response.model_dump()

    # --- Internal Helpers ---

    def _build_chat_params(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[ToolDefinition]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        top_p: float = 1.0,
        frequency_penalty: float = 0.0,
        presence_penalty: float = 0.0,
        stop: Optional[Union[str, List[str]]] = None,
        seed: Optional[int] = None,
        user: Optional[str] = None,
        stream: bool = False,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        api_messages = []

        is_o_series = self.model and self.model.startswith("o")
        if system:
            if is_o_series:
                api_messages.append({"role": "developer", "content": system})
            else:
                api_messages.append({"role": "system", "content": system})

        for msg in messages:
            api_messages.append(msg.to_dict())

        params: Dict[str, Any] = {
            "model": self.model,
            "messages": api_messages,
            "temperature": 1.0 if is_o_series else temperature,
            **kwargs,
        }

        if max_tokens is not None:
            if is_o_series:
                params["max_completion_tokens"] = max_tokens
            else:
                params["max_tokens"] = max_tokens

        if not is_o_series:
            params["top_p"] = top_p
            params["frequency_penalty"] = frequency_penalty
            params["presence_penalty"] = presence_penalty

        if stop is not None:
            params["stop"] = stop
        if seed is not None:
            params["seed"] = seed
        if user is not None:
            params["user"] = user

        if tools:
            params["tools"] = [
                {
                    "type": "function",
                    "function": {
                        "name": t.name,
                        "description": t.description,
                        "parameters": t.parameters,
                    },
                }
                for t in tools
            ]

        if response_format:
            params["response_format"] = response_format

        if stream:
            params["stream"] = stream

        return params

    def _parse_chat_response(self, response: ChatCompletion) -> CompletionResponse:
        choice = response.choices[0]
        msg = choice.message

        content = msg.content
        tool_calls = None
        if msg.tool_calls:
            tool_calls = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments,
                    },
                }
                for tc in msg.tool_calls
            ]

        usage = None
        if response.usage:
            info = self.model_info()
            usage = self._build_usage(
                input_tokens=response.usage.prompt_tokens,
                output_tokens=response.usage.completion_tokens,
                cost_per_1k_input=info.cost_per_1k_input,
                cost_per_1k_output=info.cost_per_1k_output,
            )

        return CompletionResponse(
            content=content,
            tool_calls=tool_calls,
            finish_reason=choice.finish_reason,
            usage=usage,
            model=response.model,
            provider="openai",
            raw_response=response,
        )

    def _parse_chunk(self, chunk: Any) -> ChunkEvent:
        delta = chunk.choices[0].delta if chunk.choices else ChoiceDelta()
        content = delta.content or ""
        finish_reason = chunk.choices[0].finish_reason if chunk.choices else None

        usage = None
        if hasattr(chunk, "usage") and chunk.usage:
            usage = CompletionUsage(
                prompt_tokens=chunk.usage.prompt_tokens or 0,
                completion_tokens=chunk.usage.completion_tokens or 0,
                total_tokens=chunk.usage.total_tokens or 0,
            )

        return ChunkEvent(delta=content, finish_reason=finish_reason, usage=usage)


class TokenCounter:
    @staticmethod
    def count_text(text: str, model: str = "gpt-4") -> int:
        if not text:
            return 0
        try:
            import tiktoken
            try:
                encoding = tiktoken.encoding_for_model(model)
            except KeyError:
                encoding = tiktoken.get_encoding("cl100k_base")
            return len(encoding.encode(text))
        except ImportError:
            return len(text) // 4

    @staticmethod
    def count_messages(messages: List[Message], model: str = "gpt-4") -> int:
        total = 0
        for msg in messages:
            if isinstance(msg.content, str) and msg.content:
                total += TokenCounter.count_text(msg.content, model)
            elif isinstance(msg.content, list):
                for part in msg.content:
                    if isinstance(part, dict) and part.get("type") == "text":
                        total += TokenCounter.count_text(part.get("content", ""), model)
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    total += TokenCounter.count_text(json.dumps(tc), model)
        return total
