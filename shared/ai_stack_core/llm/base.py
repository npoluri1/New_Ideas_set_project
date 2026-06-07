import abc
import asyncio
import inspect
import json
import logging
import os
import time
import hashlib
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from enum import Enum
from typing import Any, AsyncIterator, Callable, Dict, List, Optional, Tuple, TypeVar, Union

logger = logging.getLogger(__name__)


class MessageRole(str, Enum):
    system = "system"
    user = "user"
    assistant = "assistant"
    tool = "tool"
    function = "function"


@dataclass
class Message:
    role: MessageRole
    content: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    tool_call_id: Optional[str] = None
    name: Optional[str] = None
    function_call: Optional[Dict[str, Any]] = None
    refusal: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        result: Dict[str, Any] = {"role": self.role.value}
        if self.content is not None:
            result["content"] = self.content
        if self.tool_calls:
            result["tool_calls"] = self.tool_calls
        if self.tool_call_id is not None:
            result["tool_call_id"] = self.tool_call_id
        if self.name is not None:
            result["name"] = self.name
        return result


@dataclass
class ToolDefinition:
    name: str
    description: str
    parameters: Dict[str, Any]


@dataclass
class CompletionUsage:
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    cost_usd: float = 0.0


@dataclass
class ModelInfo:
    model_name: str
    provider: str
    context_window: int
    max_output_tokens: int
    supports_vision: bool = False
    supports_tools: bool = False
    supports_streaming: bool = True
    supports_structured_output: bool = False
    cost_per_1k_input: float = 0.0
    cost_per_1k_output: float = 0.0


@dataclass
class CompletionResponse:
    content: Optional[str] = None
    tool_calls: Optional[List[Dict[str, Any]]] = None
    finish_reason: Optional[str] = None
    usage: Optional[CompletionUsage] = None
    model: Optional[str] = None
    provider: Optional[str] = None
    raw_response: Any = None


@dataclass
class ChunkEvent:
    delta: str
    finish_reason: Optional[str] = None
    usage: Optional[CompletionUsage] = None


@dataclass
class RateLimitConfig:
    requests_per_minute: int = 60
    tokens_per_minute: int = 90000
    max_retries: int = 5
    base_delay: float = 1.0
    max_delay: float = 60.0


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
            if msg.content:
                total += TokenCounter.count_text(msg.content, model)
            if msg.tool_calls:
                for tc in msg.tool_calls:
                    total += TokenCounter.count_text(json.dumps(tc), model)
        return total


class CostTracker:
    def __init__(self):
        self.total_cost: float = 0.0
        self.call_count: int = 0
        self.total_input_tokens: int = 0
        self.total_output_tokens: int = 0

    def add(self, input_tokens: int, output_tokens: int, cost_per_1k_input: float, cost_per_1k_output: float):
        cost = (input_tokens / 1000) * cost_per_1k_input + (output_tokens / 1000) * cost_per_1k_output
        self.total_cost += cost
        self.call_count += 1
        self.total_input_tokens += input_tokens
        self.total_output_tokens += output_tokens
        return cost

    def reset(self):
        self.total_cost = 0.0
        self.call_count = 0
        self.total_input_tokens = 0
        self.total_output_tokens = 0

    def summary(self) -> Dict[str, Any]:
        return {
            "total_cost_usd": round(self.total_cost, 6),
            "total_calls": self.call_count,
            "total_input_tokens": self.total_input_tokens,
            "total_output_tokens": self.total_output_tokens,
            "total_tokens": self.total_input_tokens + self.total_output_tokens,
        }


class RateLimiter:
    def __init__(self, config: RateLimitConfig):
        self.config = config
        self._request_times: List[float] = []
        self._tokens_used: List[Tuple[float, int]] = []
        self._lock = asyncio.Lock() if hasattr(asyncio, "Lock") else None

    def _clean_request_times(self, now: float):
        cutoff = now - 60.0
        self._request_times = [t for t in self._request_times if t > cutoff]
        self._tokens_used = [(t, c) for t, c in self._tokens_used if t > cutoff]

    def _get_sleep_time(self, now: float) -> float:
        self._clean_request_times(now)

        if len(self._request_times) >= self.config.requests_per_minute:
            return self._request_times[0] + 60.0 - now

        total_tokens = sum(c for _, c in self._tokens_used)
        if total_tokens >= self.config.tokens_per_minute:
            return self._tokens_used[0][0] + 60.0 - now

        return 0.0

    async def acquire(self, estimated_tokens: int = 0):
        if self._lock:
            async with self._lock:
                now = time.time()
                sleep_time = self._get_sleep_time(now)
                if sleep_time > 0:
                    logger.warning("Rate limit hit, sleeping %.2fs", sleep_time)
                    await asyncio.sleep(sleep_time)
                now = time.time()
                self._request_times.append(now)
                self._tokens_used.append((now, estimated_tokens))
        else:
            now = time.time()
            self._request_times.append(now)
            self._tokens_used.append((now, estimated_tokens))


def retry_with_exponential_backoff(
    max_retries: int = 5,
    base_delay: float = 1.0,
    max_delay: float = 60.0,
    retryable_exceptions: Optional[Tuple[type, ...]] = None,
):
    if retryable_exceptions is None:
        retryable_exceptions = (
            ConnectionError,
            TimeoutError,
            OSError,
        )

    def decorator(func: Callable) -> Callable:
        if inspect.iscoroutinefunction(func):

            async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
                last_exception = None
                for attempt in range(max_retries + 1):
                    try:
                        return await func(*args, **kwargs)
                    except retryable_exceptions as e:
                        last_exception = e
                        if attempt < max_retries:
                            delay = min(base_delay * (2 ** attempt), max_delay)
                            jitter = delay * 0.1 * (hash(str(time.time())) % 10 / 10)
                            total_delay = delay + jitter
                            logger.warning(
                                "Attempt %d/%d failed: %s. Retrying in %.2fs...",
                                attempt + 1, max_retries + 1, e, total_delay,
                            )
                            await asyncio.sleep(total_delay)
                        else:
                            logger.error("All %d retries exhausted: %s", max_retries, e)
                            raise
                raise last_exception  # type: ignore

            return async_wrapper

        def sync_wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return func(*args, **kwargs)
                except retryable_exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        delay = min(base_delay * (2 ** attempt), max_delay)
                        import random
                        jitter = delay * 0.1 * random.random()
                        total_delay = delay + jitter
                        logger.warning(
                            "Attempt %d/%d failed: %s. Retrying in %.2fs...",
                            attempt + 1, max_retries + 1, e, total_delay,
                        )
                        time.sleep(total_delay)
                    else:
                        logger.error("All %d retries exhausted: %s", max_retries, e)
                        raise
            raise last_exception  # type: ignore

        return sync_wrapper if not inspect.iscoroutinefunction(func) else async_wrapper

    return decorator


class LLMProvider(abc.ABC):
    def __init__(
        self,
        model: Optional[str] = None,
        api_key: Optional[str] = None,
        rate_limit_config: Optional[RateLimitConfig] = None,
    ):
        self.model = model or self._default_model()
        self.api_key = api_key or os.getenv(self._env_key_name())
        self.rate_limiter = RateLimiter(rate_limit_config or RateLimitConfig())
        self.cost_tracker = CostTracker()
        self._client = None
        self._async_client = None

    @abc.abstractmethod
    def _default_model(self) -> str:
        ...

    @abc.abstractmethod
    def _env_key_name(self) -> str:
        ...

    @property
    @abc.abstractmethod
    def provider_name(self) -> str:
        ...

    @abc.abstractmethod
    def model_info(self) -> ModelInfo:
        ...

    @abc.abstractmethod
    def chat_completion(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[ToolDefinition]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> CompletionResponse:
        ...

    @abc.abstractmethod
    def chat_completion_stream(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[ToolDefinition]] = None,
        **kwargs: Any,
    ) -> AsyncIterator[ChunkEvent]:
        ...

    @abc.abstractmethod
    async def chat_completion_async(
        self,
        messages: List[Message],
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
        tools: Optional[List[ToolDefinition]] = None,
        response_format: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> CompletionResponse:
        ...

    def count_tokens(self, text: str) -> int:
        return TokenCounter.count_text(text, self.model)

    def get_cost_summary(self) -> Dict[str, Any]:
        return self.cost_tracker.summary()

    def _build_usage(
        self,
        input_tokens: int,
        output_tokens: int,
        cost_per_1k_input: Optional[float] = None,
        cost_per_1k_output: Optional[float] = None,
    ) -> CompletionUsage:
        info = self.model_info()
        cpi = cost_per_1k_input if cost_per_1k_input is not None else info.cost_per_1k_input
        cpo = cost_per_1k_output if cost_per_1k_output is not None else info.cost_per_1k_output

        usage = CompletionUsage(
            prompt_tokens=input_tokens,
            completion_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
        )

        if cpi > 0 or cpo > 0:
            usage.cost_usd = self.cost_tracker.add(input_tokens, output_tokens, cpi, cpo)

        return usage

    def _messages_to_dicts(self, messages: List[Message]) -> List[Dict[str, Any]]:
        return [m.to_dict() for m in messages]

    def _ensure_client(self):
        if self._client is None:
            self._init_client()

    def _ensure_async_client(self):
        if self._async_client is None:
            self._init_async_client()

    def _init_client(self):
        raise NotImplementedError

    def _init_async_client(self):
        raise NotImplementedError
