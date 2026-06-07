"""
Keras 3 Module — multi-backend support (TensorFlow, JAX, PyTorch),
custom layers, training with callbacks, and model serialisation.

Real implementations for production Keras 3 workflows.
"""

from __future__ import annotations

import io
import json
import logging
import os
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

logger = logging.getLogger(__name__)

# -----------------------------------------------------------------------------
# Framework import with graceful fallback
# -----------------------------------------------------------------------------

_KERAS_AVAILABLE = False
_KERAS_IMPORT_ERR = ""
_KERAS_BACKEND: Optional[str] = None

try:
    import keras
    import keras.backend as K
    from keras import layers, models, optimizers, losses, metrics, callbacks, regularizers
    from keras.saving import save_model, load_model

    _KERAS_AVAILABLE = True
    _KERAS_BACKEND = keras.config.backend() if hasattr(keras.config, "backend") else "unknown"
except ImportError as _e:
    _KERAS_IMPORT_ERR = str(_e)

# -----------------------------------------------------------------------------
# Utility
# -----------------------------------------------------------------------------


def get_backend() -> Optional[str]:
    """Return the current Keras 3 backend name (``tensorflow``, ``jax``, ``torch``)."""
    return _KERAS_BACKEND


def set_backend(backend: str) -> None:
    """Switch Keras 3 backend if supported.

    Must be called **before** any Keras layers / models are constructed.
    """
    if not _KERAS_AVAILABLE:
        raise RuntimeError(f"Keras 3 not installed: {_KERAS_IMPORT_ERR}")

    valid = ("tensorflow", "jax", "torch")
    if backend not in valid:
        raise ValueError(f"Invalid backend '{backend}'. Choose from {valid}")

    os.environ["KERAS_BACKEND"] = backend
    keras.config.set_backend(backend)
    logger.info("Keras backend set to '%s'", backend)


# -----------------------------------------------------------------------------
# Custom Layers
# -----------------------------------------------------------------------------


class TransformerBlock(layers.Layer):
    """A single transformer encoder block (pre-norm architecture).

    Implements:
        MultiHeadSelfAttention → LayerNorm → FFN → LayerNorm
    """

    def __init__(
        self,
        embed_dim: int,
        num_heads: int,
        ff_dim: int,
        dropout_rate: float = 0.1,
        activation: str = "gelu",
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.embed_dim = embed_dim
        self.num_heads = num_heads
        self.ff_dim = ff_dim
        self.dropout_rate = dropout_rate

        self.attention = layers.MultiHeadAttention(
            num_heads=num_heads,
            key_dim=embed_dim // num_heads if embed_dim % num_heads == 0 else embed_dim,
            dropout=dropout_rate,
        )
        self.attention_norm = layers.LayerNormalization(epsilon=1e-6)

        self.ffn = models.Sequential([
            layers.Dense(ff_dim, activation=activation),
            layers.Dropout(dropout_rate),
            layers.Dense(embed_dim),
        ], name="ffn")
        self.ffn_norm = layers.LayerNormalization(epsilon=1e-6)

        self.dropout = layers.Dropout(dropout_rate)

    def call(self, inputs: Any, training: bool = False, mask: Optional[Any] = None) -> Any:
        # Self-attention with residual
        attn_out = self.attention(inputs, inputs, attention_mask=mask, training=training)
        attn_out = self.dropout(attn_out, training=training)
        x = self.attention_norm(inputs + attn_out)

        # FFN with residual
        ffn_out = self.ffn(x, training=training)
        ffn_out = self.dropout(ffn_out, training=training)
        return self.ffn_norm(x + ffn_out)

    def get_config(self) -> Dict[str, Any]:
        config = super().get_config()
        config.update({
            "embed_dim": self.embed_dim,
            "num_heads": self.num_heads,
            "ff_dim": self.ff_dim,
            "dropout_rate": self.dropout_rate,
        })
        return config


class SinusoidalPositionalEncoding(layers.Layer):
    """Sinusoidal positional encoding (no learnable parameters)."""

    def __init__(self, max_seq_len: int = 5000, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        self.max_seq_len = max_seq_len

    def build(self, input_shape: Any) -> None:
        self._pos_encoding = self._compute_encoding(input_shape[-1])
        super().build(input_shape)

    def _compute_encoding(self, d_model: int) -> Any:
        import keras.ops as ops
        positions = ops.arange(self.max_seq_len, dtype="float32")[:, None]
        div_term = ops.exp(
            ops.arange(0, d_model, 2, dtype="float32")
            * (-ops.log(10000.0) / d_model)
        )
        pe = ops.zeros((self.max_seq_len, d_model))
        pe = ops.slice_update(pe, (0, 0), ops.sin(positions * div_term))
        pe = ops.slice_update(pe, (0, 1), ops.cos(positions * div_term))
        return pe[None, :, :]  # (1, max_seq_len, d_model)

    def call(self, inputs: Any) -> Any:
        seq_len = inputs.shape[1]
        return inputs + self._pos_encoding[:, :seq_len, :]

    def get_config(self) -> Dict[str, Any]:
        config = super().get_config()
        config["max_seq_len"] = self.max_seq_len
        return config


class GradientAccumulator(layers.Layer):
    """Accumulate gradients over N mini-batches before applying an update.

    Usage::

        model = keras.Sequential([...])
        accumulator = GradientAccumulator(model, num_steps=4)
        for x, y in dataset:
            loss = accumulator.step(x, y)
            if accumulator.should_update:
                accumulator.apply_gradients()
    """

    def __init__(
        self,
        model: keras.Model,
        num_steps: int = 4,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.model = model
        self.num_steps = num_steps
        self._step_counter = keras.Variable(0, dtype="int32", trainable=False, name="accum_step")
        self._accumulated_grads: List[Any] = []
        self._accumulated_loss: Any = 0.0

    @property
    def should_update(self) -> bool:
        return int(self._step_counter) % self.num_steps == 0

    def step(self, x: Any, y: Any) -> Any:
        import keras.ops as ops

        with keras.GradientTape() as tape:
            pred = self.model(x, training=True)
            loss = self.model.compute_loss(x, y, pred)

        grads = tape.gradient(loss, self.model.trainable_weights)

        if not self._accumulated_grads:
            self._accumulated_grads = [ops.zeros_like(g) for g in grads]

        self._accumulated_grads = [
            ops.add(ag, g / self.num_steps)
            for ag, g in zip(self._accumulated_grads, grads)
        ]
        self._accumulated_loss += float(loss) / self.num_steps
        self._step_counter.assign_add(1)

        return loss

    def apply_gradients(self) -> float:
        self.model.optimizer.apply_gradients(
            zip(self._accumulated_grads, self.model.trainable_weights)
        )
        loss_val = float(self._accumulated_loss)

        import keras.ops as ops
        self._accumulated_grads = [ops.zeros_like(g) for g in self._accumulated_grads]
        self._accumulated_loss = 0.0

        return loss_val


# -----------------------------------------------------------------------------
# Multi-Backend Classifier (MLP)
# -----------------------------------------------------------------------------


class MultiBackendClassifier(keras.Model):
    """A multi-layer perceptron classifier that works across all Keras 3 backends.

    Demonstrates Keras 3 subclassing for backend-agnostic models.
    """

    def __init__(
        self,
        input_dim: int,
        hidden_units: Sequence[int] = (128, 64),
        num_classes: int = 10,
        dropout_rate: float = 0.2,
        l2_reg: float = 1e-4,
        **kwargs: Any,
    ) -> None:
        super().__init__(**kwargs)
        self.input_dim = input_dim
        self.num_classes = num_classes

        self.hidden_layers: List[layers.Layer] = []
        prev_dim = input_dim
        for units in hidden_units:
            block = models.Sequential([
                layers.Dense(
                    units,
                    activation="relu",
                    kernel_regularizer=regularizers.l2(l2_reg),
                ),
                layers.BatchNormalization(),
                layers.Dropout(dropout_rate),
            ])
            self.hidden_layers.append(block)
            prev_dim = units

        self.output_layer = layers.Dense(
            num_classes,
            activation="softmax",
            kernel_regularizer=regularizers.l2(l2_reg),
        )

    def call(self, inputs: Any, training: bool = False) -> Any:
        x = inputs
        for block in self.hidden_layers:
            x = block(x, training=training)
        return self.output_layer(x, training=training)

    def get_config(self) -> Dict[str, Any]:
        config = super().get_config()
        config.update({
            "input_dim": self.input_dim,
            "num_classes": self.num_classes,
        })
        return config


# -----------------------------------------------------------------------------
# Training with Callbacks
# -----------------------------------------------------------------------------


class KerasTrainer:
    """Training orchestration with custom callbacks for Keras 3 models.

    Provides:
      • Standard ``fit()`` wrapper
      • Custom metrics logging
      • Checkpointing
      • Early stopping
      • Model serialisation
    """

    def __init__(
        self,
        model: keras.Model,
        optimizer: Optional[keras.Optimizer] = None,
        loss: Optional[keras.Loss] = None,
        metrics_list: Optional[Sequence[keras.Metric]] = None,
    ) -> None:
        if not _KERAS_AVAILABLE:
            raise RuntimeError(f"Keras 3 not installed: {_KERAS_IMPORT_ERR}")

        self.model = model
        self.optimizer = optimizer or optimizers.Adam(learning_rate=1e-3)

        if loss is not None:
            self.model.compile(optimizer=self.optimizer, loss=loss, metrics=list(metrics_list or []))

    def fit(
        self,
        x: Any,
        y: Any,
        validation_data: Optional[Tuple[Any, Any]] = None,
        epochs: int = 10,
        batch_size: int = 32,
        callbacks: Optional[Sequence[callbacks.Callback]] = None,
        **kwargs: Any,
    ) -> keras.callbacks.History:
        if callbacks is None:
            callbacks = [
                callbacks.ReduceLROnPlateau(patience=3, factor=0.5, verbose=1),
                callbacks.EarlyStopping(patience=5, restore_best_weights=True, verbose=1),
            ]

        history = self.model.fit(
            x, y,
            validation_data=validation_data,
            epochs=epochs,
            batch_size=batch_size,
            callbacks=callbacks,
            **kwargs,
        )
        return history

    def evaluate(self, x: Any, y: Any, **kwargs: Any) -> Dict[str, float]:
        results = self.model.evaluate(x, y, return_dict=True, **kwargs)
        return dict(results)

    def predict(self, x: Any, **kwargs: Any) -> np.ndarray:
        return self.model.predict(x, **kwargs)


# -----------------------------------------------------------------------------
# Model Serialisation
# -----------------------------------------------------------------------------


class KerasModelSerializer:
    """Serialize / deserialize Keras 3 models in various formats.

    Supports:
      • ``.keras`` — native Keras 3 format
      • ``.h5`` — legacy HDF5 format
      • JSON + weights (safe for code review / cross-backend)
    """

    @staticmethod
    def save_keras(model: keras.Model, path: Union[str, Path]) -> Path:
        path = Path(path).with_suffix(".keras")
        path.parent.mkdir(parents=True, exist_ok=True)
        save_model(model, str(path))
        logger.info("Model saved (Keras format) → %s", path)
        return path

    @staticmethod
    def load_keras(path: Union[str, Path]) -> keras.Model:
        path = Path(path)
        model = load_model(str(path))
        logger.info("Model loaded from %s", path)
        return model

    @staticmethod
    def save_h5(model: keras.Model, path: Union[str, Path]) -> Path:
        path = Path(path).with_suffix(".h5")
        path.parent.mkdir(parents=True, exist_ok=True)
        model.save(str(path), save_format="h5")
        logger.info("Model saved (H5) → %s", path)
        return path

    @staticmethod
    def load_h5(path: Union[str, Path]) -> keras.Model:
        path = Path(path)
        model = load_model(str(path))
        logger.info("Model loaded from %s", path)
        return model

    @staticmethod
    def save_json(model: keras.Model, path: Union[str, Path]) -> Tuple[Path, Path]:
        """Save model architecture as JSON and weights as ``.weights.h5``.

        Returns:
            ``(json_path, weights_path)``.
        """
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)

        json_path = path.with_suffix(".json")
        weights_path = path.with_suffix(".weights.h5")

        json_config = model.to_json()
        json_path.write_text(json_config)
        model.save_weights(str(weights_path))

        logger.info("Model saved (JSON) → %s, (weights) → %s", json_path, weights_path)
        return json_path, weights_path

    @staticmethod
    def load_json(json_path: Union[str, Path], weights_path: Union[str, Path]) -> keras.Model:
        json_path = Path(json_path)
        weights_path = Path(weights_path)

        model = models.model_from_json(json_path.read_text())
        model.load_weights(str(weights_path))
        logger.info("Model loaded from %s + %s", json_path, weights_path)
        return model

    @staticmethod
    def to_onnx(model: keras.Model, output_path: Union[str, Path]) -> Path:
        """Export a Keras 3 model to ONNX format using the ``keras2onnx`` converter.

        Falls back to TF → ONNX if the backend is TensorFlow.
        """
        output_path = Path(output_path).with_suffix(".onnx")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        backend = get_backend()

        if backend == "tensorflow":
            import tf2onnx
            import tensorflow as tf
            spec = (tf.TensorSpec(model.input_shape, tf.float32, name="input"),)
            _, _ = tf2onnx.convert.from_keras(model, input_signature=spec, output_path=str(output_path))
        else:
            try:
                import keras2onnx
                onnx_model = keras2onnx.convert_keras(model, model.name)
                onnx.save_model(onnx_model, str(output_path))
            except ImportError:
                logger.error(
                    "keras2onnx not installed. Use TF backend and tf2onnx instead."
                )
                raise

        logger.info("Model exported to ONNX → %s", output_path)
        return output_path


# -----------------------------------------------------------------------------
# Convenience factories
# -----------------------------------------------------------------------------


def create_mlp(
    input_dim: int,
    hidden_units: Sequence[int] = (128, 64, 32),
    num_classes: int = 10,
    dropout_rate: float = 0.2,
    l2_reg: float = 1e-4,
    learning_rate: float = 1e-3,
) -> MultiBackendClassifier:
    """Factory: create a compiled ``MultiBackendClassifier``."""
    model = MultiBackendClassifier(
        input_dim=input_dim,
        hidden_units=hidden_units,
        num_classes=num_classes,
        dropout_rate=dropout_rate,
        l2_reg=l2_reg,
    )
    model.compile(
        optimizer=optimizers.Adam(learning_rate=learning_rate),
        loss=losses.SparseCategoricalCrossentropy(),
        metrics=["accuracy"],
    )
    return model


def create_transformer_classifier(
    vocab_size: int,
    max_seq_len: int = 128,
    embed_dim: int = 128,
    num_heads: int = 4,
    ff_dim: int = 256,
    num_blocks: int = 2,
    num_classes: int = 2,
    dropout_rate: float = 0.1,
    learning_rate: float = 1e-3,
) -> keras.Model:
    """Factory: create a transformer-based text classifier."""
    inputs = layers.Input(shape=(max_seq_len,), dtype="int32", name="tokens")
    x = layers.Embedding(vocab_size, embed_dim, mask_zero=True)(inputs)
    x = SinusoidalPositionalEncoding(max_seq_len)(x)

    for _ in range(num_blocks):
        x = TransformerBlock(embed_dim, num_heads, ff_dim, dropout_rate)(x)

    x = layers.GlobalAveragePooling1D()(x)
    x = layers.Dropout(dropout_rate)(x)
    outputs = layers.Dense(num_classes, activation="softmax")(x)

    model = keras.Model(inputs=inputs, outputs=outputs, name="transformer_classifier")
    model.compile(
        optimizer=optimizers.Adam(learning_rate=learning_rate),
        loss=losses.SparseCategoricalCrossentropy(),
        metrics=["accuracy"],
    )
    return model
