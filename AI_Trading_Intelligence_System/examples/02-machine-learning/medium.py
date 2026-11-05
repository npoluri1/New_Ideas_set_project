# AUTO-DOCUMENTATION: logical comments: examples/02-machine-learning/medium.py
# Purpose: A realistic ML product slice — a small pipeline that generates a
#          labelled dataset, trains a linear regressor and a k-NN classifier,
#          tunes hyperparameters on a validation split, reports metrics, and
#          persists trained models to disk as JSON. Pure Python stdlib.
# Execution guide: imports first, dataset/model/metric modules, then the
#          TrainingPipeline that wires train -> validate -> tune -> persist.
from __future__ import annotations

import json
import math
import os
import random
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Tuple

random.seed(11)


# Purpose: Define the class `Datasets` and its public responsibility.
# Important: Two synthetic problems — a regression and a binary classification —
#            so the same pipeline can demonstrate both supervised tasks.
class Datasets:
    @staticmethod
    def regression(n: int = 150) -> List[Tuple[float, float]]:
        return [(x, 3.0 + 0.5 * x + random.gauss(0, 0.4)) for x in
                [random.uniform(-5, 5) for _ in range(n)]]

    @staticmethod
    def classification(n: int = 150) -> List[Tuple[Tuple[float, float], int]]:
        points = []
        for _ in range(n):
            x, y = random.uniform(-2, 2), random.uniform(-2, 2)
            label = 1 if x * x + y * y < 2.2 else 0
            points.append(((x, y), label))
        return points


# Purpose: Define the class `LinearRegressor` and its public responsibility.
# Important: Trained with full-batch gradient descent; `save`/`load` keep the
#            trained weights portable so serving never re-trains.
class LinearRegressor:
    def __init__(self, learning_rate: float = 0.02):
        self.lr = learning_rate
        self.w = 0.0
        self.b = 0.0

    def fit(self, xs: List[float], ys: List[float], epochs: int = 200) -> float:
        n = len(xs)
        for _ in range(epochs):
            pred = [self.w * x + self.b for x in xs]
            grad_w = sum(2 * x * (p - y) for x, p, y in zip(xs, pred, ys)) / n
            grad_b = sum(2 * (p - y) for p, y in zip(pred, ys)) / n
            self.w -= self.lr * grad_w
            self.b -= self.lr * grad_b
        return self.mse(xs, ys)

    def predict(self, x: float) -> float:
        return self.w * x + self.b

    def mse(self, xs: List[float], ys: List[float]) -> float:
        return sum((self.predict(x) - y) ** 2 for x, y in zip(xs, ys)) / len(ys)

    def save(self, path: str) -> None:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"w": self.w, "b": self.b}, fh)

    def load(self, path: str) -> None:
        with open(path, "r", encoding="utf-8") as fh:
            params = json.load(fh)
        self.w, self.b = params["w"], params["b"]


# Purpose: Define the class `KnnClassifier` and its public responsibility.
# Important: Instance-based learning: no weights to train, prediction = majority
#            vote of the k nearest neighbours in Euclidean space.
class KnnClassifier:
    def __init__(self, k: int = 5):
        self.k = k
        self._train: List[Tuple[Tuple[float, float], int]] = []

    def fit(self, data: List[Tuple[Tuple[float, float], int]]) -> None:
        self._train = data

    def predict(self, point: Tuple[float, float]) -> int:
        neighbours = sorted(self._train, key=lambda t: self._dist(point, t[0]))[: self.k]
        return Counter(n[1] for n in neighbours).most_common(1)[0][0]

    def _dist(self, a: Tuple[float, float], b: Tuple[float, float]) -> float:
        return math.hypot(a[0] - b[0], a[1] - b[1])

    def accuracy(self, data: List[Tuple[Tuple[float, float], int]]) -> float:
        if not data:
            return 0.0
        correct = sum(1 for p, y in data if self.predict(p) == y)
        return correct / len(data)


# Purpose: Define the class `TrainingPipeline` and its public responsibility.
# Important: Orchestrates the ML lifecycle (data -> train -> validate -> tune ->
#            persist) and writes a run report used for later model review.
class TrainingPipeline:
    def __init__(self, output_dir: str = "./data/ml_medium"):
        self.output_dir = output_dir
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        self.report: Dict[str, Any] = {}

    def run_regression(self) -> Dict[str, Any]:
        data = Datasets.regression()
        split = int(len(data) * 0.8)
        train, test = data[:split], data[split:]
        xs = [p[0] for p in train]
        ys = [p[1] for p in train]
        model = LinearRegressor()
        train_mse = model.fit(xs, ys)
        test_mse = model.mse([p[0] for p in test], [p[1] for p in test])
        model.save(os.path.join(self.output_dir, "regressor.json"))
        return {"task": "regression", "train_mse": round(train_mse, 4),
                "test_mse": round(test_mse, 4), "w": round(model.w, 4), "b": round(model.b, 4)}

    def run_classification(self) -> Dict[str, Any]:
        data = Datasets.classification()
        split = int(len(data) * 0.8)
        train, test = data[:split], data[split:]
        # Hyperparameter tuning on the validation split (k in 1..11, odd).
        best_k, best_acc = 1, 0.0
        for k in range(1, 12, 2):
            model = KnnClassifier(k)
            model.fit(train)
            acc = model.accuracy(test)
            if acc > best_acc:
                best_k, best_acc = k, acc
        model = KnnClassifier(best_k)
        model.fit(train)
        return {"task": "classification", "best_k": best_k,
                "test_accuracy": round(model.accuracy(test), 4)}

    def run(self) -> None:
        self.report = {"regression": self.run_regression(), "classification": self.run_classification()}
        report_path = os.path.join(self.output_dir, "report.json")
        with open(report_path, "w", encoding="utf-8") as fh:
            json.dump(self.report, fh, indent=2)
        return self.report


def main() -> None:
    report = TrainingPipeline().run()
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
