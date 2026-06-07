from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, AsyncIterator, Dict, List, Optional, Union

logger = logging.getLogger(__name__)


@dataclass
class LLamaCppConfig:
    model_path: str = ""
    n_gpu_layers: int = 0
    n_ctx: int = 2048
    n_threads: int = os.cpu_count() or 4
    n_batch: int = 512
    n_ubatch: int = 512
    n_parallel: int = 1
    rope_freq_base: float = 0.0
    rope_freq_scale: float = 0.0
    mul_mat_q: bool = True
    f16_kv: bool = True
    use_mlock: bool = False
    use_mmap: bool = True
    vocab_only: bool = False
    seed: int = 0
    offload_kqv: bool = True
    flash_attn: bool = False
    split_mode: int = 0
    main_gpu: int = 0
    tensor_split: Optional[List[float]] = None
    lora_base: Optional[str] = None
    lora_path: Optional[str] = None
    chat_format: str = "llama-2"
    verbose: bool = False
    server_host: str = "127.0.0.1"
    server_port: int = 8080


class LLamaCppClient:
    def __init__(self, config: Optional[LLamaCppConfig] = None, **kwargs: Any):
        self.config = config or LLamaCppConfig()
        for k, v in kwargs.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        self._model = None
        self._server_process = None
        self._metrics: Dict[str, Any] = {
            "total_requests": 0,
            "total_tokens": 0,
            "avg_tokens_per_second": 0.0,
            "avg_latency_ms": 0.0,
        }

    def _import_llama_cpp(self):
        try:
            import llama_cpp
            from llama_cpp import Llama, LlamaGrammar
            return Llama, LlamaGrammar
        except ImportError as e:
            raise ImportError("llama-cpp-python is not installed. Install with: pip install llama-cpp-python") from e

    def load_model(self, model_path: Optional[str] = None, **overrides: Any) -> None:
        Llama, _ = self._import_llama_cpp()
        if model_path:
            self.config.model_path = model_path
        for k, v in overrides.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        if not self.config.model_path:
            raise ValueError("model_path must be specified")
        self._model = Llama(
            model_path=self.config.model_path, n_gpu_layers=self.config.n_gpu_layers,
            n_ctx=self.config.n_ctx, n_threads=self.config.n_threads,
            n_batch=self.config.n_batch, n_ubatch=self.config.n_ubatch,
            n_parallel=self.config.n_parallel,
            rope_freq_base=self.config.rope_freq_base or None,
            rope_freq_scale=self.config.rope_freq_scale or None,
            mul_mat_q=self.config.mul_mat_q, f16_kv=self.config.f16_kv,
            use_mlock=self.config.use_mlock, use_mmap=self.config.use_mmap,
            vocab_only=self.config.vocab_only, seed=self.config.seed,
            offload_kqv=self.config.offload_kqv, flash_attn=self.config.flash_attn,
            split_mode=self.config.split_mode, main_gpu=self.config.main_gpu,
            tensor_split=self.config.tensor_split, lora_base=self.config.lora_base,
            lora_path=self.config.lora_path, chat_format=self.config.chat_format,
            verbose=self.config.verbose,
        )
        logger.info("llama.cpp model loaded: %s (ctx=%d, layers=%d)",
                     self.config.model_path, self.config.n_ctx, self.config.n_gpu_layers)

    @property
    def model(self):
        if self._model is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        return self._model

    def tokenize(self, text: str, add_bos: bool = True, special: bool = False) -> List[int]:
        return self.model.tokenize(text.encode("utf-8"), add_bos=add_bos, special=special)

    def detokenize(self, tokens: List[int]) -> str:
        return self.model.detokenize(tokens).decode("utf-8", errors="replace")

    def token_count(self, text: str) -> int:
        return len(self.model.tokenize(text.encode("utf-8")))

    def completion(self, prompt: str, max_tokens: int = 256, temperature: float = 0.7,
                   top_p: float = 0.95, top_k: int = 40, min_p: float = 0.05,
                   repeat_penalty: float = 1.1, presence_penalty: float = 0.0,
                   frequency_penalty: float = 0.0, stop: Optional[List[str]] = None,
                   mirostat_mode: int = 0, mirostat_tau: float = 5.0, mirostat_eta: float = 0.1,
                   grammar: Optional[str] = None, seed: Optional[int] = None,
                   **kwargs: Any) -> Dict[str, Any]:
        _, LlamaGrammar = self._import_llama_cpp()
        start = time.perf_counter()
        grammar_obj = LlamaGrammar.from_string(grammar) if grammar else None
        try:
            response = self.model.create_completion(
                prompt=prompt, max_tokens=max_tokens, temperature=temperature,
                top_p=top_p, top_k=top_k, min_p=min_p, repeat_penalty=repeat_penalty,
                presence_penalty=presence_penalty, frequency_penalty=frequency_penalty,
                stop=stop or [], mirostat_mode=mirostat_mode, mirostat_tau=mirostat_tau,
                mirostat_eta=mirostat_eta, grammar=grammar_obj, seed=seed, **kwargs,
            )
            elapsed = (time.perf_counter() - start) * 1000
            self._metrics["total_requests"] += 1
            choice = response["choices"][0]
            return {
                "text": choice["text"],
                "finish_reason": choice.get("finish_reason", ""),
                "usage": response["usage"],
                "latency_ms": round(elapsed, 2),
            }
        except Exception as e:
            logger.error("Completion failed: %s", e, exc_info=True)
            raise

    def completion_stream(self, prompt: str, max_tokens: int = 256, temperature: float = 0.7,
                          grammar: Optional[str] = None, **kwargs: Any) -> Dict[str, Any]:
        _, LlamaGrammar = self._import_llama_cpp()
        grammar_obj = LlamaGrammar.from_string(grammar) if grammar else None
        try:
            stream = self.model.create_completion(
                prompt=prompt, max_tokens=max_tokens, temperature=temperature,
                grammar=grammar_obj, stream=True, **kwargs,
            )
            for chunk in stream:
                yield {
                    "text": chunk["choices"][0]["text"],
                    "finish_reason": chunk["choices"][0].get("finish_reason"),
                    "stop": chunk["choices"][0].get("stop", False),
                }
        except Exception as e:
            logger.error("Stream completion failed: %s", e)
            yield {"error": str(e)}

    def chat_completion(self, messages: List[Dict[str, Any]], max_tokens: int = 256,
                        temperature: float = 0.7, grammar: Optional[str] = None,
                        **kwargs: Any) -> Dict[str, Any]:
        _, LlamaGrammar = self._import_llama_cpp()
        grammar_obj = LlamaGrammar.from_string(grammar) if grammar else None
        start = time.perf_counter()
        try:
            response = self.model.create_chat_completion(
                messages=messages, max_tokens=max_tokens, temperature=temperature,
                grammar=grammar_obj, **kwargs,
            )
            elapsed = (time.perf_counter() - start) * 1000
            self._metrics["total_requests"] += 1
            choice = response["choices"][0]
            return {
                "message": choice["message"],
                "finish_reason": choice.get("finish_reason"),
                "usage": response.get("usage", {}),
                "latency_ms": round(elapsed, 2),
            }
        except Exception as e:
            logger.error("Chat completion failed: %s", e, exc_info=True)
            raise

    def chat_completion_stream(self, messages: List[Dict[str, Any]], max_tokens: int = 256,
                               temperature: float = 0.7, **kwargs: Any) -> Dict[str, Any]:
        try:
            stream = self.model.create_chat_completion(
                messages=messages, max_tokens=max_tokens, temperature=temperature,
                stream=True, **kwargs,
            )
            for chunk in stream:
                delta = chunk["choices"][0].get("delta", {})
                yield {
                    "delta": delta,
                    "finish_reason": chunk["choices"][0].get("finish_reason"),
                }
        except Exception as e:
            logger.error("Chat stream failed: %s", e)
            yield {"error": str(e)}

    def create_embedding(self, text: str) -> Dict[str, Any]:
        try:
            response = self.model.create_embedding(text)
            return {"embedding": response["data"][0]["embedding"], "usage": response.get("usage", {})}
        except Exception as e:
            logger.error("Embedding failed: %s", e)
            raise

    def batch_completion(self, prompts: List[str], max_tokens: int = 256, **kwargs: Any) -> List[Dict[str, Any]]:
        results = []
        for prompt in prompts:
            try:
                results.append(self.completion(prompt, max_tokens=max_tokens, **kwargs))
            except Exception as e:
                results.append({"error": str(e), "prompt": prompt})
        return results

    def get_kv_cache_info(self) -> Dict[str, Any]:
        return {"n_ctx": self.config.n_ctx, "n_parallel": self.config.n_parallel}

    def reset(self) -> None:
        try:
            self.model.reset()
            logger.info("KV cache reset")
        except Exception as e:
            logger.error("Failed to reset KV cache: %s", e)

    def save_state(self, path: str) -> None:
        try:
            state = self.model.save_state()
            with open(path, "wb") as f:
                f.write(state)
            logger.info("State saved to %s", path)
        except Exception as e:
            logger.error("Failed to save state: %s", e)
            raise

    def load_state(self, path: str) -> None:
        try:
            with open(path, "rb") as f:
                state = f.read()
            self.model.load_state(state)
            logger.info("State loaded from %s", path)
        except Exception as e:
            logger.error("Failed to load state: %s", e)
            raise

    def start_server(self) -> None:
        try:
            import subprocess
            import sys
            cmd = [sys.executable, "-m", "llama_cpp.server",
                   "--model", self.config.model_path,
                   "--host", self.config.server_host,
                   "--port", str(self.config.server_port),
                   "--n_ctx", str(self.config.n_ctx)]
            if self.config.n_gpu_layers > 0:
                cmd.extend(["--n_gpu_layers", str(self.config.n_gpu_layers)])
            self._server_process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
            logger.info("llama.cpp server started on %s:%d", self.config.server_host, self.config.server_port)
        except Exception as e:
            logger.error("Failed to start server: %s", e)
            raise

    def stop_server(self) -> None:
        if self._server_process:
            self._server_process.terminate()
            self._server_process = None
            logger.info("llama.cpp server stopped")

    def get_metrics(self) -> Dict[str, Any]:
        return dict(self._metrics)

    def close(self) -> None:
        self.stop_server()
        self._model = None
