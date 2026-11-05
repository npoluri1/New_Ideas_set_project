# AUTO-DOCUMENTATION: logical comments: examples/28-lora-qlora/simple.py
# Purpose: The LoRA mechanism at its smallest: a frozen base matrix W learns a
#          task by training only two tiny low-rank factors A and B so that
#          delta = A @ B, then merges back as W' = W + (alpha/r) * delta.
#          Demonstrates frozen vs trainable parameters and merge-vs-keep.
# Execution guide: math helpers first, LoRA layer, trainer, then main().

import math
import random


# Purpose: Pretrained-style base weights (identity-like).
def make_base(shape: int) -> list:
    return [[1.0 if i == j else 0.0 for j in range(shape)] for i in range(shape)]


def _matvec(w: list, x: list) -> list:
    return [sum(w[i][j] * x[j] for j in range(len(w[0]))) for i in range(len(w))]


# Purpose: A single low-rank adapter pair A (d_in x r) and B (r x d_out).
# Important: A,B are the ONLY trainable parameters; W stays frozen forever.
class LoRALayer:
    def __init__(self, d_in: int, d_out: int, rank: int, alpha: float, seed: int = 0):
        self.d_in, self.d_out, self.rank = d_in, d_out, rank
        self.scaling = alpha / rank  # Hu et al. scaling: alpha over rank
        rng = random.Random(seed)
        self.A = [[rng.gauss(0, 0.02) for _ in range(rank)] for _ in range(d_in)]
        self.B = [[0.0 for _ in range(d_out)] for _ in range(rank)]

    # Purpose: Compute the adapter output on a row vector x.
    def adapter_forward(self, x: list) -> list:
        proj = [sum(x[i] * self.A[i][r] for i in range(self.d_in)) for r in range(self.rank)]
        return [self.scaling * sum(proj[r] * self.B[r][j] for r in range(self.rank))
                for j in range(self.d_out)]

    # Purpose: Return merged weights: base W plus the scaled low-rank delta.
    def merged(self, base_w: list) -> list:
        delta = [[sum(self.A[i][r] * self.B[r][j] for r in range(self.rank))
                  for j in range(self.d_out)] for i in range(self.d_in)]
        return [[base_w[i][j] + self.scaling * delta[i][j] for j in range(self.d_out)]
                for i in range(self.d_in)]

    # Purpose: Gradient descent on A and B for one sample; W untouched.
    def step(self, x: list, grad_out: list, lr: float) -> None:
        proj = [sum(x[i] * self.A[i][r] for i in range(self.d_in)) for r in range(self.rank)]
        # dL/dB[r][j] = proj[r] * grad_out[j] (scaling folded into grad).
        for r in range(self.rank):
            for j in range(self.d_out):
                self.B[r][j] -= lr * self.scaling * proj[r] * grad_out[j]
        # dL/dA[i][r] = x[i] * sum_j grad_out[j]*B[r][j] * scaling
        for i in range(self.d_in):
            for r in range(self.rank):
                inner = sum(self.B[r][j] * grad_out[j] for j in range(self.d_out))
                self.A[i][r] -= lr * self.scaling * x[i] * inner


# Purpose: Train the adapter on input/target pairs; W stays frozen throughout.
def train_lora(base_w: list, adapter: LoRALayer, data: list, epochs: int, lr: float) -> list:
    history = []
    for epoch in range(epochs):
        total = 0.0
        for x, target in data:
            pred = [p + a for p, a in zip(_matvec(base_w, x), adapter.adapter_forward(x))]
            grad = [p - t for p, t in zip(pred, target)]  # dL/d(pred)
            total += 0.5 * sum(g * g for g in grad)
            adapter.step(x, grad, lr)
        if epoch % 25 == 0:
            history.append(round(total / len(data), 4))
    return history


# Purpose: Count parameters to show the LoRA savings story.
def parameter_report(d_in: int, d_out: int, rank: int) -> dict:
    base_params = d_in * d_out
    trainable = d_in * rank + rank * d_out
    return {
        "base_weights": base_params,
        "trainable_adapter": trainable,
        "trainable_percent": round(trainable / base_params * 100, 2),
    }


# Purpose: Entry point — build target weights, train adapters, compare.
def main() -> None:
    d = 4
    rng = random.Random(7)
    target = [[1.0 if i == j else 0.0 for j in range(d)] for i in range(d)]
    for i in range(d):  # a fine-tuned shift on top of the identity base
        target[i][i] = 1.3
        target[i][(i + 1) % d] = -0.2

    base = make_base(d)
    adapter = LoRALayer(d, d, rank=2, alpha=4.0, seed=1)
    data = []
    for _ in range(30):
        x = [rng.uniform(-1, 1) for _ in range(d)]
        data.append((x, _matvec(target, x)))  # same input for features and label

    history = train_lora(base, adapter, data, epochs=200, lr=0.05)
    merged = adapter.merged(base)

    x = [0.5, -0.3, 0.8, 0.1]
    print("loss_history:", history)
    print("base_only_pred:", [round(v, 3) for v in _matvec(base, x)])
    print("target_wanted :", [round(v, 3) for v in _matvec(target, x)])
    print("merged_pred   :", [round(v, 3) for v in _matvec(merged, x)])
    print("base_unchanged:", base == make_base(d))  # frozen, never updated
    print("parameters_small_layer:", parameter_report(d, d, adapter.rank))
    # Real-world numbers: one 4096x4096 attention layer, rank-2 adapter.
    print("parameters_real_layer :", parameter_report(4096, 4096, 2))


if __name__ == "__main__":
    main()
