# AUTO-DOCUMENTATION: logical comments: examples/34-fine-tuning/medium.py
# Purpose: A realistic fine-tuning slice: dataset building with train/val/test
#          splits, character-level tokenizer + embedding lookup, a small
#          feed-forward classifier trained with SGD batches, validation on a
#          held-out set, and checkpoint save/load to disk.
# Execution guide: data classes first, then model + trainer, then main().

import json
import math
import random
from dataclasses import dataclass, field


# Purpose: Immutable training hyperparameters.
@dataclass(frozen=True)
class TrainConfig:
    embedding_dim: int = 8
    hidden_dim: int = 6
    vocab_size: int = 32
    seq_len: int = 8
    lr: float = 0.3
    epochs: int = 40
    batch_size: int = 4
    checkpoint_path: str = "finetune_checkpoint.json"
    random_seed: int = 7


# Purpose: Char-level vocabulary: fixed first token (<pad>) + unique chars.
class CharTokenizer:
    def __init__(self, texts: list):
        chars = sorted({ch for text in texts for ch in text})
        self.vocab = {ch: i + 1 for i, ch in enumerate(chars)}
        self.itos = {i: ch for ch, i in self.vocab.items()}

    def encode(self, text: str, seq_len: int) -> list:
        ids = [self.vocab.get(ch, 0) for ch in text][:seq_len]
        return ids + [0] * (seq_len - len(ids))  # right-pad to fixed length


# Purpose: Small 2-layer classifier over averaged token embeddings.
class TinyTuner:
    def __init__(self, config: TrainConfig, tokenizer: CharTokenizer):
        self.config = config
        self.tokenizer = tokenizer
        self.E = [[random.gauss(0, 0.3) for _ in range(config.embedding_dim)]
                  for _ in range(config.vocab_size)]
        self.W1 = _rand(config.embedding_dim, config.hidden_dim)
        self.b1 = [0.0] * config.hidden_dim
        self.W2 = _rand(config.hidden_dim, 1)
        self.b2 = [0.0]

    # Purpose: Forward pass: bag of token embeddings -> hidden -> scalar logit.
    def forward(self, ids: list) -> tuple:
        emb = [sum(self.E[i][d] for i in ids) / len(ids) for d in range(self.config.embedding_dim)]
        h = [math.tanh(sum(emb[d] * self.W1[d][j] for d in range(self.config.embedding_dim)) + self.b1[j])
             for j in range(self.config.hidden_dim)]
        y = sum(h[j] * self.W2[j][0] for j in range(self.config.hidden_dim)) + self.b2[0]
        return emb, h, y

    # Purpose: Predict class (1=positive) from token ids.
    def predict(self, ids: list) -> int:
        return 1 if self.forward(ids)[2] >= 0 else 0

    # Purpose: Backprop for the logit head and embedding layer, in-place SGD.
    def step(self, ids: list, label: float) -> float:
        emb, h, y = self.forward(ids)
        loss = 0.5 * (y - label) ** 2
        dy = y - label
        dW2 = [h[j] * dy for j in range(self.config.hidden_dim)]
        db2 = dy
        dh = [self.W2[j][0] * dy for j in range(self.config.hidden_dim)]
        dnet = [dh[j] * (1 - h[j] ** 2) for j in range(self.config.hidden_dim)]
        dE = [0.0] * self.config.embedding_dim
        for d in range(self.config.embedding_dim):
            dE[d] = sum(self.W1[d][j] * dnet[j] for j in range(self.config.hidden_dim)) / len(ids)
        for j in range(self.config.hidden_dim):
            self.b1[j] -= self.config.lr * dnet[j]
            self.W2[j][0] -= self.config.lr * dW2[j]
        self.b2[0] -= self.config.lr * db2
        for d in range(self.config.embedding_dim):
            for j in range(self.config.hidden_dim):
                self.W1[d][j] -= self.config.lr * emb[d] * dnet[j]
        for i in ids:
            for d in range(self.config.embedding_dim):
                self.E[i][d] -= self.config.lr * dE[d]
        return loss

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"E": self.E, "W1": self.W1, "b1": self.b1,
                       "W2": self.W2, "b2": self.b2}, fh)

    def load(self, path: str) -> bool:
        try:
            with open(path, "r", encoding="utf-8") as fh:
                state = json.load(fh)
        except FileNotFoundError:
            return False
        self.E, self.W1, self.b1, self.W2, self.b2 = (
            state["E"], state["W1"], state["b1"], state["W2"], state["b2"])
        return True


def _rand(rows: int, cols: int) -> list:
    return [[random.gauss(0, 0.3) for _ in range(cols)] for _ in range(rows)]


# Purpose: Dataset builder that turns labeled text into padded id vectors,
#          and splits into train / val / test with a fixed seed.
def build_splits(examples: list, config: TrainConfig, tokenizer: CharTokenizer) -> dict:
    random.seed(config.random_seed)
    encoded = [(tokenizer.encode(text, config.seq_len), label) for text, label in examples]
    random.shuffle(encoded)
    n = len(encoded)
    train_end = int(n * 0.7)
    val_end = int(n * 0.85)
    return {"train": encoded[:train_end], "val": encoded[train_end:val_end],
            "test": encoded[val_end:]}


# Purpose: Train with mini-batch SGD; report loss each epoch and val accuracy.
def train(model: TinyTuner, splits: dict) -> list:
    history = []
    for epoch in range(model.config.epochs):
        batch_loss = 0.0
        data = splits["train"]
        for start in range(0, len(data), model.config.batch_size):
            for ids, label in data[start:start + model.config.batch_size]:
                batch_loss += model.step(ids, label)
        acc = evaluate(model, splits["val"])
        history.append(round(batch_loss / len(data), 4))
        if epoch % 8 == 0:
            print(f"epoch {epoch}: loss={history[-1]}, val_acc={acc}")
    return history


def evaluate(model: TinyTuner, data: list) -> float:
    correct = sum(1 for ids, label in data if model.predict(ids) == label)
    return correct / len(data)


# Purpose: Entry point — build a toy sentiment dataset and fine-tune the net.
def main() -> None:
    config = TrainConfig()
    examples = [
        ("good profit", 1), ("strong growth", 1), ("record earnings", 1),
        ("beat forecast", 1), ("bad loss", 0), ("weak sales", 0),
        ("sharp decline", 0), ("miss estimate", 0), ("solid results", 1),
        ("down quarter", 0), ("rising revenue", 1), ("falling margins", 0),
    ]
    tokenizer = CharTokenizer([text for text, _ in examples])
    model = TinyTuner(config, tokenizer)
    splits = build_splits(examples, config, tokenizer)
    history = train(model, splits)
    print("final_test_acc:", round(evaluate(model, splits["test"]), 3))
    print("loss_history:", history)
    model.save(config.checkpoint_path)
    model.load(config.checkpoint_path)  # prove round-trip persistence works
    print("reloaded_predicts:", [model.predict(tokenizer.encode("good profit", config.seq_len)) for _ in range(1)])


if __name__ == "__main__":
    main()
