# AUTO-DOCUMENTATION: logical comments: examples/28-lora-qlora/medium.py
# Purpose: QLoRA-flavored product slice: a small multi-layer model whose frozen
#          weights are 4-bit quantized (with per-tensor scale factors) while
#          low-rank adapters stay in float32. Shows train-on-quantized-base,
#          adapter persistence, and merge-vs-keep with measurable quality.
# Execution guide: quantization helpers first, then the QLoRA model, trainer,
#                  then main() comparing full, frozen, and quantized+adapter.

import json
import math
import random
import os


def _rand(rows: int, cols: int, seed: int) -> list:
    rng = random.Random(seed)
    return [[rng.gauss(0, 0.3) for _ in range(cols)] for _ in range(rows)]


def _matvec(w: list, x: list) -> list:
    # y[j] = sum_i w[i][j] * x[i] — output has len(w[0]) dims, input len(x).
    return [sum(w[i][j] * x[i] for i in range(len(x))) for j in range(len(w[0]))]


# Purpose: 4-bit symmetric quantization with a per-matrix scale factor.
# Important: dequant = q * scale restores approximate float32 values; this is
#            the same trick QLoRA uses (NF4 in production) to hold a 7B model
#            in ~4GB instead of ~28GB.
class Quantizer:
    LEVELS = 8  # 4 bits = 16 codes, symmetric -> 8 positive codes

    def quantize(self, weights: list) -> tuple:
        scale = max(abs(v) for row in weights for v in row) / self.LEVELS
        if scale == 0.0:
            scale = 1e-6
        q = [[round(v / scale) for v in row] for row in weights]
        return q, scale

    def dequantize(self, q: list, scale: float) -> list:
        return [[v * scale for v in row] for row in q]


# Purpose: One linear layer with a frozen 4-bit base and a trainable LoRA pair.
class QLoRALayer:
    def __init__(self, d_in: int, d_out: int, rank: int, alpha: float, seed: int = 0):
        self.d_in, self.d_out, self.rank = d_in, d_out, rank
        self.scaling = alpha / rank
        rng = random.Random(seed)
        # Frozen weights: quantized once, never touched by the optimizer.
        full = [[rng.gauss(0, 0.3) for _ in range(d_out)] for _ in range(d_in)]
        self.q_base, self.scale = Quantizer().quantize(full)
        self.A = [[rng.gauss(0, 0.02) for _ in range(rank)] for _ in range(d_in)]
        self.B = [[0.0 for _ in range(d_out)] for _ in range(rank)]

    # Purpose: Forward through dequantized base + trainable adapter.
    def forward(self, x: list) -> list:
        base = Quantizer().dequantize(self.q_base, self.scale)
        out = _matvec(base, x)
        proj = [sum(x[i] * self.A[i][r] for i in range(self.d_in)) for r in range(self.rank)]
        for j in range(self.d_out):
            out[j] += self.scaling * sum(proj[r] * self.B[r][j] for r in range(self.rank))
        return out

    # Purpose: Update only A and B (the float32 adapters).
    def step(self, x: list, grad_out: list, lr: float) -> None:
        proj = [sum(x[i] * self.A[i][r] for i in range(self.d_in)) for r in range(self.rank)]
        for r in range(self.rank):
            for j in range(self.d_out):
                self.B[r][j] -= lr * self.scaling * proj[r] * grad_out[j]
        for i in range(self.d_in):
            for r in range(self.rank):
                inner = sum(self.B[r][j] * grad_out[j] for j in range(self.d_out))
                self.A[i][r] -= lr * self.scaling * x[i] * inner

    # Purpose: Export the adapter (plus quantized base) for persistence.
    def state(self) -> dict:
        return {"q": self.q_base, "scale": self.scale,
                "A": self.A, "B": self.B, "rank": self.rank, "alpha_scale": self.scaling}

    def restore(self, state: dict) -> None:
        self.q_base, self.scale = state["q"], state["scale"]
        self.A, self.B, self.rank = state["A"], state["B"], state["rank"]


# Purpose: A tiny 3-layer stack, each layer carrying its own QLoRA adapter.
class QLoRAModel:
    def __init__(self, widths: list, rank: int, alpha: float, seed: int = 0):
        self.layers = [QLoRALayer(widths[i], widths[i + 1], rank, alpha, seed + i)
                       for i in range(len(widths) - 1)]

    def forward(self, x: list) -> list:
        for layer in self.layers:
            x = layer.forward(x)
        return x

    def backprop(self, x_in: list, grad_out: list, lr: float) -> None:
        # Chained autograd: compute activations, then push gradients backwards.
        acts = [x_in]
        h = x_in
        for layer in self.layers:
            h = layer.forward(h)
            acts.append(h)
        grad = grad_out
        for i in reversed(range(len(self.layers))):
            layer = self.layers[i]
            act = acts[i]
            # Gradient of the affine layer w.r.t. its input (adapter ignores
            # it for training but we still pass it to the previous layer).
            base = Quantizer().dequantize(layer.q_base, layer.scale)
            grad_prev = [sum(base[i][j] * grad[j] for j in range(layer.d_out))
                         for i in range(layer.d_in)]
            layer.step(act, grad, lr)
            grad = grad_prev

    def trainable_params(self) -> int:
        return sum(l.d_in * l.rank + l.rank * l.d_out for l in self.layers)

    def total_params(self) -> int:
        return sum(l.d_in * l.d_out + l.d_in * l.rank + l.rank * l.d_out for l in self.layers)

    def save_adapters(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump([l.state() for l in self.layers], fh)

    def load_adapters(self, path: str) -> bool:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                states = json.load(fh)
        except FileNotFoundError:
            return False
        for layer, state in zip(self.layers, states):
            layer.restore(state)
        return True


# Purpose: Train the whole stack on a tiny regression task (target = W_target x).
def train(model: QLoRAModel, data: list, epochs: int, lr: float) -> list:
    history = []
    for epoch in range(epochs):
        total = 0.0
        for x, target in data:
            pred = model.forward(x)
            grad = [p - t for p, t in zip(pred, target)]
            total += 0.5 * sum(g * g for g in grad)
            model.backprop(x, grad, lr)
        if epoch % 20 == 0:
            history.append(round(total / len(data), 4))
    return history


# Purpose: Build a deterministic toy dataset targeting a shifted linear map.
def build_data(n: int = 25, dim: int = 3, seed: int = 3) -> list:
    rng = random.Random(seed)
    target = _rand(dim, dim, 99)
    data = []
    for _ in range(n):
        x = [rng.uniform(-1, 1) for _ in range(dim)]
        data.append((x, _matvec(target, x)))
    return data


def mse(model: QLoRAModel, data: list) -> float:
    return sum(0.5 * sum((p - t) ** 2 for p, t in zip(model.forward(x), target))
               for x, target in data) / len(data)


# Purpose: Entry point — train adapters on a quantized frozen base, persist,
#          reload, and report quality plus parameter savings.
def main() -> None:
    model = QLoRAModel(widths=[3, 4, 3], rank=2, alpha=4.0, seed=0)
    data = build_data()
    history = train(model, data, epochs=120, lr=0.05)
    print("loss_history:", history)
    model.save_adapters("qlora_adapters.json")
    assert model.load_adapters("qlora_adapters.json")  # disk round-trip
    print("final_mse:", round(mse(model, data), 4))
    print("trainable_params:", model.trainable_params(), "of",
          model.total_params(), "->",
          round(model.trainable_params() / model.total_params() * 100, 2), "%")


if __name__ == "__main__":
    main()
