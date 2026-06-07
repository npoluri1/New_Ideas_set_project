from __future__ import annotations

import logging
import time
from typing import Any, Dict

import numpy as np
from fastapi import APIRouter, HTTPException

from ..deep_learning import available_frameworks, get_device_info
from .models import (
    DeepLearningResponse,
    FrameworksResponse,
    JAXInferRequest,
    JAXTrainRequest,
    KerasInferRequest,
    KerasTrainRequest,
    ONNXInferRequest,
    ONNXOptimizeRequest,
    PyTorchExportRequest,
    PyTorchInferRequest,
    PyTorchTrainRequest,
    TensorFlowInferRequest,
    TensorFlowTrainRequest,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/deep-learning", tags=["deep-learning"])


def _get_framework(fw_name: str):
    avail = available_frameworks()
    if not avail.get(fw_name):
        raise HTTPException(status_code=503, detail=f"{fw_name} is not installed/available")
    return avail


@router.post("/pytorch/train", response_model=DeepLearningResponse)
async def pytorch_train(req: PyTorchTrainRequest):
    start = time.perf_counter()
    try:
        _get_framework("pytorch")
        from ..deep_learning.pytorch_module import PyTorchTrainer, DeviceManager
        from ..deep_learning.pytorch_module import CNNClassifier
        import torch
        import torch.nn as nn

        model = CNNClassifier(in_channels=req.in_channels, num_classes=req.num_classes)
        device_mgr = DeviceManager()
        criterion = nn.CrossEntropyLoss()
        optimizer = torch.optim.Adam(model.parameters(), lr=req.learning_rate)
        trainer = PyTorchTrainer(model, criterion, optimizer, device_mgr, use_amp=req.use_amp)

        dummy_x = torch.randn(req.batch_size, req.in_channels, 32, 32)
        dummy_y = torch.randint(0, req.num_classes, (req.batch_size,))
        from torch.utils.data import TensorDataset, DataLoader
        train_loader = DataLoader(TensorDataset(dummy_x, dummy_y), batch_size=req.batch_size)
        history = trainer.fit(train_loader, epochs=min(req.epochs, 2))

        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="pytorch", action="train", success=True,
            result=history, duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="pytorch", action="train", success=False,
            result={}, duration_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/pytorch/infer", response_model=DeepLearningResponse)
async def pytorch_infer(req: PyTorchInferRequest):
    start = time.perf_counter()
    try:
        _get_framework("pytorch")
        from ..deep_learning.pytorch_module import PyTorchInferenceEngine, DeviceManager
        import torch

        device_mgr = DeviceManager()
        from ..deep_learning.pytorch_module import CNNClassifier
        model = CNNClassifier(num_classes=10)
        engine = PyTorchInferenceEngine(model, device_mgr.device, use_fp16=req.use_fp16)

        input_tensor = torch.tensor(req.input_data, dtype=torch.float32)
        output = engine.predict(input_tensor)

        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="pytorch", action="infer", success=True,
            result={"output_shape": list(output.shape), "output": output.tolist()},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="pytorch", action="infer", success=False,
            result={}, duration_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/pytorch/export-onnx", response_model=DeepLearningResponse)
async def pytorch_export_onnx(req: PyTorchExportRequest):
    start = time.perf_counter()
    try:
        _get_framework("pytorch")
        from ..deep_learning.pytorch_module import CNNClassifier, ONNXExportMixin
        import torch

        class ExportableCNN(ONNXExportMixin, CNNClassifier):
            pass

        model = ExportableCNN(num_classes=10)
        sample_input = torch.randn(1, *req.input_shape)
        output_path = model.export_onnx(req.output_path, sample_input, use_fp16=req.use_fp16)

        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="pytorch", action="export-onnx", success=True,
            result={"output_path": str(output_path)},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="pytorch", action="export-onnx", success=False,
            result={}, duration_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/tensorflow/train", response_model=DeepLearningResponse)
async def tensorflow_train(req: TensorFlowTrainRequest):
    start = time.perf_counter()
    try:
        _get_framework("tensorflow")
        from ..deep_learning.tensorflow_module import TFKerasModelBuilder, TensorFlowTrainer
        import numpy as np

        if req.model_architecture == "mlp":
            model = TFKerasModelBuilder.mlp(
                input_dim=req.input_dim, num_classes=req.num_classes, learning_rate=req.learning_rate,
            )
        else:
            raise ValueError(f"Unsupported architecture: {req.model_architecture}")

        dummy_x = np.random.randn(32, req.input_dim).astype(np.float32)
        dummy_y = np.random.randint(0, req.num_classes, size=(32,))
        import tensorflow as tf
        train_ds = tf.data.Dataset.from_tensor_slices((dummy_x, dummy_y)).batch(req.batch_size)

        trainer = TensorFlowTrainer(model)
        history = trainer.fit(train_ds, epochs=min(req.epochs, 2))

        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="tensorflow", action="train", success=True,
            result={"history": {k: [float(v) for v in vals] for k, vals in history.history.items()}},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="tensorflow", action="train", success=False,
            result={}, duration_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/tensorflow/infer", response_model=DeepLearningResponse)
async def tensorflow_infer(req: TensorFlowInferRequest):
    start = time.perf_counter()
    try:
        _get_framework("tensorflow")
        import tensorflow as tf
        import numpy as np

        model = tf.keras.models.load_model(req.model_path)
        input_array = np.array(req.input_data, dtype=np.float32)
        output = model.predict(input_array)

        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="tensorflow", action="infer", success=True,
            result={"output_shape": list(output.shape), "output": output.tolist()},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="tensorflow", action="infer", success=False,
            result={}, duration_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/jax/train", response_model=DeepLearningResponse)
async def jax_train(req: JAXTrainRequest):
    start = time.perf_counter()
    try:
        _get_framework("jax")
        from ..deep_learning.jax_module import create_mlp, JAXTrainer, PRNGManager
        import numpy as np

        model = create_mlp(req.input_dim, req.hidden_dims, req.output_dim)
        rng = PRNGManager(42)
        params = model.init_params(rng.next(), np.random.randn(req.input_dim).astype(np.float32))
        trainer = JAXTrainer(model, lambda p, x, y: ((p, x, y), 0.0)[0], learning_rate=req.learning_rate)
        from ..deep_learning.jax_module import mse_loss

        trainer = JAXTrainer(model, lambda pred, target: mse_loss(pred, target), learning_rate=req.learning_rate)
        import jax.numpy as jnp

        dummy_x = jnp.array(np.random.randn(100, req.input_dim).astype(np.float32))
        dummy_y = jnp.array(np.random.randn(100, req.output_dim).astype(np.float32))

        params, history = trainer.fit(
            params, dummy_x, dummy_y, epochs=min(req.epochs, 2), batch_size=req.batch_size,
        )

        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="jax", action="train", success=True,
            result={"history": {k: [float(v) for v in vals] for k, vals in history.items()}},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="jax", action="train", success=False,
            result={}, duration_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/jax/infer", response_model=DeepLearningResponse)
async def jax_infer(req: JAXInferRequest):
    start = time.perf_counter()
    try:
        _get_framework("jax")
        from ..deep_learning.jax_module import JAXModel
        from functools import partial
        import jax.numpy as jnp

        def forward(params, x):
            h = jnp.dot(x, params.get("w0", jnp.array([[0.0]])))
            return h

        model = JAXModel(lambda rng, x: {"w0": jnp.zeros((len(req.input_data[0]), 2))}, forward)
        params = {k: jnp.array(v) if isinstance(v, list) else v for k, v in req.params.items()}
        x = jnp.array(req.input_data, dtype=jnp.float32)
        output = model.forward(params, x)

        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="jax", action="infer", success=True,
            result={"output": output.tolist()},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="jax", action="infer", success=False,
            result={}, duration_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/keras/train", response_model=DeepLearningResponse)
async def keras_train(req: KerasTrainRequest):
    start = time.perf_counter()
    try:
        _get_framework("keras")
        from ..deep_learning.keras_module import create_mlp, KerasTrainer
        import numpy as np

        model = create_mlp(input_dim=req.input_dim, hidden_units=req.hidden_units, num_classes=req.num_classes, learning_rate=req.learning_rate)
        trainer = KerasTrainer(model)

        dummy_x = np.random.randn(32, req.input_dim).astype(np.float32)
        dummy_y = np.random.randint(0, req.num_classes, size=(32,))
        history = trainer.fit(dummy_x, dummy_y, epochs=min(req.epochs, 2), batch_size=req.batch_size)

        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="keras", action="train", success=True,
            result={"history": {k: [float(v) for v in vals] for k, vals in history.history.items()}},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="keras", action="train", success=False,
            result={}, duration_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/keras/infer", response_model=DeepLearningResponse)
async def keras_infer(req: KerasInferRequest):
    start = time.perf_counter()
    try:
        _get_framework("keras")
        from ..deep_learning.keras_module import KerasModelSerializer
        import numpy as np

        model = KerasModelSerializer.load_keras(req.model_path)
        input_array = np.array(req.input_data, dtype=np.float32)
        output = model.predict(input_array)

        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="keras", action="infer", success=True,
            result={"output_shape": list(output.shape), "output": output.tolist()},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="keras", action="infer", success=False,
            result={}, duration_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/onnx/infer", response_model=DeepLearningResponse)
async def onnx_infer(req: ONNXInferRequest):
    start = time.perf_counter()
    try:
        _get_framework("onnx")
        from ..deep_learning.onnx_module import ONNXRuntimeEngine
        import numpy as np

        engine = ONNXRuntimeEngine(req.model_path)
        feed_dict = {k: np.array(v, dtype=np.float32) for k, v in req.inputs.items()}
        output = engine.infer(feed_dict)

        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="onnx", action="infer", success=True,
            result={k: v.tolist() for k, v in output.items()},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="onnx", action="infer", success=False,
            result={}, duration_ms=round(elapsed, 2), error=str(e),
        )


@router.post("/onnx/optimize", response_model=DeepLearningResponse)
async def onnx_optimize(req: ONNXOptimizeRequest):
    start = time.perf_counter()
    try:
        _get_framework("onnx")
        from ..deep_learning.onnx_module import ONNXQuantizer

        quantizer = ONNXQuantizer(req.model_path)
        if req.quant_type == "fp16":
            output_path = quantizer.quantize_fp16(req.output_path)
        elif req.quant_type in ("int8", "dynamic_int8"):
            output_path = quantizer.quantize_dynamic_int8(req.output_path)
        else:
            raise ValueError(f"Unsupported quant_type: {req.quant_type}")

        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="onnx", action="optimize", success=True,
            result={"output_path": str(output_path), "quant_type": req.quant_type},
            duration_ms=round(elapsed, 2),
        )
    except HTTPException:
        raise
    except Exception as e:
        elapsed = (time.perf_counter() - start) * 1000
        return DeepLearningResponse(
            framework="onnx", action="optimize", success=False,
            result={}, duration_ms=round(elapsed, 2), error=str(e),
        )


@router.get("/frameworks", response_model=FrameworksResponse)
async def list_frameworks():
    return FrameworksResponse(
        frameworks=available_frameworks(),
        device_info=get_device_info(),
    )
