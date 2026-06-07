from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Dict, List, Optional, Union

logger = logging.getLogger(__name__)


@dataclass
class OllamaConfig:
    host: str = field(default_factory=lambda: os.getenv("OLLAMA_HOST", "http://localhost:11434"))
    timeout: int = 300
    default_model: str = field(default_factory=lambda: os.getenv("OLLAMA_DEFAULT_MODEL", "llama3.1"))
    keep_alive: str = "5m"
    max_retries: int = 3
    retry_delay: float = 1.0


class OllamaClient:
    def __init__(self, config: Optional[OllamaConfig] = None, **kwargs: Any):
        self.config = config or OllamaConfig()
        for k, v in kwargs.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        self._client = None
        self._async_client = None
        self._metrics: Dict[str, Any] = {
            "total_requests": 0,
            "total_tokens": 0,
            "avg_latency_ms": 0.0,
            "models_available": [],
        }

    def _import_ollama(self) -> Any:
        try:
            import ollama
            return ollama
        except ImportError as e:
            raise ImportError(
                "Ollama Python client is not installed. Install with: pip install ollama"
            ) from e

    @property
    def client(self) -> Any:
        if self._client is None:
            ollama = self._import_ollama()
            self._client = ollama.Client(host=self.config.host)
        return self._client

    @property
    def async_client(self) -> Any:
        if self._async_client is None:
            ollama = self._import_ollama()
            self._async_client = ollama.AsyncClient(host=self.config.host)
        return self._async_client

    def list_models(self) -> List[Dict[str, Any]]:
        try:
            response = self.client.list()
            models = []
            for model in getattr(response, "models", response if isinstance(response, list) else []):
                if hasattr(model, "model"):
                    models.append({
                        "name": model.model,
                        "size": getattr(model, "size", 0),
                        "modified_at": str(getattr(model, "modified_at", "")),
                        "digest": getattr(model, "digest", ""),
                    })
                elif isinstance(model, dict):
                    models.append(model)
            self._metrics["models_available"] = [m["name"] for m in models]
            return models
        except Exception as e:
            logger.error("Failed to list models: %s", e)
            return []

    def pull_model(self, model: str, insecure: bool = False, stream: bool = True) -> Dict[str, Any]:
        logger.info("Pulling model: %s", model)
        try:
            for progress in self.client.pull(model, insecure=insecure, stream=stream):
                if isinstance(progress, dict):
                    logger.debug("Pull progress: %s", progress.get("status", ""))
            return {"status": "success", "model": model}
        except Exception as e:
            logger.error("Failed to pull model %s: %s", model, e)
            return {"status": "error", "model": model, "error": str(e)}

    async def async_pull_model(self, model: str, insecure: bool = False) -> Dict[str, Any]:
        logger.info("Async pulling model: %s", model)
        try:
            async for progress in await self.async_client.pull(model, insecure=insecure, stream=True):
                if isinstance(progress, dict):
                    logger.debug("Pull progress: %s", progress.get("status", ""))
            return {"status": "success", "model": model}
        except Exception as e:
            logger.error("Failed to pull model %s: %s", model, e)
            return {"status": "error", "model": model, "error": str(e)}
    def create_model(self, name: str, modelfile: str, stream: bool = True) -> Dict[str, Any]:
        logger.info("Creating model: %s", name)
        try:
            self.client.create(model=name, modelfile=modelfile, stream=stream)
            return {"status": "success", "model": name}
        except Exception as e:
            logger.error("Failed to create model %s: %s", name, e)
            return {"status": "error", "model": name, "error": str(e)}

    async def async_create_model(self, name: str, modelfile: str) -> Dict[str, Any]:
        logger.info("Async creating model: %s", name)
        try:
            await self.async_client.create(model=name, modelfile=modelfile)
            return {"status": "success", "model": name}
        except Exception as e:
            logger.error("Failed to create model %s: %s", name, e)
            return {"status": "error", "model": name, "error": str(e)}

    def copy_model(self, source: str, destination: str) -> Dict[str, Any]:
        logger.info("Copying model %s -> %s", source, destination)
        try:
            self.client.copy(source=source, destination=destination)
            return {"status": "success", "source": source, "destination": destination}
        except Exception as e:
            logger.error("Failed to copy model: %s", e)
            return {"status": "error", "error": str(e)}

    def delete_model(self, model: str) -> Dict[str, Any]:
        logger.info("Deleting model: %s", model)
        try:
            self.client.delete(model=model)
            return {"status": "success", "model": model}
        except Exception as e:
            logger.error("Failed to delete model %s: %s", model, e)
            return {"status": "error", "model": model, "error": str(e)}

    def show_model(self, model: str) -> Dict[str, Any]:
        try:
            response = self.client.show(model=model)
            return {
                "modelfile": getattr(response, "modelfile", ""),
                "parameters": getattr(response, "parameters", ""),
                "template": getattr(response, "template", ""),
                "details": getattr(response, "details", {}),
            }
        except Exception as e:
            logger.error("Failed to show model %s: %s", model, e)
            return {"status": "error", "error": str(e)}

    def generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        system: Optional[str] = None,
        template: Optional[str] = None,
        context: Optional[List[int]] = None,
        options: Optional[Dict[str, Any]] = None,
        keep_alive: Optional[str] = None,
    ) -> Dict[str, Any]:
        model = model or self.config.default_model
        start = time.perf_counter()
        try:
            response = self.client.generate(
                model=model, prompt=prompt, system=system, template=template,
                context=context, options=options or {},
                keep_alive=keep_alive or self.config.keep_alive,
            )
            elapsed = (time.perf_counter() - start) * 1000
            self._metrics["total_requests"] += 1
            result = {
                "model": model,
                "response": getattr(response, "response", ""),
                "done": getattr(response, "done", True),
                "context": getattr(response, "context", []),
                "total_duration": getattr(response, "total_duration", 0),
                "prompt_eval_count": getattr(response, "prompt_eval_count", 0),
                "eval_count": getattr(response, "eval_count", 0),
                "latency_ms": round(elapsed, 2),
            }
            self._metrics["total_tokens"] += result.get("eval_count", 0)
            return result
        except Exception as e:
            logger.error("Generation failed: %s", e)
            return {"status": "error", "error": str(e), "model": model}

    async def async_generate(
        self,
        prompt: str,
        model: Optional[str] = None,
        system: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
        keep_alive: Optional[str] = None,
    ) -> Dict[str, Any]:
        model = model or self.config.default_model
        start = time.perf_counter()
        try:
            response = await self.async_client.generate(
                model=model, prompt=prompt, system=system,
                options=options or {},
                keep_alive=keep_alive or self.config.keep_alive,
            )
            elapsed = (time.perf_counter() - start) * 1000
            self._metrics["total_requests"] += 1
            result = {
                "model": model,
                "response": getattr(response, "response", ""),
                "done": getattr(response, "done", True),
                "context": getattr(response, "context", []),
                "total_duration": getattr(response, "total_duration", 0),
                "prompt_eval_count": getattr(response, "prompt_eval_count", 0),
                "eval_count": getattr(response, "eval_count", 0),
                "latency_ms": round(elapsed, 2),
            }
            self._metrics["total_tokens"] += result.get("eval_count", 0)
            return result
        except Exception as e:
            logger.error("Async generation failed: %s", e)
            return {"status": "error", "error": str(e), "model": model}

    async def generate_stream(
        self,
        prompt: str,
        model: Optional[str] = None,
        system: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        model = model or self.config.default_model
        try:
            async for chunk in await self.async_client.generate(
                model=model, prompt=prompt, system=system, options=options or {}, stream=True
            ):
                yield {
                    "model": model,
                    "response": getattr(chunk, "response", ""),
                    "done": getattr(chunk, "done", False),
                }
        except Exception as e:
            logger.error("Stream generation failed: %s", e)
            yield {"status": "error", "error": str(e), "model": model}

    def chat(
        self,
        messages: List[Dict[str, Any]],
        model: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        options: Optional[Dict[str, Any]] = None,
        stream: bool = False,
        keep_alive: Optional[str] = None,
    ) -> Dict[str, Any]:
        model = model or self.config.default_model
        start = time.perf_counter()
        try:
            response = self.client.chat(
                model=model, messages=messages, tools=tools,
                options=options or {}, stream=stream,
                keep_alive=keep_alive or self.config.keep_alive,
            )
            elapsed = (time.perf_counter() - start) * 1000
            self._metrics["total_requests"] += 1
            if stream:
                return {"model": model, "stream": response, "latency_ms": round(elapsed, 2)}
            result = {
                "model": model,
                "message": {
                    "role": getattr(response.message, "role", "assistant"),
                    "content": getattr(response.message, "content", ""),
                },
                "done": getattr(response, "done", True),
                "total_duration": getattr(response, "total_duration", 0),
                "prompt_eval_count": getattr(response, "prompt_eval_count", 0),
                "eval_count": getattr(response, "eval_count", 0),
                "latency_ms": round(elapsed, 2),
            }
            if hasattr(response.message, "tool_calls") and response.message.tool_calls:
                result["message"]["tool_calls"] = [
                    {"function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                    for tc in response.message.tool_calls
                ]
            self._metrics["total_tokens"] += result.get("eval_count", 0)
            return result
        except Exception as e:
            logger.error("Chat completion failed: %s", e)
            return {"status": "error", "error": str(e), "model": model}

    async def async_chat(
        self,
        messages: List[Dict[str, Any]],
        model: Optional[str] = None,
        tools: Optional[List[Dict[str, Any]]] = None,
        options: Optional[Dict[str, Any]] = None,
        keep_alive: Optional[str] = None,
    ) -> Dict[str, Any]:
        model = model or self.config.default_model
        start = time.perf_counter()
        try:
            response = await self.async_client.chat(
                model=model, messages=messages, tools=tools,
                options=options or {},
                keep_alive=keep_alive or self.config.keep_alive,
            )
            elapsed = (time.perf_counter() - start) * 1000
            self._metrics["total_requests"] += 1
            result = {
                "model": model,
                "message": {
                    "role": getattr(response.message, "role", "assistant"),
                    "content": getattr(response.message, "content", ""),
                },
                "done": getattr(response, "done", True),
                "total_duration": getattr(response, "total_duration", 0),
                "prompt_eval_count": getattr(response, "prompt_eval_count", 0),
                "eval_count": getattr(response, "eval_count", 0),
                "latency_ms": round(elapsed, 2),
            }
            if hasattr(response.message, "tool_calls") and response.message.tool_calls:
                result["message"]["tool_calls"] = [
                    {"function": {"name": tc.function.name, "arguments": tc.function.arguments}}
                    for tc in response.message.tool_calls
                ]
            self._metrics["total_tokens"] += result.get("eval_count", 0)
            return result
        except Exception as e:
            logger.error("Async chat failed: %s", e)
            return {"status": "error", "error": str(e), "model": model}

    async def async_chat_stream(
        self,
        messages: List[Dict[str, Any]],
        model: Optional[str] = None,
        options: Optional[Dict[str, Any]] = None,
    ) -> AsyncIterator[Dict[str, Any]]:
        model = model or self.config.default_model
        try:
            async for chunk in await self.async_client.chat(
                model=model, messages=messages, options=options or {}, stream=True
            ):
                yield {
                    "model": model,
                    "message": {
                        "role": getattr(chunk.message, "role", "assistant") if hasattr(chunk, "message") else "assistant",
                        "content": getattr(chunk.message, "content", "") if hasattr(chunk, "message") else getattr(chunk, "response", ""),
                    },
                    "done": getattr(chunk, "done", False),
                }
        except Exception as e:
            logger.error("Async chat stream failed: %s", e)
            yield {"status": "error", "error": str(e), "model": model}

    def generate_embeddings(
        self, input: Union[str, List[str]], model: Optional[str] = None, options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        model = model or self.config.default_model
        try:
            response = self.client.embeddings(model=model, prompt=input if isinstance(input, str) else input[0])
            return {
                "model": model,
                "embedding": getattr(response, "embedding", []),
            }
        except Exception as e:
            logger.error("Embedding generation failed: %s", e)
            return {"status": "error", "error": str(e), "model": model}

    async def async_generate_embeddings(
        self, input: Union[str, List[str]], model: Optional[str] = None, options: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        model = model or self.config.default_model
        try:
            response = await self.async_client.embeddings(model=model, prompt=input if isinstance(input, str) else input[0])
            return {
                "model": model,
                "embedding": getattr(response, "embedding", []),
            }
        except Exception as e:
            logger.error("Async embedding generation failed: %s", e)
            return {"status": "error", "error": str(e), "model": model}

    def create_modelfile(self, name: str, base_model: str, system_prompt: Optional[str] = None,
                         template: Optional[str] = None, parameters: Optional[Dict[str, Any]] = None,
                         license_text: Optional[str] = None) -> str:
        lines = [f"FROM {base_model}"]
        if system_prompt:
            lines.append(f'SYSTEM """{system_prompt}"""')
        if template:
            lines.append(f'TEMPLATE """{template}"""')
        if parameters:
            for k, v in parameters.items():
                if isinstance(v, bool):
                    lines.append(f"PARAMETER {k} {'true' if v else 'false'}")
                else:
                    lines.append(f"PARAMETER {k} {v}")
        if license_text:
            lines.append(f'LICENSE """{license_text}"""')
        modelfile = "\n".join(lines)
        logger.info("Created Modelfile for '%s' from base '%s'", name, base_model)
        return modelfile

    def get_metrics(self) -> Dict[str, Any]:
        return dict(self._metrics)

    def reset_metrics(self) -> None:
        self._metrics = {"total_requests": 0, "total_tokens": 0, "avg_latency_ms": 0.0, "models_available": []}

    def close(self) -> None:
        self._client = None
        self._async_client = None
