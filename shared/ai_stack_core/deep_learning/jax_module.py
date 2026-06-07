"""
JAX Module — JIT compilation, vmap/pmap parallelisation, neural network training,
autodiff (grad), and PRNG key management.

Real implementations for production JAX workflows.
"""

from __future__ import annotations

import itertools
import logging
import time
from dataclasses import dataclass, field
from functools import partial
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple, Union

import numpy as np

logger = logging.getLogger(__name__)

# -----------------------------------------------------------------------------
# Framework import with graceful fallback
# -----------------------------------------------------------------------------

_JAX_AVAILABLE = False
_JAX_IMPORT_ERR = ""

try:
    import jax
    import jax.lax as lax
    import jax.numpy as jnp
    import jax.nn as jnn
    from jax import Array, grad, jit, vmap, pmap, random, value_and_grad
    from jax.flatten_util import ravel_pytree

    _JAX_AVAILABLE = True
except ImportError as _e:
    _JAX_IMPORT_ERR = str(_e)

# -----------------------------------------------------------------------------
# Loss functions
# -----------------------------------------------------------------------------


def linear_regression_loss(params: Dict[str, Any], x: Array, y: Array) -> Array:
    """Linear regression MSE loss.

    ``params`` must contain keys ``w`` (weights) and ``b`` (bias).
    """
    if not _JAX_AVAILABLE:
        raise RuntimeError(f"JAX not installed: {_JAX_IMPORT_ERR}")
    pred = jnp.dot(x, params["w"]) + params["b"]
    return jnp.mean((pred - y) ** 2)


def mse_loss(pred: Array, target: Array) -> Array:
    """Mean squared error loss."""
    if not _JAX_AVAILABLE:
        raise RuntimeError(f"JAX not installed: {_JAX_IMPORT_ERR}")
    return jnp.mean((pred - target) ** 2)


def binary_cross_entropy_loss(pred: Array, target: Array) -> Array:
    """Binary cross-entropy loss with logits."""
    if not _JAX_AVAILABLE:
        raise RuntimeError(f"JAX not installed: {_JAX_IMPORT_ERR}")
    pred = jnn.log_sigmoid(pred)
    return -jnp.mean(target * pred + (1 - target) * jnp.log1p(-jnp.exp(pred) + 1e-7))


def cross_entropy_loss(pred: Array, target: Array) -> Array:
    """Categorical cross-entropy loss with logits."""
    if not _JAX_AVAILABLE:
        raise RuntimeError(f"JAX not installed: {_JAX_IMPORT_ERR}")
    pred = jnn.log_softmax(pred)
    return -jnp.mean(pred * jnn.one_hot(target, pred.shape[-1]))


# -----------------------------------------------------------------------------
# PRNG Manager
# -----------------------------------------------------------------------------


class PRNGManager:
    """Deterministic, splittable PRNG key management.

    Usage::

        rng = PRNGManager(42)
        key = rng.next()
        key2, subkey = rng.split()
    """

    def __init__(self, seed: int = 0) -> None:
        if not _JAX_AVAILABLE:
            raise RuntimeError(f"JAX not installed: {_JAX_IMPORT_ERR}")
        self._key = random.key(seed)
        self._counter = itertools.count()

    @property
    def key(self) -> Array:
        return self._key

    def next(self) -> Array:
        """Return a fresh PRNG key."""
        self._key, subkey = random.split(self._key)
        return subkey

    def split(self, n: int = 2) -> List[Array]:
        """Split the current key into ``n`` independent keys."""
        self._key, *subkeys = random.split(self._key, n + 1)
        return subkeys

    def fold_in(self, data: int) -> Array:
        """Fold in a deterministic integer (e.g. epoch index)."""
        self._key = random.fold_in(self._key, data)
        return self._key

    def reset(self, seed: int) -> None:
        self._key = random.key(seed)
        self._counter = itertools.count()


# -----------------------------------------------------------------------------
# JAX Model — pure function based
# -----------------------------------------------------------------------------


class JAXModel:
    """A neural network model defined by pure init / forward functions.

    This is a "flax-free" approach using raw JAX primitives.
    For production you'd likely use Flax / Haiku, but this keeps
    the dependency footprint minimal and demonstrates JAX idioms.

    Usage::

        def init_fn(rng, input_dim):
            k1, k2 = random.split(rng)
            return {
                "w1": random.normal(k1, (input_dim, 64)) * 0.01,
                "b1": jnp.zeros((64,)),
                "w2": random.normal(k2, (64, 10)) * 0.01,
                "b2": jnp.zeros((10,)),
            }

        def forward_fn(params, x):
            x = jnp.dot(x, params["w1"]) + params["b1"]
            x = jnn.relu(x)
            x = jnp.dot(x, params["w2"]) + params["b2"]
            return x

        model = JAXModel(init_fn, forward_fn)
    """

    def __init__(
        self,
        init_fn: Callable[[Array, Any], Dict[str, Any]],
        forward_fn: Callable[[Dict[str, Any], Array], Array],
    ) -> None:
        if not _JAX_AVAILABLE:
            raise RuntimeError(f"JAX not installed: {_JAX_IMPORT_ERR}")

        self.init_fn = init_fn
        self.forward_fn = forward_fn

        # JIT-compile forward pass
        self.jit_forward = jit(forward_fn)

    def init_params(self, rng: Array, *sample_args: Any) -> Dict[str, Array]:
        """Initialise model parameters."""
        return self.init_fn(rng, *sample_args)

    @partial(jit, static_argnums=(0,))
    def _forward_jit(self, params: Dict[str, Array], x: Array) -> Array:
        return self.forward_fn(params, x)

    def forward(self, params: Dict[str, Array], x: Array) -> Array:
        return self._forward_jit(params, x)

    def __call__(self, params: Dict[str, Array], x: Array) -> Array:
        return self.forward(params, x)


# -----------------------------------------------------------------------------
# JAX Trainer
# -----------------------------------------------------------------------------


class JAXTrainer:
    """Training loop using raw JAX optimisers (SGD / Adam via custom update).

    Demonstrates::

      • ``value_and_grad`` for loss + gradient computation
      • Manual parameter update (SGD or Adam)
      • Mini-batch training loop
      • vmap for per-example gradients  (``per_example_grad``)
      • JIT-compiled step function
    """

    def __init__(
        self,
        model: JAXModel,
        loss_fn: Callable[[Dict[str, Array], Array, Array], Array],
        learning_rate: float = 1e-3,
        optimizer: str = "adam",
    ) -> None:
        if not _JAX_AVAILABLE:
            raise RuntimeError(f"JAX not installed: {_JAX_IMPORT_ERR}")

        self.model = model
        self.loss_fn = loss_fn
        self.lr = learning_rate
        self.optimizer = optimizer.lower()

        # State for Adam
        self._adam_m: Dict[str, Array] = {}
        self._adam_v: Dict[str, Array] = {}
        self._adam_step: int = 0
        self._beta1 = 0.9
        self._beta2 = 0.999
        self._eps = 1e-8

        self._step_fn = self._build_step_fn()
        self._eval_step_fn = self._build_eval_step_fn()

    # ---- Gradient computation ------------------------------------------------

    def _loss_with_params(self, params: Dict[str, Array], x: Array, y: Array) -> Array:
        pred = self.model.forward_fn(params, x)
        return self.loss_fn(pred, y)

    def _build_step_fn(self) -> Callable:
        @jit
        def sgd_step(params: Dict[str, Array], x: Array, y: Array, lr: Array) -> Dict[str, Array]:
            loss, grads = value_and_grad(self._loss_with_params)(params, x, y)
            updates = jax.tree_util.tree_map(lambda g: -lr * g, grads)
            new_params = jax.tree_util.tree_map(lambda p, u: p + u, params, updates)
            return new_params

        @jit
        def adam_step(
            params: Dict[str, Array],
            m: Dict[str, Array],
            v: Dict[str, Array],
            t: Array,
            x: Array,
            y: Array,
            lr: Array,
        ) -> Tuple[Dict[str, Array], Dict[str, Array], Dict[str, Array], Array]:
            loss, grads = value_and_grad(self._loss_with_params)(params, x, y)
            t = t + 1
            new_m = jax.tree_util.tree_map(
                lambda mi, gi: self._beta1 * mi + (1 - self._beta1) * gi, m, grads,
            )
            new_v = jax.tree_util.tree_map(
                lambda vi, gi: self._beta2 * vi + (1 - self._beta2) * gi ** 2, v, grads,
            )

            m_hat = jax.tree_util.tree_map(lambda mi: mi / (1 - self._beta1 ** t), new_m)
            v_hat = jax.tree_util.tree_map(lambda vi: vi / (1 - self._beta2 ** t), new_v)

            updates = jax.tree_util.tree_map(
                lambda mh, vh: -lr * mh / (jnp.sqrt(vh) + self._eps), m_hat, v_hat,
            )
            new_params = jax.tree_util.tree_map(lambda p, u: p + u, params, updates)
            return new_params, new_m, new_v, t

        if self.optimizer == "adam":
            return adam_step
        return sgd_step

    def _build_eval_step_fn(self) -> Callable:
        @jit
        def eval_step(params: Dict[str, Array], x: Array, y: Array) -> Array:
            return self.loss_fn(self.model.forward_fn(params, x), y)
        return eval_step

    def _init_adam_state(self, params: Dict[str, Array]) -> None:
        self._adam_m = jax.tree_util.tree_map(jnp.zeros_like, params)
        self._adam_v = jax.tree_util.tree_map(jnp.zeros_like, params)
        self._adam_step = 0

    # ---- Training loop -------------------------------------------------------

    def train_epoch(
        self,
        params: Dict[str, Array],
        x_train: Array,
        y_train: Array,
        batch_size: int = 32,
    ) -> Tuple[Dict[str, Array], float]:
        """Run one training epoch over the data. Returns updated params and avg loss."""
        n = len(x_train)
        indices = np.random.permutation(n)
        total_loss = 0.0
        n_batches = 0

        lr = jnp.array(self.lr)

        if self.optimizer == "adam" and not self._adam_m:
            self._init_adam_state(params)

        for i in range(0, n, batch_size):
            idx = indices[i:i + batch_size]
            x_batch = jnp.array(x_train[idx])
            y_batch = jnp.array(y_train[idx])

            if self.optimizer == "adam":
                params, self._adam_m, self._adam_v, self._adam_step = self._step_fn(
                    params, self._adam_m, self._adam_v,
                    jnp.array(self._adam_step),
                    x_batch, y_batch, lr,
                )
            else:
                params = self._step_fn(params, x_batch, y_batch, lr)

            batch_loss = float(self._eval_step_fn(params, x_batch, y_batch))
            total_loss += batch_loss
            n_batches += 1

        avg_loss = total_loss / max(n_batches, 1)
        return params, avg_loss

    def fit(
        self,
        params: Dict[str, Array],
        x_train: Array,
        y_train: Array,
        x_val: Optional[Array] = None,
        y_val: Optional[Array] = None,
        epochs: int = 10,
        batch_size: int = 32,
        log_interval: int = 1,
    ) -> Dict[str, List[float]]:
        history: Dict[str, List[float]] = {"train_loss": []}
        if x_val is not None:
            history["val_loss"] = []

        for epoch in range(1, epochs + 1):
            t0 = time.perf_counter()

            params, train_loss = self.train_epoch(params, x_train, y_train, batch_size)
            history["train_loss"].append(train_loss)

            log_msg = (
                f"Epoch {epoch}/{epochs}  train_loss={train_loss:.4f}"
                f"  time={time.perf_counter() - t0:.1f}s"
            )

            if x_val is not None and y_val is not None:
                val_loss = float(self._eval_step_fn(params, jnp.array(x_val), jnp.array(y_val)))
                history["val_loss"].append(val_loss)
                log_msg += f"  val_loss={val_loss:.4f}"

            if epoch % log_interval == 0:
                logger.info(log_msg)

        return params, history

    # ---- Per-example gradients via vmap --------------------------------------

    def per_example_grad(
        self, params: Dict[str, Array], x: Array, y: Array,
    ) -> Dict[str, Array]:
        """Compute per-example gradients using ``vmap``.

        Useful for influence functions, differential privacy, etc.
        """
        def _loss_single(p: Dict[str, Array], xi: Array, yi: Array) -> Array:
            return self.loss_fn(self.model.forward_fn(p, xi), yi)

        per_example_grad_fn = vmap(partial(value_and_grad(_loss_single), params), in_axes=(None, 0, 0))
        losses, grads = per_example_grad_fn(params, x, y)
        return grads  # type: ignore[return-value]

    # ---- pmap — multi-device training ----------------------------------------

    def pmap_train_step(
        self,
        params: Dict[str, Array],
        x: Array,
        y: Array,
    ) -> Dict[str, Array]:
        """Multi-device training step using ``pmap``.

        Requires the inputs to be sharded across devices::

            n_devices = jax.local_device_count()
            x_sharded = x.reshape(n_devices, -1, *x.shape[1:])
            y_sharded = y.reshape(n_devices, -1)
        """
        @pmap
        def _pmap_step(p: Dict[str, Array], xi: Array, yi: Array) -> Dict[str, Array]:
            loss, grads = value_and_grad(self._loss_with_params)(p, xi, yi)
            updates = jax.tree_util.tree_map(lambda g: -self.lr * g, grads)
            return jax.tree_util.tree_map(lambda p_, u: p_ + u, p, updates)

        return _pmap_step(params, x, y)

    # ---- Gradient clipping ---------------------------------------------------

    @staticmethod
    def clip_grads(
        grads: Dict[str, Array],
        max_norm: float = 1.0,
    ) -> Dict[str, Array]:
        """Clip gradients by global norm."""
        flat_grads, _ = ravel_pytree(grads)
        global_norm = jnp.linalg.norm(flat_grads)
        scale = jnp.minimum(1.0, max_norm / (global_norm + 1e-8))
        return jax.tree_util.tree_map(lambda g: g * scale, grads)


# -----------------------------------------------------------------------------
# Convenience: create a simple MLP
# -----------------------------------------------------------------------------


def _mlp_init(rng: Array, input_dim: int, hidden_dims: Sequence[int], output_dim: int) -> Dict[str, Any]:
    """Initialise parameters for a multi-layer perceptron."""
    params: Dict[str, Any] = {}
    keys = random.split(rng, len(hidden_dims) + 1)
    prev_dim = input_dim

    for i, (h, k) in enumerate(zip(hidden_dims, keys)):
        scale = jnp.sqrt(2.0 / prev_dim)
        params[f"w{i}"] = random.normal(k, (prev_dim, h)) * scale
        params[f"b{i}"] = jnp.zeros((h,))
        prev_dim = h

    # Output layer
    scale = jnp.sqrt(2.0 / prev_dim)
    params[f"w{len(hidden_dims)}"] = random.normal(keys[-1], (prev_dim, output_dim)) * scale
    params[f"b{len(hidden_dims)}"] = jnp.zeros((output_dim,))
    return params


def _mlp_forward(params: Dict[str, Array], x: Array) -> Array:
    """Forward pass for the MLP."""
    h = x
    n_layers = len([k for k in params if k.startswith("w")])
    for i in range(n_layers - 1):
        h = jnp.dot(h, params[f"w{i}"]) + params[f"b{i}"]
        h = jnn.relu(h)
    # Output layer (logits)
    out = jnp.dot(h, params[f"w{n_layers - 1}"]) + params[f"b{n_layers - 1}"]
    return out


def create_mlp(
    input_dim: int,
    hidden_dims: Sequence[int] = (64, 32),
    output_dim: int = 10,
) -> JAXModel:
    """Factory: create a simple MLP model ready for training."""
    def init_fn(rng: Array, *args: Any) -> Dict[str, Array]:
        return _mlp_init(rng, input_dim, hidden_dims, output_dim)

    return JAXModel(init_fn, _mlp_forward)
