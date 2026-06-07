"""
TensorFlow Module — Keras model building, TF Dataset pipeline, TF Serving export,
TFLite conversion, and distributed strategy support.

Real implementations for production ML pipelines.
"""

from __future__ import annotations

import io
import json
import logging
import os
import shutil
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

_TF_AVAILABLE = False
_TF_IMPORT_ERR = ""

try:
    import tensorflow as tf
    from tensorflow import keras
    from tensorflow.python.framework.convert_to_constants import (
        convert_variables_to_constants_v2 as _tf_freeze,
    )

    _TF_AVAILABLE = True
    _TF_MAJOR = int(tf.__version__.split(".")[0])
except ImportError as _e:
    _TF_IMPORT_ERR = str(_e)

# -----------------------------------------------------------------------------
# TFKerasModelBuilder
# -----------------------------------------------------------------------------


class TFKerasModelBuilder:
    """Factory to build common Keras model architectures.

    Provides classmethod constructors for MLP, CNN, and LSTM models.
    All returned models are compiled and ready for ``fit()``.
    """

    @classmethod
    def mlp(
        cls,
        input_dim: int,
        hidden_units: Sequence[int] = (128, 64, 32),
        num_classes: int = 10,
        dropout: float = 0.2,
        activation: str = "relu",
        output_activation: str = "softmax",
        learning_rate: float = 1e-3,
    ) -> tf.keras.Model:
        if not _TF_AVAILABLE:
            raise RuntimeError(f"TensorFlow not installed: {_TF_IMPORT_ERR}")

        inputs = keras.Input(shape=(input_dim,), dtype=tf.float32, name="input")
        x = inputs
        for units in hidden_units:
            x = keras.layers.Dense(units, activation=activation)(x)
            x = keras.layers.BatchNormalization()(x)
            if dropout > 0:
                x = keras.layers.Dropout(dropout)(x)
        outputs = keras.layers.Dense(num_classes, activation=output_activation, name="output")(x)

        model = keras.Model(inputs=inputs, outputs=outputs, name="mlp")
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=learning_rate),
            loss=keras.losses.SparseCategoricalCrossentropy(),
            metrics=["accuracy"],
        )
        return model

    @classmethod
    def cnn(
        cls,
        input_shape: Tuple[int, int, int] = (32, 32, 3),
        filters: Sequence[int] = (32, 64, 128),
        kernel_size: int = 3,
        num_classes: int = 10,
        dropout: float = 0.25,
        learning_rate: float = 1e-3,
    ) -> tf.keras.Model:
        if not _TF_AVAILABLE:
            raise RuntimeError(f"TensorFlow not installed: {_TF_IMPORT_ERR}")

        inputs = keras.Input(shape=input_shape, dtype=tf.float32, name="input")
        x = inputs
        for f in filters:
            x = keras.layers.Conv2D(f, kernel_size, padding="same", activation="relu")(x)
            x = keras.layers.BatchNormalization()(x)
            x = keras.layers.MaxPooling2D(2)(x)
        x = keras.layers.GlobalAveragePooling2D()(x)
        if dropout > 0:
            x = keras.layers.Dropout(dropout)(x)
        outputs = keras.layers.Dense(num_classes, activation="softmax", name="output")(x)

        model = keras.Model(inputs=inputs, outputs=outputs, name="cnn")
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=learning_rate),
            loss=keras.losses.SparseCategoricalCrossentropy(),
            metrics=["accuracy"],
        )
        return model

    @classmethod
    def lstm(
        cls,
        vocab_size: int = 10000,
        embedding_dim: int = 128,
        lstm_units: Sequence[int] = (64,),
        num_classes: int = 2,
        max_seq_len: int = 128,
        dropout: float = 0.2,
        learning_rate: float = 1e-3,
    ) -> tf.keras.Model:
        if not _TF_AVAILABLE:
            raise RuntimeError(f"TensorFlow not installed: {_TF_IMPORT_ERR}")

        inputs = keras.Input(shape=(max_seq_len,), dtype=tf.int32, name="input")
        x = keras.layers.Embedding(vocab_size, embedding_dim, mask_zero=True)(inputs)
        for units in lstm_units[:-1]:
            x = keras.layers.LSTM(units, return_sequences=True, dropout=dropout)(x)
        x = keras.layers.LSTM(lstm_units[-1], dropout=dropout)(x)
        outputs = keras.layers.Dense(num_classes, activation="sigmoid", name="output")(x)

        model = keras.Model(inputs=inputs, outputs=outputs, name="lstm")
        model.compile(
            optimizer=keras.optimizers.Adam(learning_rate=learning_rate),
            loss=keras.losses.BinaryCrossentropy(),
            metrics=["accuracy"],
        )
        return model


# -----------------------------------------------------------------------------
# TFDatasetPipeline
# -----------------------------------------------------------------------------


class TFDatasetPipeline:
    """Build high-performance ``tf.data.Dataset`` pipelines from various sources.

    Supports:
      • NumPy arrays
      • Lists of file paths (image / text)
      • TensorFlow Records (TFRecord)
      • Prefetch, cache, parallel map, sharding
    """

    def __init__(
        self,
        batch_size: int = 32,
        shuffle_buffer: int = 1000,
        prefetch: int = tf.data.AUTOTUNE if _TF_AVAILABLE else 2,
        num_parallel: int = tf.data.AUTOTUNE if _TF_AVAILABLE else 4,
        cache: bool = True,
    ) -> None:
        if not _TF_AVAILABLE:
            raise RuntimeError(f"TensorFlow not installed: {_TF_IMPORT_ERR}")

        self.batch_size = batch_size
        self.shuffle_buffer = shuffle_buffer
        self.prefetch = prefetch
        self.num_parallel = num_parallel
        self.cache = cache

    def from_numpy(
        self,
        x: np.ndarray,
        y: Optional[np.ndarray] = None,
        repeat: bool = True,
    ) -> tf.data.Dataset:
        ds = tf.data.Dataset.from_tensor_slices((x, y) if y is not None else x)
        ds = ds.shuffle(self.shuffle_buffer).batch(self.batch_size)
        if self.cache:
            ds = ds.cache()
        if repeat:
            ds = ds.repeat()
        ds = ds.prefetch(self.prefetch)
        return ds

    def from_image_files(
        self,
        file_paths: Sequence[str],
        labels: Optional[Sequence[int]] = None,
        image_size: Tuple[int, int] = (224, 224),
        label_mode: str = "int",
        repeat: bool = True,
    ) -> tf.data.Dataset:
        def _parse_image(path: tf.Tensor) -> tf.Tensor:
            img = tf.io.read_file(path)
            img = tf.image.decode_image(img, channels=3, expand_animations=False)
            img = tf.image.resize(img, image_size)
            img = tf.cast(img, tf.float32) / 255.0
            return img

        paths = tf.data.Dataset.from_tensor_slices(list(file_paths))
        images = paths.map(_parse_image, num_parallel_calls=self.num_parallel)

        if labels is not None:
            labels_ds = tf.data.Dataset.from_tensor_slices(list(labels))
            ds = tf.data.Dataset.zip((images, labels_ds))
        else:
            ds = images

        ds = ds.shuffle(self.shuffle_buffer).batch(self.batch_size)
        if self.cache:
            ds = ds.cache()
        if repeat:
            ds = ds.repeat()
        ds = ds.prefetch(self.prefetch)
        return ds

    def from_tfrecord(
        self,
        filenames: Sequence[str],
        feature_schema: Dict[str, tf.io.FixedLenFeature],
        repeat: bool = True,
    ) -> tf.data.Dataset:
        def _parse_record(record: tf.Tensor) -> Dict[str, tf.Tensor]:
            return tf.io.parse_single_example(record, feature_schema)

        ds = tf.data.TFRecordDataset(filenames, num_parallel_reads=self.num_parallel)
        ds = ds.map(_parse_record, num_parallel_calls=self.num_parallel)
        ds = ds.shuffle(self.shuffle_buffer).batch(self.batch_size)
        if self.cache:
            ds = ds.cache()
        if repeat:
            ds = ds.repeat()
        ds = ds.prefetch(self.prefetch)
        return ds

    @staticmethod
    def write_tfrecord(
        output_path: str,
        data: Sequence[Dict[str, Any]],
        feature_schema: Dict[str, Any],
    ) -> int:
        """Write a TFRecord file from structured data.

        Args:
            output_path: Path for the ``.tfrecord`` file.
            data: List of dicts, each mapping feature name → value.
            feature_schema: Matching schema for ``tf.train.Example``.

        Returns:
            Number of records written.
        """
        written = 0
        with tf.io.TFRecordWriter(output_path) as writer:
            for record_dict in data:
                example = tf.train.Example()
                for key, value in record_dict.items():
                    feature = feature_schema.get(key)
                    if feature is None:
                        continue
                    if isinstance(feature, tf.io.FixedLenFeature):
                        if feature.dtype == tf.int64:
                            example.features.feature[key].int64_list.value.extend(
                                [value] if isinstance(value, (int, np.integer)) else value
                            )
                        elif feature.dtype == tf.float32:
                            example.features.feature[key].float_list.value.extend(
                                [value] if isinstance(value, (float, np.floating)) else value
                            )
                        elif feature.dtype == tf.string:
                            example.features.feature[key].bytes_list.value.extend(
                                [value.encode() if isinstance(value, str) else value]
                            )
                writer.write(example.SerializeToString())
                written += 1
        logger.info("Wrote %d records to %s", written, output_path)
        return written


# -----------------------------------------------------------------------------
# TFServingExporter
# -----------------------------------------------------------------------------


class TFServingExporter:
    """Export a Keras model to TensorFlow Serving's ``SavedModel`` format.

    Handles:
      • Signature definition (classify, regress, predict)
      • Versioned export paths
      • Model warmup (optional)
    """

    def __init__(
        self,
        model: tf.keras.Model,
        export_dir: Union[str, Path],
        model_name: str = "model",
        version: int = 1,
    ) -> None:
        if not _TF_AVAILABLE:
            raise RuntimeError(f"TensorFlow not installed: {_TF_IMPORT_ERR}")

        self.model = model
        self.export_base = Path(export_dir) / model_name
        self.version = version

    def export(
        self,
        serving_input: Optional[Callable[[], Dict[str, tf.Tensor]]] = None,
        enable_warmup: bool = False,
    ) -> Path:
        version_path = self.export_base / str(self.version)
        if version_path.exists():
            shutil.rmtree(version_path)

        if serving_input is None:
            serving_input = self._default_serving_input

        tf.saved_model.save(
            self.model,
            str(version_path),
            signatures=serving_input,
        )

        if enable_warmup:
            self._write_warmup(version_path)

        logger.info("TF Serving export → %s", version_path)
        return version_path

    def _default_serving_input(self) -> Dict[str, tf.Tensor]:
        input_spec = self.model.input_spec  # type: ignore[attr-defined]
        if isinstance(input_spec, list):
            return {
                spec.name or f"input_{i}": tf.keras.Input(
                    shape=spec.shape[1:], dtype=spec.dtype, name=spec.name or f"input_{i}"
                )
                for i, spec in enumerate(input_spec)
            }
        return {
            "input": tf.keras.Input(
                shape=self.model.input_shape[1:],
                dtype=self.model.dtype or tf.float32,
            )
        }

    def _write_warmup(self, version_path: Path) -> None:
        warmup_dir = version_path / "assets.extra"
        warmup_dir.mkdir(parents=True, exist_ok=True)
        warmup_path = warmup_dir / "tf_serving_warmup_requests"

        input_shape = self.model.input_shape
        if input_shape:
            dummy = tf.random.normal([1, *input_shape[1:]])
            req = tf.train.Example()
            req.features.feature["input"].float_list.value.extend(dummy.numpy().flatten())
            with tf.io.TFRecordWriter(str(warmup_path)) as w:
                w.write(req.SerializeToString())

        logger.info("Warmup data written to %s", warmup_path)


# -----------------------------------------------------------------------------
# TFLiteConverter
# -----------------------------------------------------------------------------


class TFLiteConverter:
    """Convert Keras / SavedModel / ConcreteFunction models to TFLite.

    Supports:
      • FP32, FP16, and INT8 quantisation
      • Representative dataset for INT8 calibration
      • Edge TPU (Coral) compatible export
      • Model validation against a reference dataset
    """

    def __init__(self, model: Union[str, Path, tf.keras.Model]):
        if not _TF_AVAILABLE:
            raise RuntimeError(f"TensorFlow not installed: {_TF_IMPORT_ERR}")

        if isinstance(model, (str, Path)):
            self.model = tf.saved_model.load(str(model))
            self.converter = tf.lite.TFLiteConverter.from_saved_model(str(model))
        else:
            self.model = model
            self.converter = tf.lite.TFLiteConverter.from_keras_model(model)

    def convert_fp32(self) -> bytes:
        """Standard FP32 TFLite model."""
        return self.converter.convert()

    def convert_fp16(self) -> bytes:
        """FP16 quantised TFLite model."""
        self.converter.optimizations = [tf.lite.Optimize.DEFAULT]
        self.converter.target_spec.supported_types = [tf.float16]
        return self.converter.convert()

    def convert_int8(
        self,
        representative_dataset: Callable[[], Any],
    ) -> bytes:
        """INT8 full-integer quantisation.

        Args:
            representative_dataset: A generator/function yielding inputs
                representative of the training distribution.
        """
        self.converter.optimizations = [tf.lite.Optimize.DEFAULT]
        self.converter.representative_dataset = representative_dataset
        self.converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
        self.converter.inference_input_type = tf.int8
        self.converter.inference_output_type = tf.int8
        return self.converter.convert()

    def convert_dynamic_range(self) -> bytes:
        """Dynamic-range quantisation (weights only)."""
        self.converter.optimizations = [tf.lite.Optimize.DEFAULT]
        return self.converter.convert()

    def convert_edge_tpu(self, representative_dataset: Callable[[], Any]) -> bytes:
        """Export for Edge TPU (full INT8 quant)."""
        return self.convert_int8(representative_dataset)

    @staticmethod
    def save(tflite_bytes: bytes, path: Union[str, Path]) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(tflite_bytes)
        logger.info("TFLite model saved → %s (%.1f KB)", path, len(tflite_bytes) / 1024)
        return path

    @staticmethod
    def validate(
        tflite_path: Union[str, Path],
        test_inputs: np.ndarray,
        reference_outputs: Optional[np.ndarray] = None,
        rtol: float = 1e-3,
    ) -> Dict[str, Any]:
        """Validate a TFLite model against reference outputs.

        Args:
            tflite_path: Path to the ``.tflite`` file.
            test_inputs: Input data.
            reference_outputs: Expected outputs (optional).
            rtol: Relative tolerance for numeric comparison.

        Returns:
            Dict with ``success``, ``max_error``, and ``match_ratio``.
        """
        interpreter = tf.lite.Interpreter(model_path=str(tflite_path))
        interpreter.allocate_tensors()
        input_details = interpreter.get_input_details()
        output_details = interpreter.get_output_details()

        predictions = []
        for i in range(len(test_inputs)):
            inp = np.expand_dims(test_inputs[i], 0).astype(input_details[0]["dtype"])
            interpreter.set_tensor(input_details[0]["index"], inp)
            interpreter.invoke()
            out = interpreter.get_tensor(output_details[0]["index"])
            predictions.append(out.squeeze())

        predictions = np.array(predictions)

        result: Dict[str, Any] = {"success": True}
        if reference_outputs is not None:
            max_err = np.max(np.abs(predictions - reference_outputs))
            match = np.isclose(predictions, reference_outputs, rtol=rtol)
            result["max_error"] = float(max_err)
            result["match_ratio"] = float(np.mean(match))
            result["success"] = result["match_ratio"] > 0.95

        return result


# -----------------------------------------------------------------------------
# TFDistributedStrategy
# -----------------------------------------------------------------------------


class TFDistributedStrategy:
    """Convenience wrapper for TensorFlow distributed strategies.

    Supports:
      • MirroredStrategy (multi-GPU)
      • MultiWorkerMirroredStrategy
      • TPUStrategy
      • OneDeviceStrategy (fallback)
    """

    STRATEGY_MAP: Dict[str, Any] = {}

    @classmethod
    def _init_map(cls) -> None:
        if cls.STRATEGY_MAP or not _TF_AVAILABLE:
            return
        cls.STRATEGY_MAP = {
            "mirrored": tf.distribute.MirroredStrategy,
            "multi_worker": tf.distribute.MultiWorkerMirroredStrategy,
            "one_device": tf.distribute.OneDeviceStrategy,
        }
        try:
            resolver = tf.distribute.cluster_resolver.TPUClusterResolver()
            tf.config.experimental_connect_to_cluster(resolver)
            tf.tpu.experimental.initialize_tpu_system(resolver)
            cls.STRATEGY_MAP["tpu"] = lambda: tf.distribute.TPUStrategy(resolver)
        except (ImportError, ValueError, RuntimeError):
            pass

    def __init__(self, strategy_name: str = "mirrored", **kwargs: Any) -> None:
        if not _TF_AVAILABLE:
            raise RuntimeError(f"TensorFlow not installed: {_TF_IMPORT_ERR}")

        self._init_map()
        strategy_cls = self.STRATEGY_MAP.get(strategy_name)
        if strategy_cls is None:
            raise ValueError(
                f"Unknown strategy '{strategy_name}'. "
                f"Available: {list(self.STRATEGY_MAP.keys())}"
            )

        if strategy_name == "mirrored" and tf.config.list_physical_devices("GPU"):
            devices = kwargs.pop("devices", None)
            if devices is None:
                devices = [f"/gpu:{i}" for i in range(len(tf.config.list_physical_devices("GPU")))]
            self.strategy = strategy_cls(devices=devices, **kwargs)
        else:
            self.strategy = strategy_cls(**kwargs)

        logger.info(
            "Distributed strategy '%s' — num_replicas=%d",
            strategy_name, self.strategy.num_replicas_in_sync,
        )

    def scope(self) -> Any:
        return self.strategy.scope()

    def compile_model(
        self,
        model_builder: Callable[[], tf.keras.Model],
    ) -> tf.keras.Model:
        with self.strategy.scope():
            model = model_builder()
        return model

    def fit(
        self,
        model: tf.keras.Model,
        train_dataset: tf.data.Dataset,
        validation_data: Optional[tf.data.Dataset] = None,
        epochs: int = 10,
        callbacks: Optional[Sequence[tf.keras.callbacks.Callback]] = None,
        **kwargs: Any,
    ) -> tf.keras.callbacks.History:
        return model.fit(
            train_dataset,
            validation_data=validation_data,
            epochs=epochs,
            callbacks=callbacks,
            **kwargs,
        )


# -----------------------------------------------------------------------------
# Convenience — Full training pipeline
# -----------------------------------------------------------------------------


class TensorFlowTrainer:
    """End-to-end training orchestration for TensorFlow / Keras models."""

    def __init__(
        self,
        model: tf.keras.Model,
        strategy: Optional[TFDistributedStrategy] = None,
    ) -> None:
        self.model = model
        self.strategy = strategy

    def fit(
        self,
        train_dataset: tf.data.Dataset,
        validation_dataset: Optional[tf.data.Dataset] = None,
        epochs: int = 10,
        callbacks: Optional[List[tf.keras.callbacks.Callback]] = None,
    ) -> tf.keras.callbacks.History:
        if callbacks is None:
            callbacks = [
                tf.keras.callbacks.ReduceLROnPlateau(patience=3, factor=0.5),
                tf.keras.callbacks.EarlyStopping(patience=5, restore_best_weights=True),
            ]

        if self.strategy:
            history = self.strategy.fit(
                self.model, train_dataset, validation_dataset, epochs, callbacks,
            )
        else:
            history = self.model.fit(
                train_dataset,
                validation_data=validation_dataset,
                epochs=epochs,
                callbacks=callbacks,
            )

        return history

    def evaluate(self, dataset: tf.data.Dataset) -> Dict[str, float]:
        results = self.model.evaluate(dataset, return_dict=True)
        return dict(results)

    def predict(self, inputs: np.ndarray) -> np.ndarray:
        return self.model.predict(inputs)

    def save(self, path: Union[str, Path]) -> Path:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.model.save(str(path))
        logger.info("Model saved → %s", path)
        return path

    def export_serving(self, export_dir: Union[str, Path], version: int = 1) -> Path:
        exporter = TFServingExporter(self.model, export_dir, version=version)
        return exporter.export()

    def export_tflite(
        self,
        path: Union[str, Path],
        quantisation: str = "fp32",
        representative_dataset: Optional[Callable[[], Any]] = None,
    ) -> Path:
        converter = TFLiteConverter(self.model)
        if quantisation == "fp16":
            tflite_bytes = converter.convert_fp16()
        elif quantisation == "int8":
            if representative_dataset is None:
                raise ValueError("representative_dataset required for INT8 quantisation")
            tflite_bytes = converter.convert_int8(representative_dataset)
        elif quantisation == "dynamic":
            tflite_bytes = converter.convert_dynamic_range()
        else:
            tflite_bytes = converter.convert_fp32()

        return TFLiteConverter.save(tflite_bytes, path)
