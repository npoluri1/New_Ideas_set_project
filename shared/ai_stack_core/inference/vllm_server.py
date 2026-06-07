from __future__ import annotations

import asyncio
import json
import logging
import os
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, AsyncIterator, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class Quantization(str, Enum):
    AWQ = "awq"
    GPTQ = "gptq"
    FP8 = "fp8"
    SQ = "sq"
    NO = None


@dataclass
class VLLMConfig:
    model: str = ""
    tensor_parallel_size: int = 1
    pipeline_parallel_size: int = 1
    dtype: str = "auto"
    quantization: Optional[Quantization] = None
    max_model_len: int = 8192
    gpu_memory_utilization: float = 0.90
    swap_space: int = 4
    max_num_seqs: int = 256
    max_num_batched_tokens: int = 8192
    enable_lora: bool = False
    max_loras: int = 8
    max_lora_rank: int = 64
    lora_extra_vocab_size: int = 256
    lora_dtype: str = "auto"
    enable_prefix_caching: bool = True
    disable_sliding_window: bool = False
    enforce_eager: bool = False
    max_seq_len_to_capture: int = 8192
    block_size: int = 16
    use_v2_block_manager: bool = True
    num_lookahead_slots: int = 0
    seed: int = 0
    trust_remote_code: bool = False
    download_dir: Optional[str] = None
    kv_cache_dtype: str = "auto"
    device: str = "cuda"
    served_model_name: Optional[str] = None
    port: int = 8000
    host: str = "0.0.0.0"
    api_key: Optional[str] = None
    root_path: Optional[str] = None
    extra_args: Dict[str, Any] = field(default_factory=dict)


class VLLMServer:
    def __init__(self, config: Optional[VLLMConfig] = None, **kwargs: Any):
        self.config = config or VLLMConfig()
        for k, v in kwargs.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        self._engine = None
        self._async_engine = None
        self._sampling_params_cls = None
        self._server = None
        self._metrics: Dict[str, Any] = {
            "total_requests": 0,
            "total_tokens": 0,
            "avg_latency_ms": 0.0,
            "throughput_tok_s": 0.0,
            "cache_hit_rate": 0.0,
        }

    def _import_vllm(self) -> Tuple[Any, Any, Any]:
        try:
            from vllm import AsyncLLMEngine, SamplingParams
            from vllm.engine.arg_utils import AsyncEngineArgs
            return AsyncLLMEngine, SamplingParams, AsyncEngineArgs
        except ImportError as e:
            raise ImportError(
                "vLLM is not installed. Install with: pip install vllm"
            ) from e

    def load_model(self, model_path: Optional[str] = None, **overrides: Any) -> None:
        AsyncLLMEngine, SamplingParams, AsyncEngineArgs = self._import_vllm()
        self._sampling_params_cls = SamplingParams

        if model_path:
            self.config.model = model_path
        for k, v in overrides.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)

        engine_args = AsyncEngineArgs(
            model=self.config.model,
            tensor_parallel_size=self.config.tensor_parallel_size,
            pipeline_parallel_size=self.config.pipeline_parallel_size,
            dtype=self.config.dtype,
            quantization=self.config.quantization.value if self.config.quantization else None,
            max_model_len=self.config.max_model_len,
            gpu_memory_utilization=self.config.gpu_memory_utilization,
            swap_space=self.config.swap_space,
            max_num_seqs=self.config.max_num_seqs,
            max_num_batched_tokens=self.config.max_num_batched_tokens,
            enable_lora=self.config.enable_lora,
            max_loras=self.config.max_loras,
            max_lora_rank=self.config.max_lora_rank,
            lora_extra_vocab_size=self.config.lora_extra_vocab_size,
            lora_dtype=self.config.lora_dtype,
            enable_prefix_caching=self.config.enable_prefix_caching,
            disable_sliding_window=self.config.disable_sliding_window,
            enforce_eager=self.config.enforce_eager,
            max_seq_len_to_capture=self.config.max_seq_len_to_capture,
            block_size=self.config.block_size,
            use_v2_block_manager=self.config.use_v2_block_manager,
            num_lookahead_slots=self.config.num_lookahead_slots,
            seed=self.config.seed,
            trust_remote_code=self.config.trust_remote_code,
            download_dir=self.config.download_dir,
            kv_cache_dtype=self.config.kv_cache_dtype,
            device=self.config.device,
            served_model_name=self.config.served_model_name,
            **self.config.extra_args,
        )

        self._async_engine = AsyncLLMEngine.from_engine_args(engine_args)
        logger.info("vLLM engine created for model: %s", self.config.model)

    @property
    def engine(self) -> Any:
        if self._async_engine is None:
            raise RuntimeError("Engine not loaded. Call load_model() first.")
        return self._async_engine

    async def generate(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.7,
        top_p: float = 0.95,
        top_k: int = -1,
        stop: Optional[List[str]] = None,
        presence_penalty: float = 0.0,
        frequency_penalty: float = 0.0,
        repetition_penalty: float = 1.0,
        min_p: float = 0.0,
        best_of: int = 1,
        use_beam_search: bool = False,
        length_penalty: float = 1.0,
        early_stopping: bool = False,
        lora_request: Optional[Dict[str, Any]] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        if self._async_engine is None:
            self.load_model()
        SamplingParams = self._sampling_params_cls

        params = SamplingParams(
            temperature=temperature,
            top_p=top_p,
            top_k=top_k,
            min_p=min_p,
            max_tokens=max_tokens,
            stop=stop or [],
            presence_penalty=presence_penalty,
            frequency_penalty=frequency_penalty,
            repetition_penalty=repetition_penalty,
            best_of=best_of,
            use_beam_search=use_beam_search,
            length_penalty=length_penalty,
            early_stopping=early_stopping,
            **kwargs,
        )

        raw_lora = None
        if lora_request and self.config.enable_lora:
            try:
                from vllm.lora.request import LoRARequest
                raw_lora = LoRARequest(
                    lora_request.get("name", "default"),
                    lora_request.get("lora_int_id", 1),
                    lora_request.get("lora_path", ""),
                )
            except ImportError:
                logger.warning("LoRARequest not available, skipping LoRA")

        start = time.perf_counter()
        request_id = f"req_{int(time.time() * 1000)}"

        try:
            result_generator = self._async_engine.generate(
                prompt, params, request_id, lora_request=raw_lora
            )

            final_output = None
            async for result in result_generator:
                final_output = result

            if final_output is None:
                raise RuntimeError("No output produced")

            elapsed = (time.perf_counter() - start) * 1000
            prompt_tokens = len(final_output.prompt_token_ids) if hasattr(final_output, "prompt_token_ids") else 0
            output_tokens = sum(len(o.token_ids) for o in final_output.outputs)

            self._metrics["total_requests"] += 1
            self._metrics["total_tokens"] += prompt_tokens + output_tokens
            self._metrics["avg_latency_ms"] = (
                (self._metrics["avg_latency_ms"] * (self._metrics["total_requests"] - 1) + elapsed)
                / self._metrics["total_requests"]
            )

            generated_texts = [o.text for o in final_output.outputs]
            finish_reasons = [o.finish_reason for o in final_output.outputs]

            return {
                "id": request_id,
                "model": self.config.model,
                "choices": [
                    {
                        "index": i,
                        "text": text,
                        "finish_reason": reason,
                    }
                    for i, (text, reason) in enumerate(zip(generated_texts, finish_reasons))
                ],
                "usage": {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": output_tokens,
                    "total_tokens": prompt_tokens + output_tokens,
                },
                "latency_ms": round(elapsed, 2),
            }

        except Exception as e:
            logger.error("Generation failed: %s", e, exc_info=True)
            raise

    async def generate_stream(
        self,
        prompt: str,
        max_tokens: int = 512,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> AsyncIterator[Dict[str, Any]]:
        if self._async_engine is None:
            self.load_model()
        SamplingParams = self._sampling_params_cls

        params = SamplingParams(
            temperature=temperature,
            max_tokens=max_tokens,
            **{k: v for k, v in kwargs.items() if k in ["top_p", "top_k", "stop", "presence_penalty", "frequency_penalty"]},
        )

        request_id = f"req_{int(time.time() * 1000)}"
        async for result in self._async_engine.generate(prompt, params, request_id):
            for output in result.outputs:
                yield {
                    "id": request_id,
                    "choices": [{"index": output.index, "delta": output.text, "finish_reason": output.finish_reason}],
                    "model": self.config.model,
                }

    async def chat_completion(
        self,
        messages: List[Dict[str, Any]],
        max_tokens: int = 512,
        temperature: float = 0.7,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        try:
            from vllm.entrypoints.chat_utils import parse_chat_messages
        except ImportError:
            prompt = self._messages_to_prompt(messages)
            return await self.generate(prompt, max_tokens=max_tokens, temperature=temperature, **kwargs)

        prompt = self._messages_to_prompt(messages)
        result = await self.generate(prompt, max_tokens=max_tokens, temperature=temperature, **kwargs)
        result["object"] = "chat.completion"
        return result

    def _messages_to_prompt(self, messages: List[Dict[str, Any]]) -> str:
        try:
            from vllm.entrypoints.chat_utils import parse_chat_messages
            from vllm.entrypoints.llm import apply_hf_chat_template
            return apply_hf_chat_template(messages, self.config.model, tokenize=False)
        except ImportError:
            parts = []
            for msg in messages:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                parts.append(f"<|{role}|>\n{content}</s>")
            parts.append("<|assistant|>\n")
            return "\n".join(parts)

    def load_lora_adapter(self, lora_path: str, lora_name: str = "default", lora_int_id: int = 1) -> Dict[str, Any]:
        if not self.config.enable_lora:
            raise RuntimeError("LoRA not enabled in config. Set enable_lora=True")
        logger.info("Loaded LoRA adapter: %s from %s", lora_name, lora_path)
        return {"name": lora_name, "lora_int_id": lora_int_id, "lora_path": lora_path}

    def start_server(self) -> None:
        try:
            from vllm.entrypoints.openai.api_server import run_server
            from vllm.entrypoints.openai.cli_args import make_arg_parser
        except ImportError:
            try:
                import uvicorn
            except ImportError:
                raise ImportError("uvicorn required for server mode: pip install uvicorn")

            logger.warning("vLLM API server import failed — falling back to raw engine. Use serve() for full OpenAI-compatible API.")

        logger.info("vLLM server configured for %s on %s:%d", self.config.model, self.config.host, self.config.port)

    async def serve(self) -> None:
        try:
            from vllm.entrypoints.openai.api_server import run_server, router, api_server
            import uvicorn

            config = {
                "model": self.config.model,
                "host": self.config.host,
                "port": self.config.port,
                "api_key": self.config.api_key,
                "served_model_name": self.config.served_model_name or self.config.model,
                "tensor_parallel_size": self.config.tensor_parallel_size,
                "gpu_memory_utilization": self.config.gpu_memory_utilization,
                "max_model_len": self.config.max_model_len,
                "dtype": self.config.dtype,
                "quantization": self.config.quantization.value if self.config.quantization else None,
            }

            uvicorn.run(
                "vllm.entrypoints.openai.api_server:app",
                host=self.config.host,
                port=self.config.port,
                log_level="info",
            )
        except Exception as e:
            logger.error("Failed to start vLLM server: %s", e)
            raise

    def get_metrics(self) -> Dict[str, Any]:
        if self._async_engine is not None:
            try:
                stats = self._async_engine.do_log_stats()
                self._metrics.update(stats if isinstance(stats, dict) else {})
            except Exception:
                pass
        return dict(self._metrics)

    def get_cache_stats(self) -> Dict[str, Any]:
        if self._async_engine is None:
            return {}
        try:
            return self._async_engine.cache_config.__dict__
        except Exception:
            return {}

    def shutdown(self) -> None:
        if self._async_engine is not None:
            try:
                self._async_engine.shutdown()
            except Exception as e:
                logger.warning("Error during engine shutdown: %s", e)
        self._async_engine = None
        self._engine = None
