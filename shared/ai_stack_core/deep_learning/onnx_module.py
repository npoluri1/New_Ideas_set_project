"""
ONNX Module — export from PyTorch/TF/JAX, ONNX Runtime inference,
model optimisation (quantisation), validation, and custom operator support.

Real implementations for production ONNX workflows.
"""

from __future__ import annotations

import io
import json
import logging
import os
import tempfile
import time
import warnings
from dataclasses import dataclass, field
from pathlib import Path
from typing import (
    Any,
    Callable,
    Dict,
    Generator,
    List,
    Optional,
    Sequence,
    Tuple,
    Union,
)

import numpy as np

logger = logging.getLogger(__name__)

# -----------------------------------------------------------------------------
# Framework imports with graceful fallback
# -----------------------------------------------------------------------------

_ONNX_AVAILABLE = False
_ONNX_IMPORT_ERR = ""
_ONNXRUNTIME_AVAILABLE = False
_ONNXRUNTIME_IMPORT_ERR = ""

try:
    import onnx
    import onnx.helper as helper
    import onnx.numpy_helper as numpy_helper
    from onnx import AttributeProto, GraphProto, ModelProto, NodeProto, TensorProto, ValueInfoProto

    _ONNX_AVAILABLE = True
except ImportError as _e:
    _ONNX_IMPORT_ERR = str(_e)

try:
    import onnxruntime as ort
    import onnxruntime.quantization as ort_quant

    _ONNXRUNTIME_AVAILABLE = True
except ImportError as _e:
    _ONNXRUNTIME_IMPORT_ERR = str(_e)

# -----------------------------------------------------------------------------
# Constants
# -----------------------------------------------------------------------------

DEFAULT_OPSET = 17
SUPPORTED_QUANT_TYPES = ("fp32", "fp16", "int8", "uint8")


# -----------------------------------------------------------------------------
# Utility
# -----------------------------------------------------------------------------


def _model_statistics(model: ModelProto) -> Dict[str, Any]:
    """Return basic statistics about an ONNX model."""
    n_nodes = len(model.graph.node)
    n_initializers = len(model.graph.initializer)
    n_inputs = len(model.graph.input)
    n_outputs = len(model.graph.output)

    total_params = 0
    for init in model.graph.initializer:
        total_params += int(np.prod(init.dims)) if init.dims else 0

    return {
        "ir_version": model.ir_version,
        "opset": {d.domain: d.version for d in model.opset_import},
        "nodes": n_nodes,
        "initializers": n_initializers,
        "inputs": n_inputs,
        "outputs": n_outputs,
        "parameters": total_params,
        "producer": model.producer_name,
    }


# -----------------------------------------------------------------------------
# ONNX Exporter
# -----------------------------------------------------------------------------


class ONNXExporter:
    """Export trained models from PyTorch, TensorFlow, or JAX to ONNX format.

    Each method returns the path of the written ``.onnx`` file.
    """

    def __init__(self, opset: int = DEFAULT_OPSET):
        if not _ONNX_AVAILABLE:
            raise RuntimeError(f"onnx package not installed: {_ONNX_IMPORT_ERR}")

        self.opset = opset

    # ---- PyTorch → ONNX ------------------------------------------------------

    def from_pytorch(
        self,
        model: Any,
        sample_input: Any,
        output_path: Union[str, Path],
        input_names: Optional[Sequence[str]] = None,
        output_names: Optional[Sequence[str]] = None,
        dynamic_axes: Optional[Dict[str, Dict[int, str]]] = None,
        use_fp16: bool = False,
    ) -> Path:
        """Export a PyTorch model to ONNX via ``torch.onnx.export``."""
        try:
            import torch
        except ImportError as e:
            raise RuntimeError(f"PyTorch not installed: {e}") from e

        output_path = Path(output_path).with_suffix(".onnx")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        model = model.eval()
        input_names = input_names or ["input"]
        output_names = output_names or ["output"]

        if use_fp16:
            sample_input = sample_input.half()
            model = model.half()

        with torch.inference_mode():
            torch.onnx.export(
                model,
                sample_input,
                str(output_path),
                input_names=input_names,
                output_names=output_names,
                dynamic_axes=dynamic_axes,
                opset_version=self.opset,
                export_params=True,
                do_constant_folding=True,
            )

        logger.info("PyTorch → ONNX: %s", output_path)
        return output_path

    # ---- TensorFlow / Keras → ONNX -------------------------------------------

    def from_tensorflow(
        self,
        model: Any,
        output_path: Union[str, Path],
        input_signature: Optional[Any] = None,
    ) -> Path:
        """Export a TF/Keras model to ONNX using ``tf2onnx``."""
        try:
            import tf2onnx
            import tensorflow as tf
        except ImportError as e:
            raise RuntimeError(f"tf2onnx / TF not installed: {e}") from e

        output_path = Path(output_path).with_suffix(".onnx")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        if input_signature is None:
            input_signature = [tf.TensorSpec(model.input_shape, tf.float32, name="input")]

        _, _ = tf2onnx.convert.from_keras(
            model,
            input_signature=input_signature,
            opset=self.opset,
            output_path=str(output_path),
        )

        logger.info("TensorFlow → ONNX: %s", output_path)
        return output_path

    # ---- JAX → ONNX ----------------------------------------------------------

    def from_jax(
        self,
        forward_fn: Callable,
        params: Any,
        sample_input: np.ndarray,
        output_path: Union[str, Path],
    ) -> Path:
        """Export a JAX function to ONNX via ``jax2onnx`` if available.

        Falls back to: export intermediate TF SavedModel → ONNX.
        """
        try:
            import jax2onnx
        except ImportError:
            logger.warning("jax2onnx not available; trying TF bridge")
            return self._from_jax_via_tf(forward_fn, params, sample_input, output_path)

        output_path = Path(output_path).with_suffix(".onnx")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        converted_model = jax2onnx.convert(
            forward_fn,
            params,
            sample_input,
        )
        onnx.save(converted_model, str(output_path))
        logger.info("JAX → ONNX: %s", output_path)
        return output_path

    def _from_jax_via_tf(
        self,
        forward_fn: Callable,
        params: Any,
        sample_input: np.ndarray,
        output_path: Union[str, Path],
    ) -> Path:
        """Convert JAX → TF SavedModel → ONNX."""
        try:
            import jax
            import tensorflow as tf
            import tf2onnx
            from jax.experimental import jax2tf
        except ImportError as e:
            raise RuntimeError(f"Bridge deps not installed: {e}") from e

        output_path = Path(output_path).with_suffix(".onnx")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        tf_fn = jax2tf.convert(
            lambda x: forward_fn(params, x),
            enable_xla=False,
        )

        # Wrap in tf.function with a signature
        tf_func = tf.function(
            tf_fn,
            input_signature=[tf.TensorSpec(sample_input.shape, tf.float32)],
        )

        # Save as SavedModel then convert
        with tempfile.TemporaryDirectory() as tmp:
            tf.saved_model.save(
                tf_func,
                tmp,
                signatures=tf_func.get_concrete_function(),
            )
            _, _ = tf2onnx.convert.from_saved_model(
                tmp,
                output_path=str(output_path),
                opset=self.opset,
            )

        logger.info("JAX → TF → ONNX: %s", output_path)
        return output_path


# -----------------------------------------------------------------------------
# ONNX Runtime Engine
# -----------------------------------------------------------------------------


class ONNXRuntimeEngine:
    """Inference engine backed by ONNX Runtime.

    Supports:
      • CPU, CUDA, TensorRT, OpenVINO, CoreML providers
      • Dynamic / fixed batching
      • FP16 execution
      • Session options (intra/inter-op threads, graph optimisation)
    """

    def __init__(
        self,
        model_path: Union[str, Path],
        providers: Optional[Sequence[str]] = None,
        intra_op_threads: int = 0,
        inter_op_threads: int = 0,
        enable_graph_optimization: bool = True,
        log_severity: int = 2,  # 0=VERBOSE … 4=FATAL
    ) -> None:
        if not _ONNXRUNTIME_AVAILABLE:
            raise RuntimeError(
                f"onnxruntime not installed: {_ONNXRUNTIME_IMPORT_ERR}"
            )

        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(f"ONNX model not found: {model_path}")

        # Read model metadata
        self.model = onnx.load(str(self.model_path))
        self.stats = _model_statistics(self.model)
        self.input_names: List[str] = [i.name for i in self.model.graph.input]
        self.output_names: List[str] = [o.name for o in self.model.graph.output]
        self.input_shapes: Dict[str, List[Optional[int]]] = {}
        self.input_dtypes: Dict[str, np.dtype] = {}

        for inp in self.model.graph.input:
            shape = []
            for d in inp.type.tensor_type.shape.dim:
                if d.dim_param:
                    shape.append(None)
                else:
                    shape.append(d.dim_value)
            self.input_shapes[inp.name] = shape
            self.input_dtypes[inp.name] = self._onnx_dtype_to_numpy(
                inp.type.tensor_type.elem_type
            )

        # Providers
        if providers is None:
            providers = ort.get_available_providers()

        # Session options
        sess_options = ort.SessionOptions()
        sess_options.graph_optimization_level = (
            ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            if enable_graph_optimization
            else ort.GraphOptimizationLevel.ORT_DISABLE_ALL
        )
        if intra_op_threads > 0:
            sess_options.intra_op_num_threads = intra_op_threads
        if inter_op_threads > 0:
            sess_options.inter_op_num_threads = inter_op_threads
        sess_options.log_severity_level = log_severity

        self.session = ort.InferenceSession(
            str(self.model_path),
            sess_options=sess_options,
            providers=providers,
        )
        self._provider = self.session.get_providers()[0]

        logger.info(
            "ONNX Runtime engine loaded: %s  |  provider=%s  |  inputs=%s  |  outputs=%s",
            self.model_path.name, self._provider,
            self.input_names, self.output_names,
        )

    @staticmethod
    def _onnx_dtype_to_numpy(elem_type: int) -> np.dtype:
        mapping = {
            TensorProto.FLOAT: np.dtype(np.float32),
            TensorProto.UINT8: np.dtype(np.uint8),
            TensorProto.INT8: np.dtype(np.int8),
            TensorProto.UINT16: np.dtype(np.uint16),
            TensorProto.INT16: np.dtype(np.int16),
            TensorProto.INT32: np.dtype(np.int32),
            TensorProto.INT64: np.dtype(np.int64),
            TensorProto.DOUBLE: np.dtype(np.float64),
            TensorProto.FLOAT16: np.dtype(np.float16),
            TensorProto.BOOL: np.dtype(np.bool_),
            TensorProto.STRING: np.dtype(np.str_),
        }
        return mapping.get(elem_type, np.dtype(np.float32))

    def infer(self, feed_dict: Dict[str, np.ndarray]) -> Dict[str, np.ndarray]:
        """Run inference.

        Args:
            feed_dict: Mapping of input name → numpy array.

        Returns:
            Dict mapping output name → numpy array.
        """
        # Validate inputs
        for name, arr in feed_dict.items():
            if name not in self.input_names:
                raise ValueError(f"Unknown input '{name}'. Expected {self.input_names}")

        results = self.session.run(self.output_names, feed_dict)
        return dict(zip(self.output_names, results))

    def infer_batch(
        self,
        inputs: Union[np.ndarray, Dict[str, np.ndarray]],
    ) -> Union[np.ndarray, Dict[str, np.ndarray]]:
        """Convenience: single-input model → array; multi-input → dict."""
        if isinstance(inputs, dict):
            return self.infer(inputs)

        if len(self.input_names) == 1:
            return self.infer({self.input_names[0]: inputs})[self.output_names[0]]

        raise ValueError(
            "Model has multiple inputs; provide a dict with input names."
        )

    def get_onnx_model(self) -> ModelProto:
        return self.model

    def get_model_stats(self) -> Dict[str, Any]:
        return dict(self.stats)


# -----------------------------------------------------------------------------
# ONNX Quantizer
# -----------------------------------------------------------------------------


class ONNXQuantizer:
    """Quantise ONNX models to FP16 or INT8 using ONNX Runtime tools.

    Supports:
      • FP16 (half-precision) — weight-only cast
      • INT8 — dynamic quantisation (activations + weights)
      • INT8 — static quantisation (requires calibration data)
    """

    def __init__(self, model_path: Union[str, Path]) -> None:
        if not _ONNXRUNTIME_AVAILABLE:
            raise RuntimeError(
                f"onnxruntime not installed: {_ONNXRUNTIME_IMPORT_ERR}"
            )

        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(f"ONNX model not found: {model_path}")

    def quantize_fp16(
        self,
        output_path: Union[str, Path],
    ) -> Path:
        """Convert float32 weights to float16."""
        from onnxruntime.quantization import quantize_qat

        output_path = Path(output_path).with_suffix(".fp16.onnx")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # Manual FP16 conversion via ONNX helper
        model = onnx.load(str(self.model_path))

        def _float16_conversion(initializer: TensorProto) -> TensorProto:
            if initializer.data_type == TensorProto.FLOAT:
                arr = numpy_helper.to_array(initializer)
                arr_f16 = arr.astype(np.float16)
                new_init = numpy_helper.from_array(arr_f16, name=initializer.name)
                return new_init
            return initializer

        new_initializers = [_float16_conversion(init) for init in model.graph.initializer]
        model.graph.ClearField("initializer")
        model.graph.initializer.extend(new_initializers)

        onnx.save(model, str(output_path))

        # Also try the official FP16 tool if available
        try:
            from onnxruntime.transformers.float16 import convert_float_to_float16
            fp16_model = convert_float_to_float16(onnx.load(str(self.model_path)))
            onnx.save(fp16_model, str(output_path))
        except ImportError:
            pass

        size_mb = output_path.stat().st_size / (1024 * 1024)
        logger.info("FP16 quantisation → %s (%.2f MB)", output_path, size_mb)
        return output_path

    def quantize_dynamic_int8(
        self,
        output_path: Union[str, Path],
        weight_type: str = "int8",
    ) -> Path:
        """Dynamic INT8 quantisation (weights only)."""
        output_path = Path(output_path).with_suffix(".dynamic_int8.onnx")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        from onnxruntime.quantization import quantize_dynamic

        quantize_dynamic(
            str(self.model_path),
            str(output_path),
            weight_type=getattr(ort_quant.QuantType, "QInt8" if weight_type == "int8" else "QUInt8"),
        )

        size_mb = output_path.stat().st_size / (1024 * 1024)
        logger.info("Dynamic INT8 quantisation → %s (%.2f MB)", output_path, size_mb)
        return output_path

    def quantize_static_int8(
        self,
        output_path: Union[str, Path],
        calibration_data_reader: Any,
    ) -> Path:
        """Static INT8 quantisation (requires calibration data).

        Args:
            output_path: Destination path.
            calibration_data_reader: An ``onnxruntime.quantization.CalibrationDataReader``
                that yields calibration batches.
        """
        output_path = Path(output_path).with_suffix(".static_int8.onnx")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        from onnxruntime.quantization import quantize_static

        quantize_static(
            str(self.model_path),
            str(output_path),
            calibration_data_reader=calibration_data_reader,
        )

        size_mb = output_path.stat().st_size / (1024 * 1024)
        logger.info("Static INT8 quantisation → %s (%.2f MB)", output_path, size_mb)
        return output_path


# -----------------------------------------------------------------------------
# ONNX Validator
# -----------------------------------------------------------------------------


class ONNXValidator:
    """Validate ONNX models for correctness, shape compatibility, and numerics.

    Checks:
      • Structural validity (ONNX checker)
      • Shape inference
      • Numeric correctness vs reference model
      • Output reproducibility
    """

    def __init__(self, model_path: Union[str, Path]) -> None:
        if not _ONNX_AVAILABLE:
            raise RuntimeError(f"onnx not installed: {_ONNX_IMPORT_ERR}")

        self.model_path = Path(model_path)
        if not self.model_path.exists():
            raise FileNotFoundError(f"ONNX model not found: {model_path}")

        self.model = onnx.load(str(self.model_path))

    def check_model(self) -> Dict[str, Any]:
        """Run the ONNX checker to validate structural correctness.

        Returns:
            Dict with ``valid``, ``errors``, and ``stats``.
        """
        result: Dict[str, Any] = {"valid": True, "errors": [], "warnings": []}

        try:
            onnx.checker.check_model(self.model)
        except onnx.checker.ValidationError as e:
            result["valid"] = False
            result["errors"].append(str(e))

        # Validate IR version
        if self.model.ir_version < 3:
            result["warnings"].append(f"Low IR version: {self.model.ir_version}")

        result["stats"] = _model_statistics(self.model)
        return result

    def infer_shapes(self) -> GraphProto:
        """Run shape inference on the model graph.

        Returns a new ``GraphProto`` with inferred shapes.
        """
        inferred = onnx.shape_inference.infer_shapes(self.model)
        return inferred.graph

    def validate_numerics(
        self,
        reference_predict_fn: Callable[[np.ndarray], np.ndarray],
        test_inputs: np.ndarray,
        rtol: float = 1e-3,
        atol: float = 1e-4,
    ) -> Dict[str, Any]:
        """Compare ONNX Runtime outputs against a reference model.

        Args:
            reference_predict_fn: Function that takes a numpy array and returns
                reference predictions.
            test_inputs: Test input data.
            rtol: Relative tolerance.
            atol: Absolute tolerance.

        Returns:
            Dict with ``max_error``, ``mean_error``, ``match_ratio``, ``success``.
        """
        if not _ONNXRUNTIME_AVAILABLE:
            raise RuntimeError(f"onnxruntime not installed: {_ONNXRUNTIME_IMPORT_ERR}")

        engine = ONNXRuntimeEngine(self.model_path)
        onnx_outputs = []
        ref_outputs = []

        for i in range(len(test_inputs)):
            inp = np.expand_dims(test_inputs[i], 0).astype(np.float32)
            onnx_out = engine.infer_batch(inp)
            ref_out = reference_predict_fn(inp)

            onnx_outputs.append(onnx_out)
            ref_outputs.append(ref_out)

        onnx_all = np.concatenate([o.flatten() for o in onnx_outputs])
        ref_all = np.concatenate([o.flatten() for o in ref_outputs])

        max_err = float(np.max(np.abs(onnx_all - ref_all)))
        mean_err = float(np.mean(np.abs(onnx_all - ref_all)))
        match = np.isclose(onnx_all, ref_all, rtol=rtol, atol=atol)
        match_ratio = float(np.mean(match))

        result = {
            "max_error": max_err,
            "mean_error": mean_err,
            "match_ratio": match_ratio,
            "success": match_ratio > 0.95,
        }
        logger.info(
            "Numeric validation: max_err=%.6f  mean_err=%.6f  match_ratio=%.4f",
            max_err, mean_err, match_ratio,
        )
        return result

    def validate_output_reproducibility(
        self,
        test_inputs: np.ndarray,
        num_runs: int = 5,
    ) -> Dict[str, Any]:
        """Verify that multiple inference runs produce identical outputs."""
        if not _ONNXRUNTIME_AVAILABLE:
            raise RuntimeError(f"onnxruntime not installed: {_ONNXRUNTIME_IMPORT_ERR}")

        engine = ONNXRuntimeEngine(self.model_path)
        outputs = []

        for _ in range(num_runs):
            out = engine.infer_batch(test_inputs.astype(np.float32))
            outputs.append(out)

        max_diff = 0.0
        for i in range(1, num_runs):
            diff = float(np.max(np.abs(outputs[0] - outputs[i])))
            max_diff = max(max_diff, diff)

        result = {
            "reproducible": max_diff < 1e-6,
            "max_run_to_run_diff": max_diff,
        }
        logger.info(
            "Reproducibility: %s (max_diff=%.2e)",
            result["reproducible"], max_diff,
        )
        return result


# -----------------------------------------------------------------------------
# Custom Operator Registry
# -----------------------------------------------------------------------------


class CustomOpRegistry:
    """Register and manage custom ONNX operators.

    Supports:
      • Declaring new ops (schema definition)
      • Creating custom op nodes
      • Building minimal ONNX graphs with custom ops
    """

    def __init__(self, domain: str = "ai.custom") -> None:
        if not _ONNX_AVAILABLE:
            raise RuntimeError(f"onnx not installed: {_ONNX_IMPORT_ERR}")

        self.domain = domain
        self._op_registry: Dict[str, Dict[str, Any]] = {}

    def register_op(
        self,
        op_type: str,
        inputs: Sequence[Dict[str, Any]],
        outputs: Sequence[Dict[str, Any]],
        since_version: int = 1,
    ) -> None:
        """Register a custom operator schema.

        Args:
            op_type: Operator type name.
            inputs: List of dicts with keys ``name`` and ``dtype``.
            outputs: List of dicts with keys ``name`` and ``dtype``.
            since_version: Operator version.
        """
        schema = {
            "op_type": op_type,
            "inputs": list(inputs),
            "outputs": list(outputs),
            "since_version": since_version,
        }
        self._op_registry[op_type] = schema
        logger.info("Registered custom op '%s' in domain '%s'", op_type, self.domain)

    def list_ops(self) -> List[str]:
        return list(self._op_registry.keys())

    def create_node(
        self,
        op_type: str,
        input_names: Sequence[str],
        output_names: Sequence[str],
        attributes: Optional[Dict[str, Any]] = None,
        **extra_attrs: Any,
    ) -> NodeProto:
        """Create a NodeProto for a registered custom operator.

        Args:
            op_type: Registered operator type name.
            input_names: Names of input tensors.
            output_names: Names of output tensors.
            attributes: Optional dict of attribute name → value.

        Returns:
            An ``onnx.NodeProto``.
        """
        if op_type not in self._op_registry:
            raise ValueError(
                f"Op '{op_type}' not registered. "
                f"Registered ops: {list(self._op_registry.keys())}"
            )

        attrs = dict(attributes or {}, **extra_attrs)
        attr_protos: List[AttributeProto] = []

        for key, value in attrs.items():
            if isinstance(value, float):
                attr_protos.append(helper.make_attribute(key, value))
            elif isinstance(value, int):
                attr_protos.append(helper.make_attribute(key, value))
            elif isinstance(value, str):
                attr_protos.append(helper.make_attribute(key, value))
            elif isinstance(value, (list, tuple)):
                attr_protos.append(helper.make_attribute(key, list(value)))
            elif isinstance(value, bool):
                attr_protos.append(helper.make_attribute(key, int(value)))
            else:
                attr_protos.append(helper.make_attribute(key, str(value)))

        return helper.make_node(
            op_type,
            inputs=list(input_names),
            outputs=list(output_names),
            domain=self.domain,
            **{a.name: a for a in attr_protos},
        )

    def build_model(
        self,
        nodes: Sequence[NodeProto],
        inputs: Sequence[ValueInfoProto],
        outputs: Sequence[ValueInfoProto],
        model_name: str = "custom_model",
    ) -> ModelProto:
        """Build an ONNX ``ModelProto`` containing custom ops.

        Args:
            nodes: List of ``NodeProto`` (including custom op nodes).
            inputs: Graph input ``ValueInfoProto`` s.
            outputs: Graph output ``ValueInfoProto`` s.
            model_name: Human-readable model name.

        Returns:
            An ``onnx.ModelProto`` with the custom domain registered.
        """
        graph = helper.make_graph(
            nodes=list(nodes),
            name=model_name,
            inputs=list(inputs),
            outputs=list(outputs),
        )

        model = helper.make_model(
            graph,
            opset_imports=[
                helper.make_opsetid("", DEFAULT_OPSET),
                helper.make_opsetid(self.domain, 1),
            ],
            producer_name="ai_stack_core_onnx",
        )
        onnx.checker.check_model(model)
        logger.info("Built custom ONNX model '%s'", model_name)
        return model

    @staticmethod
    def save_model(model: ModelProto, output_path: Union[str, Path]) -> Path:
        output_path = Path(output_path).with_suffix(".onnx")
        output_path.parent.mkdir(parents=True, exist_ok=True)
        onnx.save(model, str(output_path))
        logger.info("Custom ONNX model saved → %s", output_path)
        return output_path


# -----------------------------------------------------------------------------
# Convenience — Full pipeline
# -----------------------------------------------------------------------------


class ONNXPipeline:
    """End-to-end ONNX pipeline: export → quantise → validate → serve."""

    def __init__(self, opset: int = DEFAULT_OPSET):
        self.exporter = ONNXExporter(opset=opset)
        self._engine: Optional[ONNXRuntimeEngine] = None

    def export_pytorch(
        self,
        model: Any,
        sample_input: Any,
        output_dir: Union[str, Path],
        model_name: str = "model",
        quantize: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Export PyTorch model → ONNX → (optional quantisation)."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        fp32_path = output_dir / f"{model_name}.onnx"
        result: Dict[str, Any] = {"fp32_path": fp32_path}

        # Export
        onnx_path = self.exporter.from_pytorch(model, sample_input, fp32_path)
        result["onnx_path"] = onnx_path

        # Validate
        validator = ONNXValidator(onnx_path)
        result["check"] = validator.check_model()
        result["shapes"] = validator.infer_shapes()

        # Quantise
        if quantize:
            quantizer = ONNXQuantizer(onnx_path)
            if quantize == "fp16":
                result["quant_path"] = quantizer.quantize_fp16(
                    output_dir / f"{model_name}.fp16.onnx"
                )
            elif quantize == "int8":
                result["quant_path"] = quantizer.quantize_dynamic_int8(
                    output_dir / f"{model_name}.int8.onnx"
                )

        # Load engine
        self._engine = ONNXRuntimeEngine(onnx_path)
        result["provider"] = self._engine._provider

        return result

    def infer(self, inputs: np.ndarray) -> np.ndarray:
        if self._engine is None:
            raise RuntimeError("No ONNX model loaded. Call export_pytorch first.")
        return self._engine.infer_batch(inputs)
