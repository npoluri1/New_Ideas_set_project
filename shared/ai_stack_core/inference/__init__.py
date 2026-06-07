from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

logger = logging.getLogger(__name__)

__all__ = [
    "VLLMServer",
    "OllamaClient",
    "LLamaCppClient",
    "ONNXRuntimeEngine",
    "TensorRTServer",
    "InferenceBackend",
    "available_backends",
]

_BACKENDS: dict[str, bool] = {}

try:
    import vllm  # noqa: F401
    _BACKENDS["vllm"] = True
except ImportError:
    _BACKENDS["vllm"] = False

if _BACKENDS["vllm"]:
    from .vllm_server import VLLMServer
else:
    logger.warning("vLLM not available — vllm_server module unreachable")

try:
    import ollama  # noqa: F401
    _BACKENDS["ollama"] = True
except ImportError:
    _BACKENDS["ollama"] = False

if _BACKENDS["ollama"]:
    from .ollama_client import OllamaClient
else:
    logger.warning("Ollama not available — ollama_client module unreachable")

try:
    import llama_cpp  # noqa: F401
    _BACKENDS["llamacpp"] = True
except ImportError:
    _BACKENDS["llamacpp"] = False

if _BACKENDS["llamacpp"]:
    from .llamacpp_client import LLamaCppClient
else:
    logger.warning("llama-cpp-python not available — llamacpp_client module unreachable")

try:
    import onnxruntime  # noqa: F401
    _BACKENDS["onnx"] = True
except ImportError:
    _BACKENDS["onnx"] = False

if _BACKENDS["onnx"]:
    from .onnx_runtime import ONNXRuntimeEngine
else:
    logger.warning("ONNX Runtime not available — onnx_runtime module unreachable")

try:
    import tensorrt  # noqa: F401
    _BACKENDS["tensorrt"] = True
except ImportError:
    _BACKENDS["tensorrt"] = False

if _BACKENDS["tensorrt"]:
    from .tensorrt_server import TensorRTServer, TensorRTEngineBuilder
else:
    logger.warning("TensorRT not available — tensorrt_server module unreachable")


class InferenceBackend:
    def __init__(self, backend_type: str, **kwargs: Any):
        self.backend_type = backend_type
        self._instance: Any = None
        self._kwargs = kwargs

    async def start(self) -> Any:
        if self.backend_type == "vllm" and _BACKENDS["vllm"]:
            self._instance = VLLMServer(**self._kwargs)
        elif self.backend_type == "ollama" and _BACKENDS["ollama"]:
            self._instance = OllamaClient(**self._kwargs)
        elif self.backend_type == "llamacpp" and _BACKENDS["llamacpp"]:
            self._instance = LLamaCppClient(**self._kwargs)
        elif self.backend_type == "onnx" and _BACKENDS["onnx"]:
            self._instance = ONNXRuntimeEngine(**self._kwargs)
        elif self.backend_type == "tensorrt" and _BACKENDS["tensorrt"]:
            self._instance = TensorRTServer(**self._kwargs)
        else:
            raise ImportError(f"Backend '{self.backend_type}' is not available")
        return self._instance

    @property
    def instance(self) -> Any:
        if self._instance is None:
            raise RuntimeError(f"Backend '{self.backend_type}' not started")
        return self._instance


def available_backends() -> dict[str, bool]:
    return dict(_BACKENDS)
