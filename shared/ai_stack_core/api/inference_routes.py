from __future__ import annotations

import logging
import time

from fastapi import APIRouter, HTTPException

from .models import (
    InferenceResponse,
    LlamaCppCompleteRequest,
    OllamaChatRequest,
    OllamaGenerateRequest,
    ONNXRuntimeInferRequest,
    TensorRTInferRequest,
    VLLMCompleteRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/inference", tags=["inference"])


@router.post("/vllm/complete", response_model=InferenceResponse)
async def vllm_complete(req: VLLMCompleteRequest):
    start = time.perf_counter()
    try:
        from ..inference.vllm_server import VLLMServer, VLLMConfig
        config = VLLMConfig(model=req.model)
        server = VLLMServer(config)
        result = server.generate(
            prompt=req.prompt, max_tokens=req.max_tokens,
            temperature=req.temperature, top_p=req.top_p,
            top_k=req.top_k, stop=req.stop,
        )
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(
            engine="vllm", action="complete", success=True,
            result={"text": result.get("text", str(result)) if isinstance(result, dict) else str(result)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(engine="vllm", action="complete", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/ollama/chat", response_model=InferenceResponse)
async def ollama_chat(req: OllamaChatRequest):
    start = time.perf_counter()
    try:
        from ..inference.ollama_client import OllamaClient
        client = OllamaClient()
        messages = [{"role": m.role, "content": m.content or ""} for m in req.messages]
        response = client.chat(model=req.model, messages=messages, stream=req.stream)
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(
            engine="ollama", action="chat", success=True,
            result={"response": response.get("message", {}).get("content", str(response)) if isinstance(response, dict) else str(response)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(engine="ollama", action="chat", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/ollama/generate", response_model=InferenceResponse)
async def ollama_generate(req: OllamaGenerateRequest):
    start = time.perf_counter()
    try:
        from ..inference.ollama_client import OllamaClient
        client = OllamaClient()
        response = client.generate(
            model=req.model, prompt=req.prompt, system=req.system,
            temperature=req.temperature, stream=req.stream, options=req.options,
        )
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(
            engine="ollama", action="generate", success=True,
            result={"response": response.get("response", str(response)) if isinstance(response, dict) else str(response)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(engine="ollama", action="generate", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/llamacpp/complete", response_model=InferenceResponse)
async def llamacpp_complete(req: LlamaCppCompleteRequest):
    start = time.perf_counter()
    try:
        from ..inference.llamacpp_client import LLamaCppClient
        client = LLamaCppClient()
        response = client.complete(
            prompt=req.prompt, max_tokens=req.max_tokens,
            temperature=req.temperature, top_p=req.top_p,
            stop=req.stop, stream=req.stream,
        )
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(
            engine="llamacpp", action="complete", success=True,
            result={"text": response.get("text", str(response)) if isinstance(response, dict) else str(response)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(engine="llamacpp", action="complete", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/onnxruntime/infer", response_model=InferenceResponse)
async def onnxruntime_infer(req: ONNXRuntimeInferRequest):
    start = time.perf_counter()
    try:
        from ..inference.onnx_runtime import ONNXRuntimeEngine, ONNXConfig
        import numpy as np
        config = ONNXConfig(model_path=req.model_path)
        engine = ONNXRuntimeEngine(config)
        engine.load_model(req.model_path)
        feed_dict = {k: np.array(v, dtype=np.float32) for k, v in req.inputs.items()}
        output = engine.infer(feed_dict)
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(
            engine="onnxruntime", action="infer", success=True,
            result={k: v.tolist() for k, v in output.items()} if isinstance(output, dict) else {"output": output.tolist()},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(engine="onnxruntime", action="infer", success=False, duration_ms=round(elapsed, 2), error=str(e))


@router.post("/tensorrt/infer", response_model=InferenceResponse)
async def tensorrt_infer(req: TensorRTInferRequest):
    start = time.perf_counter()
    try:
        from ..inference.tensorrt_server import TensorRTServer, TensorRTConfig
        import numpy as np
        config = TensorRTConfig(engine_path=req.engine_path)
        server = TensorRTServer(config)
        feed_dict = {k: np.array(v, dtype=np.float32) for k, v in req.inputs.items()}
        output = server.infer(feed_dict, use_fp16=req.use_fp16)
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(
            engine="tensorrt", action="infer", success=True,
            result={k: v.tolist() for k, v in output.items()} if isinstance(output, dict) else {"output": output.tolist()},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return InferenceResponse(engine="tensorrt", action="infer", success=False, duration_ms=round(elapsed, 2), error=str(e))
