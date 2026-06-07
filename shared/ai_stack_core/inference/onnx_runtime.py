from __future__ import annotations

import logging
import os
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional

import numpy as np

logger = logging.getLogger(__name__)


class ExecutionProvider(str, Enum):
    CUDA = "CUDAExecutionProvider"
    CPU = "CPUExecutionProvider"
    TENSORRT = "TensorrtExecutionProvider"
    OPENVINO = "OpenVINOExecutionProvider"
    COREML = "CoreMLExecutionProvider"
    DIRECTML = "DmlExecutionProvider"
    ROCM = "ROCMExecutionProvider"
    MIGRAPHX = "MIGraphXExecutionProvider"


class QuantizationMode(str, Enum):
    DYNAMIC = "dynamic"
    STATIC = "static"
    QAT = "qat"


@dataclass
class ONNXConfig:
    model_path: str = ""
    execution_providers: List[str] = field(default_factory=lambda: ["CUDAExecutionProvider", "CPUExecutionProvider"])
    inter_op_num_threads: int = 0
    intra_op_num_threads: int = 0
    graph_optimization_level: int = 99
    enable_profiling: bool = False
    enable_cpu_mem_arena: bool = True
    enable_mem_pattern: bool = True
    enable_cuda_graph: bool = False
    gpu_device_id: int = 0
    session_options: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ORTQuantizerConfig:
    mode: QuantizationMode = QuantizationMode.DYNAMIC
    per_channel: bool = True
    reduce_range: bool = False
    op_types_to_quantize: Optional[List[str]] = None
    extra_options: Dict[str, Any] = field(default_factory=dict)
    calibration_data_reader: Optional[Any] = None


class ONNXRuntimeEngine:
    def __init__(self, config: Optional[ONNXConfig] = None, **kwargs: Any):
        self.config = config or ONNXConfig()
        for k, v in kwargs.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        self._session = None
        self._input_meta: Dict[str, Any] = {}
        self._output_meta: Dict[str, Any] = {}
        self._metrics: Dict[str, Any] = {"total_requests": 0, "total_tokens": 0, "avg_latency_ms": 0.0}

    def _import_ort(self):
        try:
            import onnxruntime as ort
            return ort
        except ImportError as e:
            raise ImportError("ONNX Runtime not installed. Install with: pip install onnxruntime") from e

    def get_available_providers(self) -> List[str]:
        ort = self._import_ort()
        return ort.get_available_providers()

    def load_model(self, model_path: Optional[str] = None, **overrides: Any) -> None:
        ort = self._import_ort()
        if model_path:
            self.config.model_path = model_path
        for k, v in overrides.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        if not self.config.model_path:
            raise ValueError("model_path must be specified")
        available = ort.get_available_providers()
        providers = [p for p in self.config.execution_providers if p in available]
        if not providers:
            providers = available
            logger.warning("Requested providers not available, using: %s", providers)
        sess_options = ort.SessionOptions()
        if self.config.inter_op_num_threads > 0:
            sess_options.inter_op_num_threads = self.config.inter_op_num_threads
        if self.config.intra_op_num_threads > 0:
            sess_options.intra_op_num_threads = self.config.intra_op_num_threads
        sess_options.graph_optimization_level = ort.GraphOptimizationLevel(self.config.graph_optimization_level)
        sess_options.enable_profiling = self.config.enable_profiling
        sess_options.enable_cpu_mem_arena = self.config.enable_cpu_mem_arena
        sess_options.enable_mem_pattern = self.config.enable_mem_pattern
        provider_options = []
        for p in providers:
            opts = {}
            if p == "CUDAExecutionProvider":
                opts = {"device_id": self.config.gpu_device_id, "enable_cuda_graph": self.config.enable_cuda_graph}
            elif p == "TensorrtExecutionProvider":
                opts = {"device_id": self.config.gpu_device_id}
            provider_options.append(opts)
        self._session = ort.InferenceSession(
            self.config.model_path, sess_options=sess_options,
            providers=providers, provider_options=provider_options,
        )
        for i, inp in enumerate(self._session.get_inputs()):
            self._input_meta[inp.name] = {"shape": inp.shape, "type": inp.type, "index": i}
        for i, out in enumerate(self._session.get_outputs()):
            self._output_meta[out.name] = {"shape": out.shape, "type": out.type, "index": i}
        logger.info("ONNX model loaded: %s | providers: %s | inputs: %s | outputs: %s",
                     self.config.model_path, providers, list(self._input_meta.keys()), list(self._output_meta.keys()))

    @property
    def session(self):
        if self._session is None:
            raise RuntimeError("Model not loaded. Call load_model() first.")
        return self._session

    def run(self, feed: Dict[str, Any], output_names: Optional[List[str]] = None) -> Dict[str, Any]:
        start = time.perf_counter()
        try:
            outputs = self.session.run(output_names, feed)
            elapsed = (time.perf_counter() - start) * 1000
            self._metrics["total_requests"] += 1
            out_names = output_names or list(self._output_meta.keys())
            return {"outputs": {n: o for n, o in zip(out_names, outputs)}, "latency_ms": round(elapsed, 2)}
        except Exception as e:
            logger.error("Inference run failed: %s", e, exc_info=True)
            raise

    def run_with_iobinding(self, feed: Dict[str, Any], output_names: Optional[List[str]] = None) -> Any:
        io_binding = self.session.io_binding()
        for name, value in feed.items():
            if isinstance(value, np.ndarray):
                io_binding.bind_cpu_input(name, value)
            else:
                io_binding.bind_cpu_input(name, np.array(value))
        if output_names:
            for name in output_names:
                io_binding.bind_output(name)
        self.session.run_with_iobinding(io_binding)
        return io_binding

    def get_input_meta(self) -> Dict[str, Any]:
        return dict(self._input_meta)

    def get_output_meta(self) -> Dict[str, Any]:
        return dict(self._output_meta)

    def get_model_meta(self) -> Dict[str, Any]:
        try:
            meta = self.session.get_modelmeta()
            return {
                "producer_name": meta.producer_name, "version": meta.version,
                "graph_name": meta.graph_name, "domain": meta.domain,
                "description": meta.description,
                "custom_metadata": dict(meta.custom_metadata_map) if meta.custom_metadata_map else {},
            }
        except Exception as e:
            return {"error": str(e)}

    def quantize(self, output_path: str, config: Optional[ORTQuantizerConfig] = None) -> str:
        qconfig = config or ORTQuantizerConfig()
        try:
            if qconfig.mode == QuantizationMode.DYNAMIC:
                from onnxruntime.quantization import quantize_dynamic
                quantize_dynamic(model_input=self.config.model_path, model_output=output_path,
                                 per_channel=qconfig.per_channel, reduce_range=qconfig.reduce_range,
                                 op_types_to_quantize=qconfig.op_types_to_quantize,
                                 extra_options=qconfig.extra_options)
            elif qconfig.mode == QuantizationMode.STATIC:
                from onnxruntime.quantization import quantize_static
                quantize_static(model_input=self.config.model_path, model_output=output_path,
                                calibration_data_reader=qconfig.calibration_data_reader,
                                per_channel=qconfig.per_channel, reduce_range=qconfig.reduce_range,
                                op_types_to_quantize=qconfig.op_types_to_quantize,
                                extra_options=qconfig.extra_options)
            elif qconfig.mode == QuantizationMode.QAT:
                from onnxruntime.quantization import quantize_qat
                quantize_qat(model_input=self.config.model_path, model_output=output_path,
                             extra_options=qconfig.extra_options)
            logger.info("Quantized model saved to %s (mode=%s)", output_path, qconfig.mode.value)
            return output_path
        except ImportError as e:
            raise ImportError("onnxruntime-tools required for quantization") from e

    def optimize(self, output_path: str, level: str = "all") -> str:
        try:
            from onnxruntime.transformers import optimizer
            optimized = optimizer.optimize_model(self.config.model_path, optimization_level=level)
            optimized.save_model_to_file(output_path)
            logger.info("Optimized model saved to %s", output_path)
            return output_path
        except ImportError as e:
            raise ImportError("onnxruntime-transformers required for optimization") from e

    def start_profiling(self) -> None:
        self.session.enable_profiling()

    def stop_profiling(self) -> str:
        return self.session.end_profiling()

    def get_metrics(self) -> Dict[str, Any]:
        return dict(self._metrics)

    def close(self) -> None:
        self._session = None
