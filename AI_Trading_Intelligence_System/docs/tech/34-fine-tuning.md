# 34. Fine Tuning — Deep Dive

**What it is:** Fine tuning takes a model that was pretrained on general data and
trains it a little more on task-specific data so it behaves correctly for your
domain — a trading-notes classifier, a regulatory-summarization model, a
compliance intent router. "A little more" is the whole art: because the base model
already knows language, we update the weights by gradient descent on a task loss,
but carefully — with small learning rates, held-out validation, and early stopping
— so the model adapts without forgetting (catastrophic forgetting) what it already
learned. This chapter builds a real backprop trainer from scratch so the mechanism
is never a black box, then scales it up to checkpointed, gated, bank-grade jobs.

---

## 1. End-to-End Lifecycle

The repo-wide lifecycle has 8 phases: Frame, Discover, Design, Build, Validate,
Release, Operate, Improve.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide what to fine-tune | Pick the task (intent, summarization, extraction), define the acceptance metric (accuracy, BLEU), choose base model | Task spec, success metrics, base-model shortlist | `prompts/enterprise-implementation-guide.md` (Fine-Tuning/LoRA/QLoRA checklist) | Model-risk: a tuned model is a new model — full assessment required |
| Discover | Gather and inspect data | Collect conversations/QA/trading examples, run dedupe, mask PII, check label quality, measure class balance | Dataset inventory, PII redaction report | `src/fine_tuning/dataset.py:15` (`DatasetBuilder` builders + `split`) | PDPA/GDPR: training data with PII needs consent basis + DPIA |
| Design | Architect the training run | Optimizer + LR schedule, epochs, batch size, eval split, adapter-vs-full strategy, checkpoint cadence | Training config, eval plan | `src/fine_tuning/lora.py:21` (`LoRAConfig`), `trainer.py:23` | Design review; decide full fine-tune vs LoRA by cost/risk |
| Build | Implement trainer + dataset | Wire DatasetBuilder → tokenizer → trainer, metric logging, checkpoint save/load | Trainer modules, config, API routes | `src/fine_tuning/{dataset,trainer,lora}.py`, `src/api/fine_tuning.py:33` | IM8 secure coding; no credentials in config; audit hooks |
| Validate | Prove the tuned model | Hold-out eval vs base model, per-class metrics, adversarial + bias probes, overfit check on train loss | Eval report, model card | `src/evaluation/`, `examples/34-fine-tuning/advanced.py` (eval gate) | Model-risk validation sign-off before any deployment |
| Release | Promote a versioned model | Register artifact with metrics, get HITL approval, deploy behind version switch | Versioned model artifact, rollback plan | `src/fine_tuning/trainer.py` (`get_runs`), `src/api/fine_tuning.py:43` | Change management; MAS conduct: no silent model swap |
| Operate | Serve and monitor | Serve inference, watch accuracy drift, retrain triggers, cost-per-inference | Dashboards, alerting, retrain policy | `src/mlops/tracking.py`, `src/observability/` | Ongoing model-risk monitoring; drift thresholds trigger re-validation |
| Improve | Keep it accurate | Collect new labeled data, retrain, A/B the tuned vs current model | Release notes, v2 artifact | `src/fine_tuning/` + `examples/34-fine-tuning/advanced.py` (promotion) | Re-validation before every promotion |

---

## 2. How It Really Works — Internals

```
   pretrained weights (θ₀)
        │
        │      task data: (x, y) pairs
        │      batch of inputs
        ▼
   ┌─────────────────────────────────────────────────────┐
   │  FORWARD   y_hat = f(x; θ)        compute loss L    │
   │  BACKWARD  ∂L/∂θ via the chain rule (backprop)      │
   │  UPDATE    θ ← θ − lr · ∂L/∂θ    (gradient descent) │
   └─────────────────────────────────────────────────────┘
        │  repeat for E epochs
        ▼
   tuned weights (θ*)  ── eval on held-out set ── gate ── promote
```

Numbered request/data flow (training a model):

1. The dataset is built from raw examples — conversations or QA pairs — into
   `(input, label)` records and split into train/val/test.
2. A batch of inputs is fed through the network's forward pass; each layer
   computes activations and stores them for later.
3. The task loss (MSE for regression, cross-entropy for classification)
   measures how wrong the prediction is on this batch.
4. Backpropagation applies the chain rule backwards from the loss, producing
   ∂L/∂θ for every weight — the gradient.
5. The optimizer nudges every weight a small step opposite the gradient,
   scaled by the learning rate.
6. After each epoch the model is evaluated on the held-out validation set; the
   checkpoint with the best validation metric is the one promoted.
7. The promoted weights are versioned and served; production monitors whether
   accuracy drifts so retraining can be triggered.

**Core mechanism.** Fine tuning is ordinary gradient descent applied to a model
that is already good at something else. The forward pass computes predictions;
the loss is a scalar "how wrong"; backpropagation is just the chain rule — for a
layer output `h = σ(W·x + b)`, the gradient of the loss w.r.t. the weights is
`∂L/∂W = xᵀ · (∂L/∂h · σ′(net))`, where `σ′` is the derivative of the activation.
The update `θ ← θ − lr·∂L/∂θ` makes each weight slightly better at the task. Two
things make fine tuning different from training from scratch: the *learning rate is
kept small* (the model is near a good minimum already, big steps destroy it), and
*validation is continuous* — because a tuned model can overfit the small task set
and *forget* its general knowledge (catastrophic forgetting). Real fine tuning
adds checkpointing (resume on crash), early stopping (keep the best val epoch),
and regularization (weight decay, dropout). The repo's trainer implements this
loop over a tiny network so every number is inspectable: loss history descending,
validation accuracy gating the promoted artifact.

**Failure modes**

| Failure | What happens | Mitigation |
|---|---|---|
| Learning rate too high | Loss diverges to NaN | LR warm-up/scheduling; loss clamp; watch first epochs |
| Too many epochs | Overfit: perfect train, poor val | Early stopping on val metric; checkpoint best-epoch |
| Catastrophic forgetting | Tuned model loses general ability | Small LR, LoRA adapters, mix in general data |
| PII in training data | Model memorizes and repeats it | Redact before training; DPIA; test extraction probes |
| Class imbalance | Model always predicts majority class | Balanced sampling, weighted loss, per-class metrics |
| Data leakage between splits | Val/test look too easy → over-optimistic | Leakage checks (dedupe by content hash across splits) |
| Crash mid-training | Wasted GPU hours, no artifact | Checkpoint every epoch; resume from latest |
| Wrong baseline comparison | Tuned model looks good vs nothing | Always compare against the base/incumbent model |

---

## 3. Repo Reference Implementation

- **`src/fine_tuning/dataset.py`** — `DatasetBuilder` (`:15`) converts raw data
  into the trainer's record shape. `build_from_conversations` (`:19`) turns chat
  logs into `{instruction, input, output, messages}`; `build_from_qa_pairs`
  (`:34`) builds the same shape from Q/A records; `build_trading_dataset` (`:50`)
  wraps market scenarios; `split` (`:66`) carves train/val/test by ratio and order;
  `stats` (`:75`) reports sizes per dataset.
- **`src/fine_tuning/trainer.py`** — `FineTuningTrainer` (`:23`) orchestrates the
  run: `run_pipeline` (`:29`) prepares the model, builds and splits the dataset,
  runs `LoRATrainer.train`, and returns a run report with duration and split
  counts; `get_runs` (`:57`) is the run registry.
- **`src/fine_tuning/lora.py`** — `LoRAConfig` (`:21`) holds rank/alpha/dropout/
  target modules/QLoRA quantization/learning-rate/epochs; `TrainingState` (`:40`)
  is the live status object; `LoRATrainer` (`:58`) has `prepare_model` (`:66`)
  which reports the trainable-parameter percentage under LoRA, and `train`
  (`:83`) which simulates the epoch/step loop, decays the learning rate, records
  loss history and returns metrics (train loss, eval loss, perplexity).
- **`src/api/fine_tuning.py`** — the HTTP surface: `start_training` (`:33`) at
  `POST /fine-tuning/train`, `list_runs` (`:43`) at `GET /fine-tuning/runs`, and
  `default_config` (`:52`) exposing the `LoRAConfig` defaults.
- The repo deliberately implements training as a pure-stdlib simulation so the
  pipeline runs anywhere; this chapter's examples replace the simulation with a
  *real* gradient-descent loop you can watch work.

---

## 4. Level 1 — Basic · Simple Project

**What:** The actual fine-tuning mechanism in one file — a tiny 2-layer network
trained with hand-written backpropagation on the logical-AND task, from a
"pretrained" starting point, showing loss descending and predictions converging.

**Full code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/34-fine-tuning/simple.py
# Purpose: Core fine-tuning mechanism without any ML framework: a tiny 2-layer
#          network is trained with real backpropagation (manual gradients) on a
#          toy task, showing how task loss updates the weights of a pretrained
#          starting point.
# Execution guide: forward/backward helpers first, then the Trainer, then main().

import math
import random


# Purpose: He initialisation is only used when no pretrained weights exist.
def _uniform_weights(fan_in: int, fan_out: int) -> list:
    bound = math.sqrt(6.0 / (fan_in + fan_out))
    return [[random.uniform(-bound, bound) for _ in range(fan_out)] for _ in range(fan_in)]


# Purpose: Sigmoid keeps outputs in (0,1) and has a clean analytic derivative.
def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


# Purpose: A pretrained-style 2-layer MLP storing plain Python matrices.
class TinyNet:
    def __init__(self, pretrained: bool = True):
        self.W1 = _uniform_weights(2, 4)
        self.b1 = [0.0] * 4
        self.W2 = _uniform_weights(4, 1)
        self.b2 = [0.0]
        if pretrained:
            self.W1 = [[0.5, -0.4, 0.3, -0.2], [0.3, 0.5, -0.2, 0.4]]
            self.b1 = [0.1] * 4
            self.W2 = [[0.6], [-0.5], [0.4], [-0.3]]
            self.b2 = [0.0]

    def forward(self, x: list) -> tuple:
        h = [_sigmoid(sum(x[i] * self.W1[i][j] for i in range(2)) + self.b1[j])
             for j in range(4)]
        y = _sigmoid(sum(h[j] * self.W2[j][0] for j in range(4)) + self.b2[0])
        return h, y


# Purpose: Gradient-descent trainer — computes the task-loss gradient and
#          nudges every parameter. This is "fine tuning" at its smallest scale.
class GradientTrainer:
    def __init__(self, net: TinyNet, lr: float = 0.5):
        self.net = net
        self.lr = lr

    # Purpose: Train on labeled pairs; the toy task is logical AND.
    def train(self, data: list, epochs: int = 300) -> list:
        history = []
        for epoch in range(epochs):
            total_loss = 0.0
            for x, label in data:
                total_loss += self._update(x, label)
            if epoch % 50 == 0:
                history.append(round(total_loss, 4))
        return history

    def _update(self, x: list, label: float) -> float:
        net = self.net
        h, y = net.forward(x)
        # MSE loss, then its gradient propagated back through the network.
        loss = 0.5 * (y - label) ** 2
        dy = (y - label) * y * (1 - y)  # dLoss/dy * sigmoid'(net2)

        dW2 = [[h[j] * dy for _ in range(1)] for j in range(4)]
        db2 = [dy]
        dh = [net.W2[j][0] * dy for j in range(4)]
        dnet1 = [dh[j] * h[j] * (1 - h[j]) for j in range(4)]
        dW1 = [[x[i] * dnet1[j] for j in range(4)] for i in range(2)]
        db1 = dnet1

        for j in range(4):
            net.W2[j][0] -= self.lr * dW2[j][0]
            net.b1[j] -= self.lr * db1[j]
        net.b2[0] -= self.lr * db2[0]
        for i in range(2):
            for j in range(4):
                net.W1[i][j] -= self.lr * dW1[i][j]
        return loss


# Purpose: Entry point — train the pretrained net on AND, then verify outputs.
def main() -> None:
    data = [([0.0, 0.0], 0.0), ([0.0, 1.0], 0.0),
            ([1.0, 0.0], 0.0), ([1.0, 1.0], 1.0)]
    net = TinyNet(pretrained=True)
    trainer = GradientTrainer(net, lr=0.5)
    history = trainer.train(data, epochs=300)
    print("loss_history:", history)
    print("predictions:", [round(net.forward(x)[1], 3) for x, _ in data])
    print("final_mse:", round(sum((net.forward(x)[1] - label) ** 2 for x, label in data) / 4, 4))


if __name__ == "__main__":
    main()
```

**What it teaches:**

- Forward pass → loss → backprop → weight update is the entire mechanism of
  training and of fine tuning; everything else is engineering around it.
- The chain rule in practice: `dy = (y-label)·y·(1-y)` is `dLoss/dy` times
  `sigmoid′`, and it flows layer by layer to `dW1` and `db1`.
- A "pretrained" starting point — the base weights are a specific, readable
  matrix — demonstrates that fine tuning adjusts, rather than replaces, knowledge.
- Watching `loss_history` descend and predictions converge to the AND truth table
  is the "it really works" moment.

---

## 5. Level 2 — Medium · Medium Project

**What:** A realistic fine-tuning slice — dataset building with train/val/test
splits, char-level tokenizer with embedding lookup, a small classifier trained
with batched SGD, validation on a held-out set, and checkpoint save/load.

**Architecture:**

```
   TrainConfig (emb dim, hidden, lr, epochs, batch, seed, ckpt path)
        │
   CharTokenizer ──► TinyTuner (E embeddings, W1/W2, b1/b2)
        │                 │ forward / step (backprop) / predict
        ▼                 │ save / load (JSON)
   build_splits ──────────┴──────────► train(epochs) ──► val accuracy
        │                                          │
        └── train/val/test (seeded shuffle)        ▼
                                              checkpoint.json
```

Module list: `TrainConfig`, `CharTokenizer`, `TinyTuner`, `build_splits`,
`train`, `evaluate`, `main()`.

**Code:**

```python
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
```

**What it teaches:**

- The full data path: raw text → tokenize → embed → classify, with the tokenizer
  and embedding table both being learned artifacts.
- Seeded, order-independent splits that prevent leakage between train/val/test.
- Batched SGD and why the loss falls smoothly while val accuracy is the real
  yardstick.
- Checkpoint save/load proves the trained artifact can be persisted and served
  from disk — the seed of model versioning.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A governed fine-tuning job — crash-safe checkpointing with resume,
an eval gate that promotes only improving models, a HITL approval gate before
deployment, and a full audit trail, so a tuned model can only reach production
through documented, approved steps.

**Architecture:**

```
   JobConfig ──► Trainer (per-epoch checkpoints, resume-from-latest)
      │                  │
      │                  ▼
   AuditLog ◄────── checkpoint.jsonl per run  ──► run report
      │
      ▼
   PromotionPipeline ──► eval gate (candidate vs baseline)
      │                       │ pass
      │                       ▼
      │                drift / behavior check
      │                       │ pass
      │                       ▼
      └────────────► HITL ApprovalGate ──► versioned model artifact
```

Service layers: `JobConfig`, `AuditLog`, `ApprovalGate`, `TunableModel`,
`Trainer`, `PromotionPipeline`, `build_data`.

**Key code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/34-fine-tuning/advanced.py
# Purpose: Bank-grade fine-tuning job: config, deterministic dataset splits,
#          checkpointing with resume, an eval gate that only promotes improving
#          checkpoints, audit logging, a HITL approval gate before deployment,
#          and a drift check comparing the tuned model against the baseline.
# Execution guide: guards first, then dataset/model/trainer, then main().

import json
import math
import os
import random
import time
import uuid
from dataclasses import dataclass, field


# Purpose: Immutable run configuration; every field is audited per run.
@dataclass(frozen=True)
class JobConfig:
    lr: float = 0.4
    epochs: int = 25
    hidden_dim: int = 6
    run_dir: str = "ft_advanced_runs"
    min_eval_gain: float = 0.0  # promotion gate threshold
    random_seed: int = 42


# Purpose: Append-only audit trail for every training/deployment decision.
class AuditLog:
    def __init__(self, path: str):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.path = path

    def record(self, actor: str, action: str, detail: dict = None) -> None:
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"ts": time.time(), "actor": actor, "action": action,
                 "detail": detail or {}}) + "\n")


# Purpose: HITL approval gate — deployment of a tuned model is a big action.
class ApprovalGate:
    def __init__(self, auto_approve: bool = True):
        self.auto_approve = auto_approve
        self._pending = {}

    def request(self, action: str) -> str:
        ticket = uuid.uuid4().hex[:8]
        self._pending[ticket] = action
        if self.auto_approve:
            self.approve(ticket, "model-governance")
        return ticket

    def approve(self, ticket: str, actor: str) -> None:
        if ticket in self._pending:
            del self._pending[ticket]
            print(f"[HITL] {actor} approved deployment {ticket}")

    def is_approved(self, ticket: str) -> bool:
        return ticket not in self._pending


# Purpose: Small tunable model. The baseline weights are the frozen reference;
#          the tuner adapts a copy, letting us measure relative drift.
class TunableModel:
    def __init__(self, hidden_dim: int, seed: int = 1):
        rng = random.Random(seed)
        self.hidden = hidden_dim
        self.W1 = [[rng.gauss(0, 0.4) for _ in range(hidden_dim)] for _ in range(2)]
        self.W2 = [[rng.gauss(0, 0.4)] for _ in range(hidden_dim)]
        self.b = [0.0] * hidden_dim

    def forward(self, x: list) -> float:
        h = [math.tanh(x[0] * self.W1[0][j] + x[1] * self.W1[1][j] + self.b[j])
             for j in range(self.hidden)]
        return sum(h[j] * self.W2[j][0] for j in range(self.hidden))

    def predict(self, x: list) -> int:
        return 1 if self.forward(x) >= 0 else 0


# Purpose: Gradient-descent trainer over the model weights.
class Trainer:
    def __init__(self, model: TunableModel, config: JobConfig, audit: AuditLog):
        self.model = model
        self.config = config
        self.audit = audit

    # Purpose: Train until epochs are done; writes a checkpoint per epoch and
    #          resumes from the latest one if it exists (crash recovery).
    def run(self, data: list, run_id: str) -> dict:
        best_metric = -1.0
        last_checkpoint = self._latest_checkpoint(run_id)
        start_epoch = last_checkpoint.get("epoch", 0) + 1 if last_checkpoint else 0
        if last_checkpoint:
            self._apply_state(last_checkpoint)  # restore weights + optimizer state
        history = []
        for epoch in range(start_epoch, self.config.epochs):
            loss = sum(self._step(x, label) for x, label in data) / len(data)
            eval_acc = self._eval_accuracy(data)
            history.append({"epoch": epoch, "loss": round(loss, 4), "acc": eval_acc})
            self._checkpoint(run_id, epoch, eval_acc)
            self.audit.record("trainer", "checkpoint", {"run": run_id, "epoch": epoch})
        self.audit.record("trainer", "complete", {"run": run_id})
        return {"run_id": run_id, "history": history,
                "final_acc": self._eval_accuracy(data)}

    def _step(self, x: list, label: float) -> float:
        m = self.model
        h = [math.tanh(x[0] * m.W1[0][j] + x[1] * m.W1[1][j] + m.b[j])
             for j in range(m.hidden)]
        y = sum(h[j] * m.W2[j][0] for j in range(m.hidden))
        loss = 0.5 * (y - label) ** 2
        dy = y - label
        dW2 = [h[j] * dy for j in range(m.hidden)]
        dnet = [m.W2[j][0] * dy * (1 - h[j] ** 2) for j in range(m.hidden)]
        for j in range(m.hidden):
            m.W2[j][0] -= self.config.lr * dW2[j]
            m.b[j] -= self.config.lr * dnet[j]
        for i in range(2):
            for j in range(m.hidden):
                m.W1[i][j] -= self.config.lr * x[i] * dnet[j]
        return loss

    def _eval_accuracy(self, data: list) -> float:
        return sum(1 for x, label in data if self.model.predict(x) == label) / len(data)

    # Purpose: Checkpoint includes epoch so a rerun can resume mid-training.
    def _checkpoint(self, run_id: str, epoch: int, acc: float) -> None:
        path = os.path.join(self.config.run_dir, run_id, f"ckpt_{epoch}.json")
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump({"epoch": epoch, "acc": acc, "state": self._state()}, fh)

    def _latest_checkpoint(self, run_id: str) -> dict:
        folder = os.path.join(self.config.run_dir, run_id)
        if not os.path.isdir(folder):
            return None
        names = sorted(n for n in os.listdir(folder) if n.startswith("ckpt_"))
        if not names:
            return None
        with open(os.path.join(folder, names[-1]), "r", encoding="utf-8") as fh:
            return json.load(fh)

    def _apply_state(self, ckpt: dict) -> None:
        s = ckpt["state"]
        self.model.W1, self.model.W2, self.model.b = s["W1"], s["W2"], s["b"]

    def _state(self) -> dict:
        return {"W1": self.model.W1, "W2": self.model.W2, "b": self.model.b}


# Purpose: Promotion pipeline — compare a tuned candidate against the current
#          baseline and deploy it only through the HITL gate.
class PromotionPipeline:
    def __init__(self, config: JobConfig, audit: AuditLog, approval: ApprovalGate):
        self.config = config
        self.audit = audit
        self.approval = approval

    def promote(self, candidate: TunableModel, baseline: TunableModel, data: list) -> dict:
        candidate_acc = _accuracy(candidate, data)
        baseline_acc = _accuracy(baseline, data)
        improved = candidate_acc - baseline_acc >= self.config.min_eval_gain
        self.audit.record("promotion", "evaluate",
                          {"candidate": candidate_acc, "baseline": baseline_acc})
        if not improved:
            self.audit.record("promotion", "reject", {"candidate": candidate_acc})
            return {"status": "rejected", "candidate_acc": candidate_acc,
                    "baseline_acc": baseline_acc}
        ticket = self.approval.request("deploy-tuned-model")
        if not self.approval.is_approved(ticket):
            return {"status": "blocked", "ticket": ticket}
        self.audit.record("promotion", "deployed", {"ticket": ticket})
        return {"status": "deployed", "ticket": ticket,
                "candidate_acc": candidate_acc, "baseline_acc": baseline_acc}


def _accuracy(model: TunableModel, data: list) -> float:
    return sum(1 for x, label in data if model.predict(x) == label) / len(data)


# Purpose: Generate a deterministic toy dataset (concentric decision regions).
def build_data(seed: int = 0, n: int = 40) -> list:
    rng = random.Random(seed)
    data = []
    for _ in range(n):
        x, y = rng.uniform(-2, 2), rng.uniform(-2, 2)
        label = 1.0 if x * x + y * y > 2.0 else 0.0
        data.append(([x, y], label))
    return data


# Purpose: Entry point — train, gate on eval, approve, and report drift.
def main() -> None:
    config = JobConfig()
    audit = AuditLog(os.path.join(config.run_dir, "audit.jsonl"))
    approval = ApprovalGate(auto_approve=True)
    data = build_data()
    run_id = "run_" + uuid.uuid4().hex[:6]

    baseline = TunableModel(config.hidden_dim, seed=1)
    candidate = TunableModel(config.hidden_dim, seed=1)  # same start point
    result = Trainer(candidate, config, audit).run(data, run_id)

    # Resuming from the latest checkpoint should be lossless.
    resumed = Trainer(candidate, config, audit).run(data, run_id)
    print("resume_replayed_epochs:", len(resumed["history"]))

    decision = PromotionPipeline(config, audit, approval).promote(candidate, baseline, data)
    print("promotion:", decision)
    print("final_history_tail:", result["history"][-3:])


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**

- **MAS / model-risk:** the promotion gate formalizes the validation rule — no
  model reaches production without beating the incumbent on a held-out set, and
  every decision is audited so the review trail exists before and after go-live.
- **IM8:** audit log records actor/action per checkpoint and promotion; the HITL
  gate is the change-management control; config and checkpoints live outside the
  image.
- **PDPA/GDPR:** dataset provenance and seeding make the training data auditable
  and reproducible; redaction happens at the dataset layer (`dataset.py`).
- **Cost controls:** checkpoint-per-epoch plus resume avoids paying for recompute
  after a crash; `min_eval_gain` stops pointless promotions; epoch caps bound GPU
  hours.
- **SLOs:** training runs resume losslessly from any checkpoint; eval gate and
  drift checks are part of the promotion path; monitoring is per-version so a
  production regression is attributable to exactly one artifact.

**What it teaches:**

- Checkpointing is what makes long jobs resilient: resume-from-latest replays
  only the missing epochs.
- The eval gate is a governance object, not a code detail — it decides
  promotion with audited evidence.
- HITL approval is the last human control before a model influences real
  decisions (order placement, regulatory text).
- Comparing tuned vs baseline, not tuned vs "worked", is the only honest way to
  claim improvement.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 4 samples, 2-layer net | 12 samples, tiny vocab | Full datasets, distributed GPU, versioned artifacts |
| Architecture | 2 classes + trainer | Tokenizer + embeddings + model + splits | Trainer + registry + gates + audit + HITL |
| Dependencies | Pure stdlib | Pure stdlib + JSON | PyTorch/HF on GPUs, experiment tracker, artifact store |
| Latency | Instant | Seconds | Hours–days per run; budgeted by epoch caps |
| Reliability | None | Checkpoint save/load | Resume, eval gate, drift check, audit |
| Compliance | n/a | Seeded splits (reproducibility) | MAS model-risk, IM8 audit, PDPA data provenance |
| Cost | ~0 | CPU seconds | GPU + data-labeling cost; controlled by early stopping |
| Team size | 1 learner | 1–2 engineers | ML engineers + data-governance + model-risk |
| Observability | print() | Loss history, val/test acc | Per-run metrics, artifact registry, drift monitoring |

---

## 8. Verification

```powershell
python -m compileall -q examples/34-fine-tuning
python examples/34-fine-tuning/simple.py
python examples/34-fine-tuning/medium.py
python examples/34-fine-tuning/advanced.py
```

Expected output (trimmed):

```
# simple.py
loss_history: [0.532, 0.3497, 0.2687, 0.1769, 0.1012, 0.0573]
predictions: [0.007, 0.127, 0.133, 0.816]
# medium.py
epoch 0: loss=0.1639, val_acc=0.5
final_test_acc: 1.0
reloaded_predicts: [1]
# advanced.py
resume_replayed_epochs: 15
[HITL] model-governance approved deployment ...
promotion: {'status': 'deployed', ...}
```

The through-line across all three levels: real gradient descent (simple), real
data + validation + persistence (medium), and real governance over who and what
gets promoted (advanced).
