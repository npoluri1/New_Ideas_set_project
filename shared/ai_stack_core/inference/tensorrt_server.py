from __future__ import annotations

import json
import logging
import os
import time
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

logger = logging.getLogger(__name__)


class Precision(str, Enum):
    FP32 = "fp32"
    FP16 = "fp16"
    INT8 = "int8"


@dataclass
class TensorRTConfig:
    onnx_model_path: str = ""
    engine_path: str = ""
    precision: Precision = Precision.FP16
    workspace_size: int = 1 << 30
    max_batch_size: int = 32
    min_shape: Tuple[int, ...] = (1,)
    opt_shape: Tuple[int, ...] = (16,)
    max_shape: Tuple[int, ...] = (32,)
    dynamic_batch: bool = False
    strict_types: bool = False
    build_heuristics: bool = True
    calibration_cache: str = ""
    int8_calibrator: Optional[Any] = None
    dla_core: int = -1
    fp16_enabled: bool = True
    int8_enabled: bool = False
    tf32_enabled: bool = True
    device: int = 0
    enable_refit: bool = False
    enable_sparse_weights: bool = False
    timing_cache: str = ""
    plugins: List[str] = field(default_factory=list)
    plugin_paths: List[str] = field(default_factory=list)


class TensorRTEngineBuilder:
    def __init__(self, config: TensorRTConfig):
        self.config = config

    def build_engine(self) -> str:
        try:
            import tensorrt as trt
        except ImportError as e:
            raise ImportError("TensorRT not installed. Install with: pip install tensorrt") from e

        logger.info("Building TensorRT engine from %s", self.config.onnx_model_path)
        trt_logger = trt.Logger(trt.Logger.WARNING)
        builder = trt.Builder(trt_logger)
        network = builder.create_network(1 << int(trt.NetworkDefinitionCreationFlag.EXPLICIT_BATCH))
        parser = trt.OnnxParser(network, trt_logger)

        with open(self.config.onnx_model_path, "rb") as f:
            if not parser.parse(f.read()):
                for i in range(parser.num_errors):
                    logger.error("ONNX parse error: %s", parser.get_error(i))
                raise RuntimeError("Failed to parse ONNX model")

        config = builder.create_builder_config()
        config.set_memory_pool_limit(trt.MemoryPoolType.WORKSPACE, self.config.workspace_size)

        if self.config.fp16_enabled and builder.platform_has_fast_fp16:
            config.set_flag(trt.BuilderFlag.FP16)
        if self.config.int8_enabled and builder.platform_has_fast_int8:
            config.set_flag(trt.BuilderFlag.INT8)
        if self.config.tf32_enabled:
            config.set_flag(trt.BuilderFlag.TF32)

        if self.config.dynamic_batch:
            profile = builder.create_optimization_profile()
            for i in range(network.num_inputs):
                inp = network.get_input(i)
                if inp.is_shape_tensor:
                    profile.set_shape_input(inp.name, list(self.config.min_shape),
                                            list(self.config.opt_shape), list(self.config.max_shape))
                else:
                    profile.set_shape(inp.name, list(self.config.min_shape),
                                      list(self.config.opt_shape), list(self.config.max_shape))
            config.add_optimization_profile(profile)

        if self.config.enable_refit:
            config.set_flag(trt.BuilderFlag.REFIT)
        if self.config.enable_sparse_weights:
            config.set_flag(trt.BuilderFlag.SPARSE_WEIGHTS)

        serialized_engine = builder.build_serialized_network(network, config)
        if serialized_engine is None:
            raise RuntimeError("Engine build failed")

        engine_path = self.config.engine_path or self.config.onnx_model_path.replace(".onnx", ".trt")
        with open(engine_path, "wb") as f:
            f.write(serialized_engine)

        logger.info("TensorRT engine saved to %s", engine_path)
        return engine_path


class TensorRTServer:
    def __init__(self, config: Optional[TensorRTConfig] = None, **kwargs: Any):
        self.config = config or TensorRTConfig()
        for k, v in kwargs.items():
            if hasattr(self.config, k):
                setattr(self.config, k, v)
        self._engine = None
        self._context = None
        self._cuda_graph = None
        self._stream = None
        self._metrics: Dict[str, Any] = {"total_requests": 0, "avg_latency_ms": 0.0}

    def _import_tensorrt(self):
        try:
            import tensorrt as trt
            return trt
        except ImportError as e:
            raise ImportError("TensorRT not installed") from e

    def load_engine(self, engine_path: Optional[str] = None) -> None:
        trt = self._import_tensorrt()
        if engine_path:
            self.config.engine_path = engine_path
        if not self.config.engine_path:
            builder = TensorRTEngineBuilder(self.config)
            self.config.engine_path = builder.build_engine()

        trt_logger = trt.Logger(trt.Logger.WARNING)
        with open(self.config.engine_path, "rb") as f:
            runtime = trt.Runtime(trt_logger)
            self._engine = runtime.deserialize_cuda_engine(f.read())
        self._context = self._engine.create_execution_context()
        logger.info("TensorRT engine loaded: %s", self.config.engine_path)

    def get_bindings(self) -> Dict[str, Any]:
        if self._engine is None:
            raise RuntimeError("Engine not loaded")
        bindings = {}
        for i in range(self._engine.num_io_tensors):
            name = self._engine.get_tensor_name(i)
            mode = "input" if self._engine.get_tensor_mode(name).name == "INPUT" else "output"
            bindings[name] = {
                "index": i, "dtype": str(self._engine.get_tensor_dtype(name)),
                "shape": list(self._engine.get_tensor_shape(name)), "mode": mode,
            }
        return bindings

    def infer(self, feed: Dict[str, Any]) -> Dict[str, Any]:
        if self._context is None:
            raise RuntimeError("Engine not loaded")
        try:
            import pycuda.driver as cuda
            import pycuda.autoinit
        except ImportError:
            return self._infer_fallback(feed)

        start = time.perf_counter()
        try:
            bindings = self.get_bindings()
            d_buffers = {}
            h_outputs = {}
            output_names = []
            for name, meta in bindings.items():
                if meta["mode"] == "input":
                    data = np.ascontiguousarray(feed[name], dtype=self._numpy_dtype(str(meta["dtype"])))
                    d_buffers[name] = cuda.mem_alloc(data.nbytes)
                    cuda.memcpy_htod(d_buffers[name], data)
                else:
                    dtype = self._numpy_dtype(str(meta["dtype"]))
                    shape = meta.get("shape")
                    h_outputs[name] = np.empty(shape, dtype=dtype)
                    d_buffers[name] = cuda.mem_alloc(h_outputs[name].nbytes)
                    output_names.append(name)
            ptrs = [int(d_buffers[n]) for n in bindings]
            if self._stream is None:
                self._stream = cuda.Stream()
            self._context.execute_async_v2(ptrs, self._stream.handle)
            self._stream.synchronize()
            outputs = {}
            for name in output_names:
                cuda.memcpy_dtoh(h_outputs[name], d_buffers[name])
                outputs[name] = h_outputs[name].copy()
                d_buffers[name].free()
            elapsed = (time.perf_counter() - start) * 1000
            self._metrics["total_requests"] += 1
            return {"outputs": outputs, "latency_ms": round(elapsed, 2)}
        except Exception as e:
            logger.error("TensorRT inference failed: %s", e, exc_info=True)
            raise

    def _infer_fallback(self, feed: Dict[str, Any]) -> Dict[str, Any]:
        start = time.perf_counter()
        outputs = {}
        for i in range(self._engine.num_io_tensors):
            name = self._engine.get_tensor_name(i)
            if self._engine.get_tensor_mode(name).name == "INPUT":
                self._context.set_tensor_address(name, feed[name].ctypes.data)
        for i in range(self._engine.num_io_tensors):
            name = self._engine.get_tensor_name(i)
            if self._engine.get_tensor_mode(name).name == "OUTPUT":
                shape = tuple(self._context.get_tensor_shape(name))
                out = np.empty(shape, dtype=np.float32)
                self._context.set_tensor_address(name, out.ctypes.data)
                outputs[name] = out
        self._context.execute_async_v3(0)
        elapsed = (time.perf_counter() - start) * 1000
        self._metrics["total_requests"] += 1
        return {"outputs": outputs, "latency_ms": round(elapsed, 2)}

    def _numpy_dtype(self, trt_dtype: str) -> Any:
        mapping = {
            "float32": np.float32, "float": np.float32,
            "float16": np.float16, "half": np.float16,
            "int32": np.int32, "int8": np.int8, "bool": np.bool_,
        }
        return mapping.get(trt_dtype.lower(), np.float32)

    def capture_cuda_graph(self, feed: Dict[str, Any]) -> None:
        try:
            import pycuda.driver as cuda
            self._cuda_graph = cuda.Graph()
            self._cuda_graph.begin_capture(self._stream.handle if self._stream else None, cuda.cudaStreamCaptureMode.GLOBAL)
            self.infer(feed)
            self._cuda_graph = self._cuda_graph.end_capture()
            logger.info("CUDA graph captured")
        except Exception as e:
            logger.warning("CUDA graph capture failed: %s", e)

    def launch_cuda_graph(self) -> None:
        if self._cuda_graph is None:
            raise RuntimeError("No CUDA graph captured")
        self._cuda_graph.launch(self._stream)

    def get_engine_info(self) -> Dict[str, Any]:
        if self._engine is None:
            return {}
        return {
            "name": self._engine.name, "num_io_tensors": self._engine.num_io_tensors,
            "workspace_size": self.config.workspace_size,
            "precision": self.config.precision.value, "device": self.config.device,
            "bindings": self.get_bindings(),
        }

    def get_metrics(self) -> Dict[str, Any]:
        return dict(self._metrics)

    def close(self) -> None:
        self._context = None
        self._engine = None
        self._stream = None
        self._cuda_graph = None
