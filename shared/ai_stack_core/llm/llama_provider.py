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
    import httpx
    _HAS_HTTPX = True
except ImportError:
    _HAS_HTTPX = False

try:
    import huggingface_hub
    from huggingface_hub import HfApi, hf_hub_download
    _HAS_HF = True
except ImportError:
    _HAS_HF = False
    logger.warning("huggingface_hub not installed. Install with: pip install huggingface_hub")

MODEL_INFO_MAP: Dict[str, ModelInfo] = {
    "llama-3.1-405b": ModelInfo(
        model_name="llama-3.1-405b", provider="llama",
        context_window=131072, max_output_tokens=8192,
        supports_vision=False, supports_tools=True,
        cost_per_1k_input=0.0, cost_per_1k_output=0.0,
    ),
    "llama-3.1-70b": ModelInfo(
        model_name="llama-3.1-70b", provider="llama",
        context_window=131072, max_output_tokens=8192,
        supports_vision=False, supports_tools=True,
        cost_per_1k_input=0.0, cost_per_1k_output=0.0,
    ),
    "llama-3.1-8b": ModelInfo(
        model_name="llama-3.1-8b", provider="llama",
        context_window=131072, max_output_tokens=8192,
        supports_vision=False, supports_tools=True,
        cost_per_1k_input=0.0, cost_per_1k_output=0.0,
    ),
    "llama-3.2-vision-11b": ModelInfo(
        model_name="llama-3.2-vision-11b", provider="llama",
        context_window=131072, max_output_tokens=4096,
        supports_vision=True, supports_tools=False,
        cost_per_1k_input=0.0, cost_per_1k_output=0.0,
    ),
    "llama-3.2-vision-90b": ModelInfo(
        model_name="llama-3.2-vision-90b", provider="llama",
        context_window=131072, max_output_tokens=4096,
        supports_vision=True, supports_tools=False,
        cost_per_1k_input=0.0, cost_per_1k_output=0.0,
    ),
}

class LlamaProvider(LLMProvider):
    def __init__(self, model=None, api_key=None, base_url=None,
                 endpoint_type="openai-compat", rate_limit_config=None,
                 default_headers=None, timeout=120.0):
        self.base_url = base_url or os.getenv("LLAMA_BASE_URL", "http://localhost:11434/v1")
        self.endpoint_type = endpoint_type
        self.default_headers = default_headers or {}
        self.timeout = timeout
        super().__init__(model=model, api_key=api_key, rate_limit_config=rate_limit_config)

    def _default_model(self) -> str:
        return "llama-3.1-8b"

    def _env_key_name(self) -> str:
        return "LLAMA_API_KEY"

    @property
    def provider_name(self) -> str:
        return "llama"

    def model_info(self) -> ModelInfo:
        if self.model in MODEL_INFO_MAP:
            return MODEL_INFO_MAP[self.model]
        for key in sorted(MODEL_INFO_MAP.keys(), reverse=True):
            if self.model and key in self.model:
                return MODEL_INFO_MAP[key]
        return ModelInfo(
            model_name=self.model or "unknown", provider="llama",
            context_window=4096, max_output_tokens=2048,
            supports_vision=False, supports_tools=False,
        )

    def _init_client(self):
        self._client = httpx.Client(base_url=self.base_url, timeout=self.timeout,
                                     headers={"Content-Type": "application/json", **self.default_headers})

    def _init_async_client(self):
        self._async_client = httpx.AsyncClient(base_url=self.base_url, timeout=self.timeout,
                                                headers={"Content-Type": "application/json", **self.default_headers})

    def _build_url(self, path: str) -> str:
        return f"{self.base_url.rstrip('/')}/{path.lstrip('/')}"

    def _ensure_auth_header(self, headers: dict):
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

    def chat_completion(self, messages, system=None, temperature=0.7, max_tokens=None,
                         tools=None, response_format=None, top_p=0.95, frequency_penalty=0.0,
                         presence_penalty=0.0, stop=None, seed=None, **kw):
        self._ensure_client()
        payload = self._build_payload(messages=messages, system=system, temperature=temperature,
            max_tokens=max_tokens, tools=tools, response_format=response_format, top_p=top_p,
            frequency_penalty=frequency_penalty, presence_penalty=presence_penalty, stop=stop, seed=seed, **kw)
        headers = {}
        self._ensure_auth_header(headers)
        resp = self._client.post("/chat/completions", json=payload, headers=headers)
        resp.raise_for_status()
        return self._parse_response(resp.json())

    async def chat_completion_async(self, messages, system=None, temperature=0.7, max_tokens=None,
                                     tools=None, response_format=None, top_p=0.95, frequency_penalty=0.0,
                                     presence_penalty=0.0, stop=None, seed=None, **kw):
        self._ensure_async_client()
        payload = self._build_payload(messages=messages, system=system, temperature=temperature,
            max_tokens=max_tokens, tools=tools, response_format=response_format, top_p=top_p,
            frequency_penalty=frequency_penalty, presence_penalty=presence_penalty, stop=stop, seed=seed, **kw)
        headers = {}
        self._ensure_auth_header(headers)
        await self.rate_limiter.acquire(2000)
        resp = await self._async_client.post("/chat/completions", json=payload, headers=headers)
        resp.raise_for_status()
        return self._parse_response(resp.json())

    async def chat_completion_stream(self, messages, system=None, temperature=0.7, max_tokens=None,
                                      tools=None, top_p=0.95, frequency_penalty=0.0,
                                      presence_penalty=0.0, stop=None, seed=None, **kw):
        self._ensure_async_client()
        payload = self._build_payload(messages=messages, system=system, temperature=temperature,
            max_tokens=max_tokens, tools=tools, top_p=top_p, frequency_penalty=frequency_penalty,
            presence_penalty=presence_penalty, stop=stop, seed=seed, stream=True, **kw)
        headers = {}
        self._ensure_auth_header(headers)
        await self.rate_limiter.acquire(2000)
        async with self._async_client.stream("POST", "/chat/completions", json=payload, headers=headers) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line or not line.startswith("data: "):
                    continue
                data_str = line[6:].strip()
                if data_str == "[DONE]":
                    continue
                try:
                    chunk_data = json.loads(data_str)
                    yield self._parse_stream_chunk(chunk_data)
                except json.JSONDecodeError:
                    continue

    def _build_payload(self, messages, system=None, temperature=0.7, max_tokens=None,
                       tools=None, response_format=None, top_p=0.95, frequency_penalty=0.0,
                       presence_penalty=0.0, stop=None, seed=None, stream=False, **kw):
        api_messages = []
        if system:
            api_messages.append({"role": "system", "content": system})
        for msg in messages:
            api_messages.append(msg.to_dict())
        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": api_messages,
            "temperature": temperature,
            "top_p": top_p,
            "stream": stream,
            **kw,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if frequency_penalty:
            payload["frequency_penalty"] = frequency_penalty
        if presence_penalty:
            payload["presence_penalty"] = presence_penalty
        if stop is not None:
            payload["stop"] = stop if isinstance(stop, list) else [stop]
        if seed is not None:
            payload["seed"] = seed
        if tools:
            payload["tools"] = [{"type": "function", "function": {"name": t.name, "description": t.description, "parameters": t.parameters}} for t in tools]
        if response_format:
            payload["response_format"] = response_format
        return payload

    def _parse_response(self, data):
        choice = data["choices"][0]
        msg = choice.get("message", {})
        content = msg.get("content")
        tool_calls = None
        if msg.get("tool_calls"):
            tool_calls = [{"id": tc["id"], "type": "function",
                           "function": {"name": tc["function"]["name"], "arguments": tc["function"]["arguments"]}}
                          for tc in msg["tool_calls"]]
        usage = None
        if "usage" in data and data["usage"]:
            u = data["usage"]
            usage = self._build_usage(u.get("prompt_tokens", 0), u.get("completion_tokens", 0), 0, 0)
        return CompletionResponse(content=content, tool_calls=tool_calls,
            finish_reason=choice.get("finish_reason"), usage=usage,
            model=data.get("model", self.model), provider="llama", raw_response=data)

    def _parse_stream_chunk(self, chunk_data):
        delta = ""
        finish_reason = None
        choices = chunk_data.get("choices", [])
        if choices:
            delta_data = choices[0].get("delta", {})
            delta = delta_data.get("content", "")
            finish_reason = choices[0].get("finish_reason")
        return ChunkEvent(delta=delta, finish_reason=finish_reason)

    def list_models(self) -> List[str]:
        self._ensure_client()
        headers = {}
        self._ensure_auth_header(headers)
        resp = self._client.get("/models", headers=headers)
        resp.raise_for_status()
        return [m["id"] for m in resp.json().get("data", [])]

    def pull_model_from_hf(self, repo_id: str, filename: str = None, local_dir: str = None):
        if not _HAS_HF:
            raise ImportError("huggingface_hub required: pip install huggingface_hub")
        api = HfApi()
        return hf_hub_download(repo_id=repo_id, filename=filename or "config.json", local_dir=local_dir)

    def health_check(self) -> bool:
        try:
            self._ensure_client()
            headers = {}
            self._ensure_auth_header(headers)
            resp = self._client.get("/health", headers=headers)
            return resp.status_code == 200
        except Exception:
            return False
