# AUTO-DOCUMENTATION: logical comments: examples/02-machine-learning/simple.py
# Purpose: Demonstrate the core ML mechanism — a linear model trained by
#          gradient descent on synthetic data, with the bias/variance and
#          overfitting trade-off made visible through train vs test error.
#          Pure Python stdlib; no third-party imports.
# Execution guide: imports first, model + trainer declarations, then the main()
#          entry point generates data and runs the training loop.
from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import List, Tuple


# Purpose: Define the class `LinearRegressor` and its public responsibility.
# Important: A single-layer model y = w*x + b; `predict` is the forward pass
#            and `gradient_step` implements the closed-form partial derivatives
#            of the mean-squared-error loss.
@dataclass
class LinearRegressor:
    w: float = 0.0
    b: float = 0.0

    def predict(self, x: float) -> float:
        return self.w * x + self.b

    def gradient_step(self, xs: List[float], ys: List[float], lr: float) -> float:
        n = len(xs)
        grad_w = sum(2 * x * (self.predict(x) - y) for x, y in zip(xs, ys)) / n
        grad_b = sum(2 * (self.predict(x) - y) for x, y in zip(xs, ys)) / n
        self.w -= lr * grad_w
        self.b -= lr * grad_b
        return self.mse(xs, ys)

    def mse(self, xs: List[float], ys: List[float]) -> float:
        return sum((self.predict(x) - y) ** 2 for x, y in zip(xs, ys)) / len(ys)


# Purpose: Define the function `make_dataset` and its public responsibility.
# Important: Uses a fixed seed so runs are reproducible; adds Gaussian noise so
#            perfect fit is impossible — this is what makes generalisation real.
def make_dataset(n: int, seed: int = 7) -> List[Tuple[float, float]]:
    rng = random.Random(seed)
    points = []
    for _ in range(n):
        x = rng.uniform(-3, 3)
        y = 2.0 * x - 1.0 + rng.gauss(0, 0.8)
        points.append((x, y))
    return points


def train_test_split(points: List[Tuple[float, float]], frac: float) -> Tuple[List[Tuple[float, float]], List[Tuple[float, float]]]:
    # Order-preserving split: same indices used for both arrays keeps it simple.
    split = int(len(points) * frac)
    return points[:split], points[split:]


def main() -> None:
    points = make_dataset(n=200)
    train, test = train_test_split(points, frac=0.7)
    xs_t, ys_t = [p[0] for p in train], [p[1] for p in train]
    xs_v, ys_v = [p[0] for p in test], [p[1] for p in test]

    model = LinearRegressor()
    lr = 0.05
    for epoch in range(300):
        model.gradient_step(xs_t, ys_t, lr)

    print(f"learned: w={model.w:.3f} b={model.b:.3f}  (true: w=2.0 b=-1.0)")
    print(f"train MSE: {model.mse(xs_t, ys_t):.3f}")
    print(f"test  MSE: {model.mse(xs_v, ys_v):.3f}  <- generalisation, not memorisation")


if __name__ == "__main__":
    main()
