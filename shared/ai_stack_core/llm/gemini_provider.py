import base64, json, logging, os
from typing import Any, AsyncIterator, Dict, List, Optional, Union

from .base import (
    ChunkEvent, CompletionResponse, CompletionUsage, LLMProvider,
    Message, MessageRole, ModelInfo, RateLimitConfig, ToolDefinition,
    retry_with_exponential_backoff,
)

logger = logging.getLogger(__name__)

try:
    from google import genai
    from google.genai import types as genai_types
    from google.genai.types import (
        Content, Part, FunctionDeclaration, GenerateContentResponse,
        Schema, Tool as GeminiTool, GoogleSearch as GeminiGoogleSearch,
    )
    _HAS_GEMINI = True
except ImportError:
    _HAS_GEMINI = False
    logger.warning("google-genai SDK not installed. Install with: pip install google-genai")

MODEL_INFO_MAP: Dict[str, ModelInfo] = {
    "gemini-2.5-pro-exp-03-25": ModelInfo(
        model_name="gemini-2.5-pro-exp-03-25", provider="google",
        context_window=1048576, max_output_tokens=65536,
        supports_vision=True, supports_tools=True,
        cost_per_1k_input=1.25, cost_per_1k_output=10.00,
    ),
    "gemini-2.5-flash-preview-04-17": ModelInfo(
        model_name="gemini-2.5-flash-preview-04-17", provider="google",
        context_window=1048576, max_output_tokens=65536,
        supports_vision=True, supports_tools=True,
        cost_per_1k_input=0.15, cost_per_1k_output=0.60,
    ),
    "gemini-2.0-flash": ModelInfo(
        model_name="gemini-2.0-flash", provider="google",
        context_window=1048576, max_output_tokens=8192,
        supports_vision=True, supports_tools=True,
        cost_per_1k_input=0.10, cost_per_1k_output=0.40,
    ),
    "gemini-2.0-flash-lite": ModelInfo(
        model_name="gemini-2.0-flash-lite", provider="google",
        context_window=1048576, max_output_tokens=8192,
        supports_vision=True, supports_tools=False,
        cost_per_1k_input=0.075, cost_per_1k_output=0.30,
    ),
}

class GeminiProvider(LLMProvider):
    def __init__(self, model=None, api_key=None, project=None, location=None, rate_limit_config=None):
        self.project = project
        self.location = location
        super().__init__(model=model, api_key=api_key, rate_limit_config=rate_limit_config)
        if not _HAS_GEMINI:
            raise ImportError("google-genai package is required. Install with: pip install google-genai")

    def _default_model(self) -> str:
        return "gemini-2.0-flash"

    def _env_key_name(self) -> str:
        return "GEMINI_API_KEY"

    @property
    def provider_name(self) -> str:
        return "google"

    def model_info(self) -> ModelInfo:
        if self.model in MODEL_INFO_MAP:
            return MODEL_INFO_MAP[self.model]
        for key in sorted(MODEL_INFO_MAP.keys(), reverse=True):
            if self.model and self.model.startswith(key.split("-")[0]):
                return MODEL_INFO_MAP[key]
        return MODEL_INFO_MAP["gemini-2.0-flash"]

    def _init_client(self):
        kw: Dict[str, Any] = {"api_key": self.api_key}
        if self.project: kw["project"] = self.project
        if self.location: kw["location"] = self.location
        self._client = genai.Client(**kw)

    def _init_async_client(self):
        kw: Dict[str, Any] = {"api_key": self.api_key}
        if self.project: kw["project"] = self.project
        if self.location: kw["location"] = self.location
        self._async_client = genai.aio.Client(**kw)

    def _build_generation_config(self, system=None, temperature=0.7, max_tokens=None,
                                  tools=None, response_format=None, top_p=0.95, top_k=None,
                                  stop=None, candidate_count=1, seed=None, enable_grounding=False, **kw):
        config_kw: Dict[str, Any] = {"temperature": temperature, "top_p": top_p, "candidate_count": candidate_count, **kw}
        if max_tokens is not None: config_kw["max_output_tokens"] = max_tokens
        if top_k is not None: config_kw["top_k"] = top_k
        if stop is not None: config_kw["stop_sequences"] = stop
        if seed is not None: config_kw["seed"] = seed
        if system: config_kw["system_instruction"] = system
        if tools:
            gemini_tools = []
            for t in tools:
                params_schema = t.parameters
                if isinstance(params_schema, dict):
                    params_schema = Schema.model_validate(params_schema)
                fd = FunctionDeclaration(name=t.name, description=t.description, parameters=params_schema)
                gemini_tools.append(GeminiTool(function_declarations=[fd]))
            config_kw["tools"] = gemini_tools
        if enable_grounding:
            gs = GeminiGoogleSearch()
            existing = config_kw.get("tools", [])
            existing.append(GeminiTool(google_search=gs))
            config_kw["tools"] = existing
        if response_format:
            config_kw.setdefault("response_mime_type", "application/json")
        return genai_types.GenerateContentConfig(**config_kw)

    def _messages_to_contents(self, messages):
        contents = []
        for msg in messages:
            if msg.role == MessageRole.system: continue
            role = "model" if msg.role in (MessageRole.assistant,) else "user"
            parts = []
            if msg.content:
                if isinstance(msg.content, str):
                    parts.append(Part.from_text(text=msg.content))
                elif isinstance(msg.content, list):
                    for pd in msg.content:
                        if isinstance(pd, dict):
                            if pd.get("type") == "text":
                                parts.append(Part.from_text(text=pd.get("text", "")))
                            elif pd.get("type") == "image_url":
                                url = pd.get("image_url", {}).get("url", "")
                                if url.startswith("data:"):
                                    import re
                                    m = re.match(r"data:([^;]+);base64,(.+)", url)
                                    if m:
                                        parts.append(Part.from_bytes(data=base64.b64decode(m.group(2)), mime_type=m.group(1)))
                                else:
                                    parts.append(Part.from_bytes(data=self._fetch_image_data(url), mime_type="image/png"))
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    fn = tc.get("function", {})
                    try: args = json.loads(fn.get("arguments", "{}"))
                    except: args = {}
                    parts.append(Part.from_dict({"function_call": {"name": fn.get("name", ""), "args": args}}))
            if msg.role == MessageRole.tool:
                parts.append(Part.from_function_response(name=msg.name or "unknown", response={"response": msg.content or ""}))
            if not parts: continue
            contents.append(Content(role=role, parts=parts))
        return contents

    def _parse_response(self, response):
        if not response.candidates:
            return CompletionResponse(content=None, finish_reason="error", provider="google", model=self.model)
        candidate = response.candidates[0]
        content = None
        tool_calls = None
        for part in candidate.content.parts:
            if part.text: content = (content or "") + part.text
            if part.function_call:
                tc = tool_calls = tool_calls or []
                tc.append({"id": part.function_call.name, "type": "function",
                           "function": {"name": part.function_call.name,
                                        "arguments": json.dumps(part.function_call.args if hasattr(part.function_call, "args") else {})}})
        usage = None
        if hasattr(response, "usage_metadata") and response.usage_metadata:
            um = response.usage_metadata
            info = self.model_info()
            usage = self._build_usage(um.prompt_token_count or 0, um.candidates_token_count or 0, info.cost_per_1k_input, info.cost_per_1k_output)
        finish_reason = str(candidate.finish_reason) if candidate.finish_reason else None
        return CompletionResponse(content=content, tool_calls=tool_calls, finish_reason=finish_reason, usage=usage, model=self.model, provider="google", raw_response=response)

    def _parse_stream_chunk(self, chunk):
        delta = ""
        finish_reason = None
        if chunk.candidates:
            candidate = chunk.candidates[0]
            if candidate.content and candidate.content.parts:
                for part in candidate.content.parts:
                    if part.text: delta += part.text
            finish_reason = str(candidate.finish_reason) if candidate.finish_reason else None
        usage = None
        if hasattr(chunk, "usage_metadata") and chunk.usage_metadata:
            um = chunk.usage_metadata
            info = self.model_info()
            usage = self._build_usage(um.prompt_token_count or 0, um.candidates_token_count or 0, info.cost_per_1k_input, info.cost_per_1k_output)
        return ChunkEvent(delta=delta, finish_reason=finish_reason, usage=usage)

    def _fetch_image_data(self, url):
        if url.startswith(("http://", "https://")):
            import requests
            r = requests.get(url, timeout=30); r.raise_for_status(); return r.content
        with open(url, "rb") as f: return f.read()

    def chat_completion(self, messages, system=None, temperature=0.7, max_tokens=None, tools=None,
                         response_format=None, top_p=0.95, top_k=None, stop=None, candidate_count=1,
                         seed=None, enable_grounding=False, **kw):
        self._ensure_client()
        params = self._build_generation_config(system=system, temperature=temperature, max_tokens=max_tokens,
            tools=tools, response_format=response_format, top_p=top_p, top_k=top_k, stop=stop,
            candidate_count=candidate_count, seed=seed, enable_grounding=enable_grounding, **kw)
        return self._parse_response(self._client.models.generate_content(model=self.model, contents=self._messages_to_contents(messages), config=params))

    async def chat_completion_async(self, messages, system=None, temperature=0.7, max_tokens=None, tools=None,
                                     response_format=None, top_p=0.95, top_k=None, stop=None,
                                     candidate_count=1, seed=None, enable_grounding=False, **kw):
        self._ensure_async_client()
        params = self._build_generation_config(system=system, temperature=temperature, max_tokens=max_tokens,
            tools=tools, response_format=response_format, top_p=top_p, top_k=top_k, stop=stop,
            candidate_count=candidate_count, seed=seed, enable_grounding=enable_grounding, **kw)
        await self.rate_limiter.acquire(2000)
        return self._parse_response(await self._async_client.models.generate_content(model=self.model, contents=self._messages_to_contents(messages), config=params))

    async def chat_completion_stream(self, messages, system=None, temperature=0.7, max_tokens=None, tools=None,
                                      top_p=0.95, top_k=None, stop=None, enable_grounding=False, **kw):
        self._ensure_async_client()
        params = self._build_generation_config(system=system, temperature=temperature, max_tokens=max_tokens,
            tools=tools, top_p=top_p, top_k=top_k, stop=stop, enable_grounding=enable_grounding, **kw)
        await self.rate_limiter.acquire(2000)
        async for chunk in self._async_client.models.generate_content_stream(model=self.model, contents=self._messages_to_contents(messages), config=params):
            yield self._parse_stream_chunk(chunk)

    def create_embeddings(self, input, model=None, task_type="retrieval_document"):
        self._ensure_client()
        inputs = input if isinstance(input, list) else [input]
        result = self._client.models.embed_content(model=model or self.model, contents=inputs, config=genai_types.EmbedContentConfig(task_type=task_type))
        return [e.values for e in result.embeddings]

    def chat_with_image(self, messages, image_url, system=None, temperature=0.7, max_tokens=None):
        return self._chat_with_bytes(messages, self._fetch_image_data(image_url), system=system, temperature=temperature, max_tokens=max_tokens)

    def chat_with_image_base64(self, messages, image_data, mime_type="image/png", system=None, temperature=0.7, max_tokens=None):
        return self._chat_with_bytes(messages, image_data, mime_type=mime_type, system=system, temperature=temperature, max_tokens=max_tokens)

    def _chat_with_bytes(self, messages, image_data, mime_type="image/png", system=None, temperature=0.7, max_tokens=None):
        params = self._build_generation_config(system=system, temperature=temperature, max_tokens=max_tokens)
        text = messages[-1].content if messages else ""
        parts = [Part.from_bytes(data=image_data, mime_type=mime_type), Part.from_text(text=text or "")]
        return self._parse_response(self._client.models.generate_content(model=self.model, contents=[Content(role="user", parts=parts)], config=params))
