"""
Deep Learning Module - Unified interface across PyTorch, TensorFlow, JAX, Keras 3, and ONNX.

Provides a consistent API for model training, inference, export, and optimization
across all major deep learning frameworks.
"""

from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any

logger = logging.getLogger(__name__)

_FRAMEWORKS: dict[str, bool] = {}

# -- PyTorch ------------------------------------------------------------------
try:
    import torch  # noqa: F401
    _FRAMEWORKS["pytorch"] = True
except ImportError:
    _FRAMEWORKS["pytorch"] = False

if _FRAMEWORKS["pytorch"]:
    from .pytorch_module import (
        DeviceManager,
        MixedPrecisionTrainer,
        DistributedTrainer,
        CNNClassifier,
        SimpleTransformer,
        PyTorchInferenceEngine,
        ONNXExportMixin as _PyTorchONNXExportMixin,
        train_epoch,
        validate_epoch,
    )
else:
    logger.warning("PyTorch not available — pytorch_module stubs unreachable")

# -- TensorFlow ---------------------------------------------------------------
try:
    import tensorflow as tf  # noqa: F401
    _FRAMEWORKS["tensorflow"] = True
except ImportError:
    _FRAMEWORKS["tensorflow"] = False

if _FRAMEWORKS["tensorflow"]:
    from .tensorflow_module import (
        TFKerasModelBuilder,
        TFDatasetPipeline,
        TFServingExporter,
        TFLiteConverter,
        TFDistributedStrategy,
    )
else:
    logger.warning("TensorFlow not available — tensorflow_module stubs unreachable")

# -- JAX ---------------------------------------------------------------------
try:
    import jax  # noqa: F401
    _FRAMEWORKS["jax"] = True
except ImportError:
    _FRAMEWORKS["jax"] = False

if _FRAMEWORKS["jax"]:
    from .jax_module import (
        JAXModel,
        JAXTrainer,
        PRNGManager,
        linear_regression_loss,
        mse_loss,
        binary_cross_entropy_loss,
    )
else:
    logger.warning("JAX not available — jax_module stubs unreachable")

# -- Keras 3 ------------------------------------------------------------------
try:
    import keras  # noqa: F401
    _FRAMEWORKS["keras"] = True
except ImportError:
    _FRAMEWORKS["keras"] = False

if _FRAMEWORKS["keras"]:
    from .keras_module import (
        MultiBackendClassifier,
        TransformerBlock,
        GradientAccumulator,
        KerasModelSerializer,
        create_mlp,
    )
else:
    logger.warning("Keras 3 not available — keras_module stubs unreachable")

# -- ONNX --------------------------------------------------------------------
try:
    import onnx  # noqa: F401
    import onnxruntime  # noqa: F401
    _FRAMEWORKS["onnx"] = True
except ImportError:
    _FRAMEWORKS["onnx"] = False

if _FRAMEWORKS["onnx"]:
    from .onnx_module import (
        ONNXExporter,
        ONNXRuntimeEngine,
        ONNXQuantizer,
        ONNXValidator,
        CustomOpRegistry,
    )
else:
    logger.warning("ONNX / ONNX Runtime not available — onnx_module stubs unreachable")

# -- Public API ---------------------------------------------------------------

__all__ = [
    # PyTorch
    "DeviceManager",
    "MixedPrecisionTrainer",
    "DistributedTrainer",
    "CNNClassifier",
    "SimpleTransformer",
    "PyTorchInferenceEngine",
    "train_epoch",
    "validate_epoch",
    # TensorFlow
    "TFKerasModelBuilder",
    "TFDatasetPipeline",
    "TFServingExporter",
    "TFLiteConverter",
    "TFDistributedStrategy",
    # JAX
    "JAXModel",
    "JAXTrainer",
    "PRNGManager",
    "linear_regression_loss",
    "mse_loss",
    "binary_cross_entropy_loss",
    # Keras 3
    "MultiBackendClassifier",
    "TransformerBlock",
    "GradientAccumulator",
    "KerasModelSerializer",
    "create_mlp",
    # ONNX
    "ONNXExporter",
    "ONNXRuntimeEngine",
    "ONNXQuantizer",
    "ONNXValidator",
    "CustomOpRegistry",
    # metadata
    "available_frameworks",
    "get_device_info",
]


def available_frameworks() -> dict[str, bool]:
    """Return a dict mapping framework name → whether it is installed."""
    return dict(_FRAMEWORKS)


def get_device_info() -> dict[str, Any]:
    """Return a dict describing the available hardware accelerators."""
    info: dict[str, Any] = {}

    if _FRAMEWORKS.get("pytorch"):
        import torch
        info["torch_cuda"] = torch.cuda.is_available()
        info["torch_cuda_count"] = torch.cuda.device_count() if torch.cuda.is_available() else 0
        info["torch_cuda_device"] = torch.cuda.get_device_name(0) if torch.cuda.is_available() else None
        info["torch_mps"] = getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available()
        info["torch_version"] = torch.__version__

    if _FRAMEWORKS.get("tensorflow"):
        import tensorflow as tf
        info["tf_gpu"] = len(tf.config.list_physical_devices("GPU")) > 0
        info["tf_gpu_count"] = len(tf.config.list_physical_devices("GPU"))
        info["tf_version"] = tf.__version__

    if _FRAMEWORKS.get("jax"):
        import jax
        info["jax_backend"] = jax.default_backend()
        info["jax_version"] = jax.__version__
        try:
            from jax.lib import xla_bridge
            info["jax_platform"] = xla_bridge.get_backend().platform
        except Exception:
            info["jax_platform"] = "unknown"

    if _FRAMEWORKS.get("onnx"):
        import onnxruntime
        info["onnxruntime_version"] = onnxruntime.__version__
        info["onnxruntime_providers"] = onnxruntime.get_available_providers()

    return info
