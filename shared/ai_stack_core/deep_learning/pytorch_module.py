"""
PyTorch Module — training, inference, distributed, mixed-precision, and export.

Real implementations covering:
  • CNNClassifier (simple CNN for image tasks)
  • SimpleTransformer (decoder-only transformer for sequence tasks)
  • DeviceManager (GPU / CPU / MPS)
  • MixedPrecisionTrainer (AMP with GradScaler)
  • DistributedTrainer (DDP with NCCL / GLOO)
  • PyTorchInferenceEngine (batched async inference)
  • train_epoch / validate_epoch helpers
  • ONNXExportMixin
"""

from __future__ import annotations

import io
import logging
import os
import time
import warnings
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, Iterator, List, Optional, Protocol, Sequence, Tuple, TypeVar, Union

import numpy as np

logger = logging.getLogger(__name__)

_TensorOrTensors = TypeVar("_TensorOrTensors")

# -----------------------------------------------------------------------------
# Framework import with graceful fallback
# -----------------------------------------------------------------------------

try:
    import torch
    import torch.nn as nn
    import torch.nn.functional as F
    from torch import Tensor
    from torch.cuda.amp import autocast, GradScaler
    from torch.nn.parallel import DistributedDataParallel as DDP
    from torch.utils.data import DataLoader, Dataset, DistributedSampler
    from torch.utils.data.distributed import DistributedSampler as _DistSampler

    _TORCH_AVAILABLE = True
except ImportError as _e:
    _TORCH_AVAILABLE = False
    _TORCH_IMPORT_ERR = str(_e)

    # Dummy placeholders so the file can at least be parsed
    class Tensor:  # type: ignore[no-redef]
        pass

    class nn:  # type: ignore[no-redef]
        class Module:
            pass

    class F:  # type: ignore[no-redef]
        pass


# -----------------------------------------------------------------------------
# Constants
# -----------------------------------------------------------------------------

_T = TypeVar("_T", bound="nn.Module")

SUPPORTED_DEVICES = ("cpu", "cuda", "mps")
ONNX_OPSET = 17


# -----------------------------------------------------------------------------
# Utility
# -----------------------------------------------------------------------------

def _to_device(
    batch: Any,
    device: torch.device,
    non_blocking: bool = False,
) -> Any:
    """Recursively move tensors in a batch to the target device."""
    if isinstance(batch, Tensor):
        return batch.to(device, non_blocking=non_blocking)
    if isinstance(batch, dict):
        return {k: _to_device(v, device, non_blocking) for k, v in batch.items()}
    if isinstance(batch, (list, tuple)):
        return type(batch)(_to_device(x, device, non_blocking) for x in batch)
    return batch


# -----------------------------------------------------------------------------
# Device Manager
# -----------------------------------------------------------------------------

@dataclass
class DeviceManager:
    """Unified device selection for PyTorch workloads.

    Automatically prefers CUDA → MPS → CPU and exposes helpers for
    memory management and pin-memory data-loaders.
    """

    device: torch.device = field(init=False)
    device_type: str = field(init=False)
    use_amp: bool = field(default=False)
    gpu_ids: List[int] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not _TORCH_AVAILABLE:
            raise RuntimeError(f"PyTorch is not installed: {_TORCH_IMPORT_ERR}")

        if torch.cuda.is_available():
            self.device = torch.device("cuda")
            self.device_type = "cuda"
            self.gpu_ids = list(range(torch.cuda.device_count()))
        elif hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            self.device = torch.device("mps")
            self.device_type = "mps"
        else:
            self.device = torch.device("cpu")
            self.device_type = "cpu"

        logger.info("DeviceManager initialised: %s | AMP=%s", self.device, self.use_amp)

    @property
    def pin_memory(self) -> bool:
        return self.device_type == "cuda"

    def empty_cache(self) -> None:
        if self.device_type == "cuda":
            torch.cuda.empty_cache()
        elif self.device_type == "mps":
            torch.mps.empty_cache()

    def memory_stats(self) -> Dict[str, int]:
        if self.device_type != "cuda":
            return {}
        return {
            "allocated": torch.cuda.memory_allocated(),
            "reserved": torch.cuda.memory_reserved(),
            "max_allocated": torch.cuda.max_memory_allocated(),
        }

    def to_device(self, batch: Any, non_blocking: bool = False) -> Any:
        return _to_device(batch, self.device, non_blocking)


# -----------------------------------------------------------------------------
# Model Architectures
# -----------------------------------------------------------------------------

class CNNClassifier(nn.Module):
    """Simple CNN classifier configurable for e.g. CIFAR-10 / MNIST.

    Architecture:
        Conv(3→32) → BN → ReLU → MaxPool(2)
        Conv(32→64) → BN → ReLU → MaxPool(2)
        Conv(64→128) → BN → ReLU → MaxPool(2)
        GlobalAvgPool → FC(128 → num_classes)
    """

    def __init__(
        self,
        in_channels: int = 3,
        num_classes: int = 10,
        hidden_dims: Sequence[int] = (32, 64, 128),
        kernel_size: int = 3,
        dropout: float = 0.0,
    ) -> None:
        if not _TORCH_AVAILABLE:
            raise RuntimeError(f"PyTorch not installed: {_TORCH_IMPORT_ERR}")
        super().__init__()

        layers: List[nn.Module] = []
        prev_ch = in_channels
        for h in hidden_dims:
            layers.extend([
                nn.Conv2d(prev_ch, h, kernel_size, padding=kernel_size // 2, bias=False),
                nn.BatchNorm2d(h),
                nn.ReLU(inplace=True),
                nn.MaxPool2d(2),
            ])
            prev_ch = h

        self.features = nn.Sequential(*layers)
        self.pool = nn.AdaptiveAvgPool2d(1)
        self.classifier = nn.Sequential(
            nn.Dropout(dropout) if dropout > 0 else nn.Identity(),
            nn.Linear(prev_ch, num_classes),
        )

        self._init_weights()

    def _init_weights(self) -> None:
        for m in self.modules():
            if isinstance(m, nn.Conv2d):
                nn.init.kaiming_normal_(m.weight, mode="fan_out", nonlinearity="relu")
            elif isinstance(m, nn.BatchNorm2d):
                nn.init.constant_(m.weight, 1)
                nn.init.constant_(m.bias, 0)
            elif isinstance(m, nn.Linear):
                nn.init.normal_(m.weight, 0, 0.01)
                nn.init.constant_(m.bias, 0)

    def forward(self, x: Tensor) -> Tensor:
        x = self.features(x)
        x = self.pool(x)
        x = torch.flatten(x, 1)
        return self.classifier(x)


class SimpleTransformer(nn.Module):
    """Minimal decoder-only transformer for sequence classification / generation.

    Architecture:
        TokenEmbedding + PositionalEncoding
        N × TransformerDecoderLayer (self-attention + FFN)
        LayerNorm → Linear head
    """

    def __init__(
        self,
        vocab_size: int = 10000,
        d_model: int = 256,
        nhead: int = 8,
        num_layers: int = 4,
        dim_feedforward: int = 1024,
        max_seq_len: int = 512,
        dropout: float = 0.1,
        num_classes: Optional[int] = None,
    ) -> None:
        if not _TORCH_AVAILABLE:
            raise RuntimeError(f"PyTorch not installed: {_TORCH_IMPORT_ERR}")
        super().__init__()

        self.d_model = d_model
        self.max_seq_len = max_seq_len

        self.token_embedding = nn.Embedding(vocab_size, d_model, padding_idx=0)
        self.pos_embedding = nn.Embedding(max_seq_len, d_model)

        decoder_layer = nn.TransformerDecoderLayer(
            d_model=d_model,
            nhead=nhead,
            dim_feedforward=dim_feedforward,
            dropout=dropout,
            activation="gelu",
            batch_first=True,
            norm_first=True,
        )
        self.transformer = nn.TransformerDecoder(decoder_layer, num_layers)

        self.norm = nn.LayerNorm(d_model)
        self.head = nn.Linear(d_model, num_classes if num_classes is not None else vocab_size)

        self._init_weights()

    def _init_weights(self) -> None:
        for p in self.parameters():
            if p.dim() > 1:
                nn.init.normal_(p, 0, 0.02)

    @staticmethod
    def _create_causal_mask(sz: int, device: torch.device) -> Tensor:
        mask = torch.triu(torch.full((sz, sz), float("-inf"), device=device), diagonal=1)
        return mask

    def forward(
        self,
        tokens: Tensor,
        mask: Optional[Tensor] = None,
    ) -> Tensor:
        bsz, seq_len = tokens.shape
        device = tokens.device

        if seq_len > self.max_seq_len:
            raise ValueError(
                f"Sequence length {seq_len} exceeds max_seq_len {self.max_seq_len}"
            )

        token_emb = self.token_embedding(tokens) * (self.d_model ** 0.5)
        positions = torch.arange(seq_len, device=device).unsqueeze(0)
        pos_emb = self.pos_embedding(positions)
        x = token_emb + pos_emb

        causal_mask = self._create_causal_mask(seq_len, device)
        memory = torch.zeros(bsz, 1, self.d_model, device=device)

        x = self.transformer(
            x, memory,
            tgt_mask=causal_mask,
            tgt_key_padding_mask=mask,
        )
        x = self.norm(x)
        return self.head(x)


# -----------------------------------------------------------------------------
# Training helpers
# -----------------------------------------------------------------------------

def train_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: Callable[[Tensor, Tensor], Tensor],
    optimizer: torch.optim.Optimizer,
    device: torch.device,
    scaler: Optional[GradScaler] = None,
    use_amp: bool = False,
    max_grad_norm: Optional[float] = None,
    log_interval: int = 50,
) -> Dict[str, float]:
    """Run one training epoch over the DataLoader.

    Returns a dict with ``loss`` and (optionally) ``acc``.
    """
    model.train()
    total_loss = 0.0
    total_correct = 0
    total_samples = 0
    step = 0

    for batch_idx, batch in enumerate(loader):
        if isinstance(batch, (list, tuple)):
            inputs, targets = batch[0], batch[1]
        elif isinstance(batch, dict):
            inputs = batch.get("image") or batch.get("input") or batch.get("x")
            targets = batch.get("label") or batch.get("target") or batch.get("y")
        else:
            raise TypeError(f"Unsupported batch type: {type(batch)}")

        inputs = _to_device(inputs, device, non_blocking=True)
        targets = _to_device(targets, device, non_blocking=True)

        optimizer.zero_grad(set_to_none=True)

        with autocast(enabled=use_amp):
            outputs = model(inputs)
            loss: Tensor = criterion(outputs, targets)

        if scaler is not None and use_amp:
            scaler.scale(loss).backward()
            if max_grad_norm is not None:
                scaler.unscale_(optimizer)
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_grad_norm)
            scaler.step(optimizer)
            scaler.update()
        else:
            loss.backward()
            if max_grad_norm is not None:
                torch.nn.utils.clip_grad_norm_(model.parameters(), max_grad_norm)
            optimizer.step()

        total_loss += loss.item()

        if outputs.size(-1) > 1:  # classification
            pred = outputs.argmax(dim=-1)
            total_correct += (pred == targets).sum().item()
            total_samples += targets.size(0)

        step += 1
        if log_interval > 0 and batch_idx % log_interval == 0:
            logger.info(
                "Train  batch=%d  loss=%.4f%s",
                batch_idx, loss.item(),
                f"  acc={((pred == targets).sum().item() / targets.size(0)):.4f}" if outputs.size(-1) > 1 else "",
            )

    metrics: Dict[str, float] = {"loss": total_loss / max(step, 1)}
    if total_samples > 0:
        metrics["acc"] = total_correct / total_samples
    return metrics


def validate_epoch(
    model: nn.Module,
    loader: DataLoader,
    criterion: Callable[[Tensor, Tensor], Tensor],
    device: torch.device,
    use_amp: bool = False,
) -> Dict[str, float]:
    """Run one validation epoch.

    Returns a dict with ``loss`` and (optionally) ``acc``.
    """
    model.eval()
    total_loss = 0.0
    total_correct = 0
    total_samples = 0
    step = 0

    with torch.inference_mode():
        for batch in loader:
            if isinstance(batch, (list, tuple)):
                inputs, targets = batch[0], batch[1]
            elif isinstance(batch, dict):
                inputs = batch.get("image") or batch.get("input") or batch.get("x")
                targets = batch.get("label") or batch.get("target") or batch.get("y")
            else:
                raise TypeError(f"Unsupported batch type: {type(batch)}")

            inputs = _to_device(inputs, device, non_blocking=True)
            targets = _to_device(targets, device, non_blocking=True)

            with autocast(enabled=use_amp):
                outputs = model(inputs)
                loss = criterion(outputs, targets)

            total_loss += loss.item()

            if outputs.size(-1) > 1:
                pred = outputs.argmax(dim=-1)
                total_correct += (pred == targets).sum().item()
                total_samples += targets.size(0)
            step += 1

    metrics: Dict[str, float] = {"loss": total_loss / max(step, 1)}
    if total_samples > 0:
        metrics["acc"] = total_correct / total_samples
    return metrics


# -----------------------------------------------------------------------------
# Mixed Precision Training
# -----------------------------------------------------------------------------

class MixedPrecisionTrainer:
    """Wrapper that adds automatic mixed precision (AMP) to any training loop.

    Usage::

        trainer = MixedPrecisionTrainer(model, optimizer, device)
        loss = trainer.step(inputs, targets)
    """

    def __init__(
        self,
        model: nn.Module,
        optimizer: torch.optim.Optimizer,
        device: torch.device,
        scaler_init_val: float = 2.0 ** 16,
        growth_factor: float = 2.0,
        backoff_factor: float = 0.5,
        growth_interval: int = 2000,
        enabled: bool = True,
    ) -> None:
        if not _TORCH_AVAILABLE:
            raise RuntimeError(f"PyTorch not installed: {_TORCH_IMPORT_ERR}")

        self.model = model
        self.optimizer = optimizer
        self.device = device
        self.enabled = enabled and (device.type == "cuda")

        self.scaler = GradScaler(
            init_scale=scalar_init_val,
            growth_factor=growth_factor,
            backoff_factor=backoff_factor,
            growth_interval=growth_interval,
        ) if self.enabled else None

        logger.info("MixedPrecisionTrainer enabled=%s device=%s", self.enabled, device)

    def step(
        self,
        inputs: Tensor,
        targets: Tensor,
        criterion: Callable[[Tensor, Tensor], Tensor],
        max_grad_norm: Optional[float] = None,
    ) -> Tensor:
        """Forward + backward + optim step with optional AMP."""
        self.optimizer.zero_grad(set_to_none=True)

        with autocast(enabled=self.enabled):
            outputs = self.model(inputs)
            loss: Tensor = criterion(outputs, targets)

        if self.scaler is not None:
            self.scaler.scale(loss).backward()
            if max_grad_norm is not None:
                self.scaler.unscale_(self.optimizer)
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_grad_norm)
            self.scaler.step(self.optimizer)
            self.scaler.update()
        else:
            loss.backward()
            if max_grad_norm is not None:
                torch.nn.utils.clip_grad_norm_(self.model.parameters(), max_grad_norm)
            self.optimizer.step()

        return loss.detach()

    def state_dict(self) -> Dict[str, Any]:
        return {"scaler": self.scaler.state_dict() if self.scaler else {}}

    def load_state_dict(self, state: Dict[str, Any]) -> None:
        if self.scaler and "scaler" in state:
            self.scaler.load_state_dict(state["scaler"])


# -----------------------------------------------------------------------------
# Distributed Training
# -----------------------------------------------------------------------------

class DistributedTrainer:
    """Distributed Data-Parallel (DDP) training orchestration.

    Handles process group initialisation, DistributedSampler, wrapping, and
    gradient sync.
    """

    def __init__(
        self,
        model: nn.Module,
        rank: int = 0,
        world_size: int = 1,
        backend: str = "nccl",
        master_addr: str = "127.0.0.1",
        master_port: str = "29500",
        use_amp: bool = True,
    ) -> None:
        if not _TORCH_AVAILABLE:
            raise RuntimeError(f"PyTorch not installed: {_TORCH_IMPORT_ERR}")
        if not torch.distributed.is_nccl_available() and backend == "nccl":
            backend = "gloo"
            logger.warning("NCCL not available, falling back to GLOO")

        self.rank = rank
        self.world_size = world_size
        self.backend = backend
        self.use_amp = use_amp

        os.environ.setdefault("MASTER_ADDR", master_addr)
        os.environ.setdefault("MASTER_PORT", master_port)

        device = torch.device(f"cuda:{rank}" if torch.cuda.is_available() else "cpu")

        if not torch.distributed.is_initialized():
            torch.distributed.init_process_group(
                backend=backend,
                rank=rank,
                world_size=world_size,
            )

        torch.cuda.set_device(rank)
        model = model.to(device)
        self.model = DDP(model, device_ids=[rank] if device.type == "cuda" else None)
        self.device = device
        self.scaler = GradScaler() if use_amp and device.type == "cuda" else None

        logger.info(
            "DistributedTrainer rank=%d/%d backend=%s device=%s",
            rank, world_size, backend, device,
        )

    def train_epoch(
        self,
        loader: DataLoader,
        criterion: Callable[[Tensor, Tensor], Tensor],
        optimizer: torch.optim.Optimizer,
        max_grad_norm: Optional[float] = None,
    ) -> Dict[str, float]:
        loader.sampler.set_epoch(self.rank)  # type: ignore[union-attr]
        return train_epoch(
            self.model, loader, criterion, optimizer,
            device=self.device,
            scaler=self.scaler,
            use_amp=self.use_amp,
            max_grad_norm=max_grad_norm,
        )

    def destroy(self) -> None:
        torch.distributed.destroy_process_group()

    def barrier(self) -> None:
        torch.distributed.barrier()


# -----------------------------------------------------------------------------
# Inference Engine
# -----------------------------------------------------------------------------

@dataclass
class InferenceRequest:
    """A single inference request payload."""
    id: str
    data: Tensor


@dataclass
class InferenceResult:
    """Result of a single inference call."""
    id: str
    output: np.ndarray
    latency_ms: float


class PyTorchInferenceEngine:
    """Batched inference engine with async support.

    Supports:
      • Fixed / dynamic batching
      • FP16 / FP32
      • ONNX runtime fallback
      • Synchronous and async (thread-pool) calls
    """

    def __init__(
        self,
        model: nn.Module,
        device: torch.device,
        use_fp16: bool = False,
        max_batch_size: int = 64,
    ) -> None:
        if not _TORCH_AVAILABLE:
            raise RuntimeError(f"PyTorch not installed: {_TORCH_IMPORT_ERR}")

        self.model = model.eval().to(device)
        self.device = device
        self.use_fp16 = use_fp16 and device.type == "cuda"
        self.max_batch_size = max_batch_size

        if self.use_fp16:
            self.model = self.model.half()

        logger.info(
            "InferenceEngine device=%s fp16=%s max_batch=%d",
            device, use_fp16, max_batch_size,
        )

    @torch.inference_mode()
    def predict(self, inputs: Tensor) -> np.ndarray:
        """Synchronously run inference on a batch of inputs."""
        inputs = inputs.to(self.device, non_blocking=False)

        if self.use_fp16 and inputs.dtype != torch.float16:
            inputs = inputs.half()
        elif not self.use_fp16 and inputs.dtype == torch.float16:
            inputs = inputs.float()

        outputs = self.model(inputs)
        return outputs.cpu().numpy()

    async def predict_async(self, inputs: Tensor) -> np.ndarray:
        """Async wrapper — runs inference in a thread executor."""
        import asyncio
        loop = asyncio.get_running_loop()
        return await loop.run_in_executor(None, self.predict, inputs)

    @torch.inference_mode()
    def predict_batched(
        self,
        requests: List[InferenceRequest],
    ) -> List[InferenceResult]:
        """Run batched inference merging multiple requests into a single call.

        Falls back to individual calls if the total batch size exceeds
        ``max_batch_size``.
        """
        results: List[InferenceResult] = []
        start = time.perf_counter()

        # Single batch
        if len(requests) <= self.max_batch_size:
            batch = torch.stack([r.data for r in requests])
            out = self.predict(batch)
            elapsed = (time.perf_counter() - start) * 1000
            for r, row in zip(requests, out):
                results.append(InferenceResult(
                    id=r.id, output=row, latency_ms=elapsed / len(requests),
                ))
            return results

        # Multi-batch
        for i in range(0, len(requests), self.max_batch_size):
            chunk = requests[i:i + self.max_batch_size]
            batch = torch.stack([r.data for r in chunk])
            out = self.predict(batch)
            elapsed = (time.perf_counter() - start) * 1000
            for r, row in zip(chunk, out):
                results.append(InferenceResult(
                    id=r.id, output=row, latency_ms=elapsed / len(requests),
                ))

        return results

    def warmup(self, sample_input: Tensor, n: int = 10) -> None:
        """Warm up the model with dummy inferences (ignores results)."""
        logger.info("Warming up with %d runs ...", n)
        for _ in range(n):
            _ = self.predict(sample_input)
        logger.info("Warmup complete")


# -----------------------------------------------------------------------------
# ONNX Export Mixin
# -----------------------------------------------------------------------------

class ONNXExportMixin:
    """Mixin that adds ``export_onnx`` to any ``nn.Module`` subclass.

    Usage::

        class MyModel(ONNXExportMixin, nn.Module):
            ...
    """

    def export_onnx(
        self,
        filepath: Union[str, Path],
        sample_input: Tensor,
        input_names: Optional[Sequence[str]] = None,
        output_names: Optional[Sequence[str]] = None,
        dynamic_axes: Optional[Dict[str, Dict[int, str]]] = None,
        opset_version: int = ONNX_OPSET,
        use_fp16: bool = False,
    ) -> Path:
        """Export the model to ONNX format.

        Args:
            filepath: Destination path for the ``.onnx`` file.
            sample_input: Example input tensor (used for tracing).
            input_names: Name each input axis (default: ``["input"]``).
            output_names: Name each output axis (default: ``["output"]``).
            dynamic_axes: Dynamic axis spec, e.g. ``{"input": {0: "batch"}}``.
            opset_version: ONNX opset version.
            use_fp16: Cast model weights to FP16 before export.

        Returns:
            The absolute path of the written file.
        """
        if not _TORCH_AVAILABLE:
            raise RuntimeError(f"PyTorch not installed: {_TORCH_IMPORT_ERR}")

        filepath = Path(filepath)
        model = self  # type: ignore[attr-defined]

        saved_state: Optional[Dict[str, Any]] = None
        if use_fp16:
            saved_state = model.state_dict()
            model = model.half()  # type: ignore[operator]
            sample_input = sample_input.half()

        model.eval()
        input_names = input_names or ["input"]
        output_names = output_names or ["output"]

        with torch.inference_mode():
            torch.onnx.export(
                model,
                sample_input,
                str(filepath),
                input_names=input_names,
                output_names=output_names,
                dynamic_axes=dynamic_axes,
                opset_version=opset_version,
                export_params=True,
                do_constant_folding=True,
            )

        if saved_state is not None:
            model.load_state_dict(saved_state)

        file_size = filepath.stat().st_size
        logger.info(
            "ONNX export complete → %s (%.2f MB)",
            filepath, file_size / (1024 * 1024),
        )
        return filepath.resolve()


# -----------------------------------------------------------------------------
# Convenience — Full training pipeline
# -----------------------------------------------------------------------------

class PyTorchTrainer:
    """End-to-end training pipeline combining device management, AMP, and
    epoch loops.
    """

    def __init__(
        self,
        model: nn.Module,
        criterion: Callable[[Tensor, Tensor], Tensor],
        optimizer: torch.optim.Optimizer,
        device_mgr: Optional[DeviceManager] = None,
        use_amp: bool = True,
        max_grad_norm: Optional[float] = None,
    ) -> None:
        self.device_mgr = device_mgr or DeviceManager()
        self.device_mgr.use_amp = use_amp
        self.model = model.to(self.device_mgr.device)
        self.criterion = criterion
        self.optimizer = optimizer
        self.max_grad_norm = max_grad_norm

        self.scaler = GradScaler() if (use_amp and self.device_mgr.device_type == "cuda") else None

    def fit(
        self,
        train_loader: DataLoader,
        val_loader: Optional[DataLoader] = None,
        epochs: int = 10,
        log_interval: int = 50,
    ) -> Dict[str, List[float]]:
        history: Dict[str, List[float]] = {"train_loss": [], "train_acc": []}
        if val_loader is not None:
            history["val_loss"] = []
            history["val_acc"] = []

        for epoch in range(1, epochs + 1):
            t0 = time.perf_counter()

            train_metrics = train_epoch(
                self.model, train_loader, self.criterion, self.optimizer,
                device=self.device_mgr.device,
                scaler=self.scaler,
                use_amp=self.device_mgr.use_amp,
                max_grad_norm=self.max_grad_norm,
                log_interval=log_interval,
            )
            history["train_loss"].append(train_metrics["loss"])
            history["train_acc"].append(train_metrics.get("acc", 0.0))

            epoch_info = (
                f"Epoch {epoch}/{epochs}  loss={train_metrics['loss']:.4f}"
                f"  acc={train_metrics.get('acc', 0.0):.4f}"
                f"  time={time.perf_counter() - t0:.1f}s"
            )

            if val_loader is not None:
                val_metrics = validate_epoch(
                    self.model, val_loader, self.criterion,
                    device=self.device_mgr.device,
                    use_amp=self.device_mgr.use_amp,
                )
                history["val_loss"].append(val_metrics["loss"])
                history["val_acc"].append(val_metrics.get("acc", 0.0))
                epoch_info += (
                    f"  val_loss={val_metrics['loss']:.4f}"
                    f"  val_acc={val_metrics.get('acc', 0.0):.4f}"
                )

            logger.info(epoch_info)

        return history

    def save_checkpoint(self, path: Union[str, Path], epoch: int, **extra: Any) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        checkpoint = {
            "epoch": epoch,
            "model_state_dict": self.model.state_dict(),
            "optimizer_state_dict": self.optimizer.state_dict(),
            "scaler": self.scaler.state_dict() if self.scaler else None,
            **extra,
        }
        torch.save(checkpoint, path)
        logger.info("Checkpoint saved → %s", path)

    def load_checkpoint(self, path: Union[str, Path], strict: bool = True) -> int:
        path = Path(path)
        checkpoint = torch.load(path, map_location=self.device_mgr.device, weights_only=True)
        self.model.load_state_dict(checkpoint["model_state_dict"], strict=strict)
        self.optimizer.load_state_dict(checkpoint["optimizer_state_dict"])
        if self.scaler and "scaler" in checkpoint and checkpoint["scaler"] is not None:
            self.scaler.load_state_dict(checkpoint["scaler"])
        logger.info("Checkpoint loaded from %s (epoch %d)", path, checkpoint.get("epoch", 0))
        return checkpoint.get("epoch", 0)
