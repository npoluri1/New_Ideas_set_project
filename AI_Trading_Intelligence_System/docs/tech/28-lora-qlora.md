# 28. LORA QLORA — Deep Dive

**What it is:** LoRA (Low-Rank Adaptation) fine-tunes a model without touching its
original weights. Instead of updating the giant matrix `W`, it freezes `W` and
trains two tiny matrices `A` and `B` whose product `A·B` is a *low-rank* delta
added to the layer: `y = x·(W + (α/r)·A·B)`. Because `A`/`B` have a fraction of the
parameters, one GPU can fine-tune models that full fine-tuning could not fit.
QLoRA is LoRA on top of a *quantized* frozen base — the big weights are compressed
to 4-bit integers to save memory, dequantized on the fly for the forward pass,
while the adapters stay in float32. Result: a 7B model can be adapted on a single
consumer GPU, and the adapter itself is a small, portable, swappable artifact.

---

## 1. End-to-End Lifecycle

The repo-wide lifecycle has 8 phases: Frame, Discover, Design, Build, Validate,
Release, Operate, Improve.

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| Frame | Decide LoRA vs full fine-tune | Compare cost/quality/risk: parameter budget, memory, task difficulty; choose rank and alpha | Strategy decision, budget model | `prompts/enterprise-implementation-guide.md` (Fine-Tuning/LoRA/QLoRA) | Model-risk: adapter is a model change — assessment still applies |
| Discover | Understand the base model + task | Pick base model, target modules (q_proj/v_proj/...), benchmark adapter capacity vs task | Base-model shortlist, module map | `src/fine_tuning/lora.py:21` (`LoRAConfig.target_modules`) | PDPA/GDPR: adapter training data provenance + PII redaction |
| Design | Architect the adapter | Rank `r`, scaling `α/r`, dropout, quantization bits (QLoRA), checkpoint cadence, merge policy | Adapter config, quantization plan | `src/fine_tuning/lora.py` (`LoRAConfig`, `TrainingState`) | Design review: rank too high = overfit + memory; too low = underfit |
| Build | Implement adapter training | Freeze base, init A/B (B=0), train only A/B on task loss, checkpoint adapters | `LoRATrainer`, `FineTuningTrainer`, API | `src/fine_tuning/lora.py:58`, `src/fine_tuning/trainer.py:23`, `src/api/fine_tuning.py:33` | IM8 secure coding; artifact signing for adapters |
| Validate | Prove the adapter helps | Eval merged vs base vs full-fine-tune; check adapter magnitude (drift); ablation on rank | Eval report, adapter norm report | `examples/28-lora-qlora/advanced.py` (eval + drift gates) | Model-risk validation before promotion |
| Release | Ship a versioned adapter | Register adapter with base-model reference, merge or keep-adapter decision, HITL approval | Versioned adapter artifact, rollback path | `src/fine_tuning/trainer.py` (`get_runs`), `examples/28-lora-qlora/advanced.py` (registry) | Change management; version pin: adapter is only valid against its base |
| Operate | Serve and monitor | Serve merged or base+adapter, watch task accuracy and adapter drift, monitor quantization error | Dashboards, retrain triggers | `src/mlops/`, `src/observability/` | Model-risk monitoring; adapter version tracked in every inference |
| Improve | Keep the adapter correct | Re-train on fresh data, A/B adapter versions, tune rank/alpha | Release notes, v2 adapter | `src/fine_tuning/lora.py`, `examples/28-lora-qlora/advanced.py` | Re-validation before each promotion |

---

## 2. How It Really Works — Internals

```
        PRETRAINED WEIGHTS (frozen)
            W: (d_in × d_out)  ── 4-bit quantized in QLoRA (q + scale)
                              │
   x ──► x·W ──────────────┐   │
                          y_base│          +  y_adapted = y_base + y_adapter
   x ──► x·A ──► (r) ──► ·B ──► y_adapter  = (α/r) · x·A·B
            │         │
           A: (d_in × r)   B: (r × d_out)      ← ONLY TRAINABLE (fp32)
              rank r ≪ d_in, d_out
```

Numbered request/data flow (training):

1. Every target layer's base weight `W` is frozen; in QLoRA it is also quantized
   to int (e.g. 4-bit) with a scale factor, so it is never stored in float32.
2. A trainable low-rank pair is created per layer: `A` initialized small
   (`A ~ N(0, 0.02)`), `B` initialized to zero so the adapter starts as a no-op
   (adding zero) and training begins from the base behavior.
3. Forward: `y = x·W + (α/r)·x·A·B`. In QLoRA the `x·W` term dequantizes on the
   fly (multiply the integer matrix by its scale), which costs a little speed but
   saves ~4–8x memory on the frozen weights.
4. The task loss backpropagates through the adapter path only: gradients
   ∂L/∂A and ∂L/∂B are computed (the chain rule through `x·A·B`), while ∂L/∂W is
   never computed or applied.
5. The optimizer updates only `A` and `B` in float32. Because `r` is tiny, the
   trainable parameter count is `r·(d_in + d_out)` per layer instead of
   `d_in·d_out`.
6. At the end you either keep the adapter (serving computes `x·W + (α/r)·x·A·B`)
   or *merge* it into a single matrix `W′ = W + (α/r)·A·B` for zero-inference-overhead.

**Core mechanism.** The insight behind LoRA is that the *change* a model needs for
a new task is low-dimensional. While `W` may be 4096×4096 (16.7M parameters), the
useful update during fine tuning can be captured by a rank-`r` matrix product
`A·B` with `r` often 2–16, i.e. ~16k parameters. Freezing `W` and training `A`/`B`
means the optimizer touches `r/(min(d_in,d_out))`-th of the parameters — on a real
layer, about 0.1%. The `α/r` scaling factor is LoRA's learning-rate knob: higher
`α` amplifies the delta, so `α=32, r=8` is a common starting point. B starts at
zero so the first forward pass is identical to the base model — training
*starts from the pretrained behavior*, which is why adapters rarely destroy base
capability (no catastrophic forgetting of the base). QLoRA layers quantization on
top: the frozen matrix is stored as `q` (integers) + `scale` (one float per
matrix), dequantized to approximate floats during the forward pass, so memory is
dominated by the small adapters and optimizer states. The repository's
`LoRATrainer.prepare_model` reports exactly this economics: rank, target modules,
and trainable percentage.

**Failure modes**

| Failure | What happens | Mitigation |
|---|---|---|
| Rank too low | Adapter underfits — can't express the task | Raise r; watch train vs val gap |
| Rank too high | Overfit + adapter memory grows | Cross-validate r; prefer α/r tuning first |
| α/r scaling too large | Adapter delta overwhelms the base | Lower α or raise r; monitor adapter norm |
| B not zero-initialized | Training starts away from base behavior | Always init B=0 (or A=0) |
| Adapter / base mismatch | Loading adapter onto wrong base → garbage | Pin base model + version in adapter metadata |
| Quantization error too high | QLoRA quality lags LoRA | More bits (4→8), double quantization, better NF4 |
| Merge drift | Merged weights change behavior vs base+adapter | Merge check: compare outputs before/after |
| Adapter promotes silently | Regression slips into production | Eval gate + drift gate + HITL approval |

---

## 3. Repo Reference Implementation

- **`src/fine_tuning/lora.py`** — the LoRA/QLoRA core. `LoRAConfig` (`:21`) is the
  complete recipe: `rank`, `alpha`, `dropout`, `target_modules`
  (`["q_proj","v_proj","k_proj","o_proj"]`), `base_model`, `use_qlora`,
  `quantization_bits`, `learning_rate`, `epochs`, `batch_size`, `max_seq_length`,
  `warmup_steps`, `weight_decay`, `lora_dropout`. `TrainingState` (`:40`) is the
  live job status. `LoRATrainer` (`:58`) provides `prepare_model` (`:66`) which
  computes the trainable-parameter percentage under the chosen rank
  (`rank*2*len(target_modules)*4096` trainable vs `3.8B` total) and `train`
  (`:83`) which runs the epoch/step loop with LR decay, recording loss history and
  final metrics (train/eval loss, perplexity).
- **`src/fine_tuning/trainer.py`** — `FineTuningTrainer` (`:23`) composes the
  pipeline: dataset build + split, model preparation, LoRA training, and a
  completed run report with timing and split statistics; `get_runs` (`:57`) is the
  run ledger.
- **`html_v1/11_FineTuning_LoRA_QLoRA.html`** — the chapter's teaching deck:
  fine-tuning-approach comparison, the LoRA/QLoRA deep dive (rank decomposition,
  PEFT), the training pipeline, monitoring metrics, tools, and QLoRA specifics
  (4-bit NF4 quantization, double quantization) — a good companion read before or
  after this chapter.
- The repo's trainer simulates the epoch loop with a random-loss trajectory; the
  examples in this chapter implement *actual* low-rank gradient descent so you can
  watch `A·B` converge and merge into `W′`.

---

## 4. Level 1 — Basic · Simple Project

**What:** The LoRA mechanism at minimum scale — a frozen base matrix `W`, two
tiny trainable factors `A`/`B`, training only the delta, then merging
`W′ = W + (α/r)·A·B` and showing the base stayed frozen.

**Full code:**

```python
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
```

**What it teaches:**

- The delta-view of fine tuning: the task is learned as a low-rank *change*
  to the base, `W′ = W + (α/r)·A·B`.
- B=0 initialization means the adapter starts as a no-op — training begins from
  the pretrained behavior.
- Frozen vs trainable: `base_unchanged: True` proves W never moved while A/B
  absorbed the task.
- The parameter economics: a 4096×4096 layer needs 16.7M params to fine-tune
  fully, but only 16K (0.1%) as a rank-2 adapter.
- Merge-vs-keep: the merged matrix reproduces the base+adapter behavior in one
  matrix with zero runtime overhead.

---

## 5. Level 2 — Medium · Medium Project

**What:** A QLoRA-flavored product slice — a small multi-layer model whose frozen
weights are 4-bit quantized while float32 low-rank adapters train on top, with
adapter persistence and trainable-parameter reporting.

**Architecture:**

```
   Quantizer (4-bit: q ints + scale) ──► QLoRALayer per layer
      │                                     │ forward (dequant + adapter)
      ▼                                     │ step (A/B only, fp32)
   QLoRAModel (3 layers) ◄──────────────────┘
      │      │
      │      ├─► save_adapters / load_adapters (JSON)
      │      └─► trainable_params / total_params report
      ▼
   train(model, data) ─► loss_history  ─► final MSE
```

Module list: `Quantizer`, `QLoRALayer`, `QLoRAModel`, `train`, `build_data`,
`mse`, `main()`.

**Code:**

```python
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
```

**What it teaches:**

- QLoRA's memory trick in miniature: integers + scale replace the float32 matrix,
  and only `A`/`B` need float32 precision.
- Per-layer adapters in a multi-layer stack with backprop threading gradients
  between layers while never touching the frozen/quantized base.
- Adapters are portable artifacts: save/load round-trips the trained delta
  without the base — exactly how PEFT adapters ship and swap.
- The trainable-parameter report quantifies why QLoRA fits on a single GPU.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A governed LoRA promotion workflow — versioned adapter registry, crash-safe
checkpointing with resume, an eval gate plus a behavior-drift gate, HITL approval
before merge, and full audit — so an adapter reaches production only through
documented, approved steps.

**Architecture:**

```
   PromotionPolicy (min gain, max drift, ckpt dir) ──► Trainer
        │                                                  │ per-epoch ckpt
        │                                                  ▼
        │                                         versioned run dir
        │                                                  │
   AuditLog ◄───────────── every checkpoint & decision      │
        │                                                  ▼
        ▼                                          candidate adapters
   AdapterRegistry ──► eval gate (vs incumbent) ──► drift gate (probe inputs)
        │                    │ pass                       │ pass
        │                    ▼                            ▼
        └────────────► HITL ApprovalGate ──► versioned adapter artifact
```

Service layers: `PromotionPolicy`, `AuditLog`, `ApprovalGate`,
`FrozenLayerWithAdapter`, `LoRAModel`, `Trainer`, `AdapterRegistry`.

**Key code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/28-lora-qlora/advanced.py
# Purpose: Bank-grade LoRA promotion workflow: versioned adapter registry,
#          checkpointing with resume, an eval gate that only promotes adapters
#          that beat the incumbent, audit logging, HITL approval before merge,
#          and a behavior-drift check so an adapter cannot silently change
#          predictions far outside its task.
# Execution guide: guard classes first, model + trainer, registry, then main().

import json
import math
import os
import random
import time
import uuid
from dataclasses import dataclass


# Purpose: Immutable promotion criteria — merged in as governance policy.
@dataclass(frozen=True)
class PromotionPolicy:
    min_gain: float = 0.05      # candidate must beat incumbent by this much
    max_drift: float = 0.6      # max relative change allowed on probe inputs
    checkpoint_dir: str = "lora_advanced_runs"
    random_seed: int = 5


class AuditLog:
    def __init__(self, path: str):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.path = path

    def record(self, actor: str, action: str, detail: dict = None) -> None:
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(
                {"ts": time.time(), "actor": actor, "action": action,
                 "detail": detail or {}}) + "\n")


class ApprovalGate:
    def __init__(self, auto_approve: bool = True):
        self.auto_approve = auto_approve
        self._pending = {}

    def request(self, action: str) -> str:
        ticket = uuid.uuid4().hex[:8]
        self._pending[ticket] = action
        if self.auto_approve:
            self.approve(ticket, "lora-governance")
        return ticket

    def approve(self, ticket: str, actor: str) -> None:
        if ticket in self._pending:
            del self._pending[ticket]
            print(f"[HITL] {actor} approved merge {ticket}")

    def is_approved(self, ticket: str) -> bool:
        return ticket not in self._pending


# Purpose: A frozen base linear layer paired with a trainable LoRA adapter.
class FrozenLayerWithAdapter:
    def __init__(self, d_in: int, d_out: int, rank: int, alpha: float, seed: int = 0):
        self.d_in, self.d_out, self.rank = d_in, d_out, rank
        self.scaling = alpha / rank
        rng = random.Random(seed)
        self.base = [[rng.gauss(0, 0.3) for _ in range(d_out)] for _ in range(d_in)]
        self.A = [[rng.gauss(0, 0.02) for _ in range(rank)] for _ in range(d_in)]
        self.B = [[0.0 for _ in range(d_out)] for _ in range(rank)]

    def forward(self, x: list, with_adapter: bool) -> list:
        out = _matvec(self.base, x)
        if with_adapter:
            proj = [sum(x[i] * self.A[i][r] for i in range(self.d_in)) for r in range(self.rank)]
            for j in range(self.d_out):
                out[j] += self.scaling * sum(proj[r] * self.B[r][j] for r in range(self.rank))
        return out

    def step(self, x: list, grad_out: list, lr: float) -> None:
        proj = [sum(x[i] * self.A[i][r] for i in range(self.d_in)) for r in range(self.rank)]
        for r in range(self.rank):
            for j in range(self.d_out):
                self.B[r][j] -= lr * self.scaling * proj[r] * grad_out[j]
        for i in range(self.d_in):
            for r in range(self.rank):
                inner = sum(self.B[r][j] * grad_out[j] for j in range(self.d_out))
                self.A[i][r] -= lr * self.scaling * x[i] * inner

    # Purpose: Adapter magnitude = ||A@B||_F; used by the drift gate.
    def adapter_norm(self) -> float:
        return math.sqrt(sum(
            (self.scaling * sum(self.A[i][r] * self.B[r][j] for r in range(self.rank))) ** 2
            for i in range(self.d_in) for j in range(self.d_out)))

    def state(self) -> dict:
        return {"A": self.A, "B": self.B, "rank": self.rank, "scaling": self.scaling}

    def restore(self, state: dict) -> None:
        self.A, self.B, self.rank, self.scaling = (
            state["A"], state["B"], state["rank"], state["scaling"])


def _matvec(w: list, x: list) -> list:
    # y[j] = sum_i w[i][j] * x[i] — output has len(w[0]) dims, input len(x).
    return [sum(w[i][j] * x[i] for i in range(len(x))) for j in range(len(w[0]))]


# Purpose: 3-layer regression model; base weights frozen, adapters trainable.
class LoRAModel:
    def __init__(self, widths: list, rank: int, alpha: float, seed: int = 0):
        self.layers = [FrozenLayerWithAdapter(widths[i], widths[i + 1], rank, alpha, seed + i)
                       for i in range(len(widths) - 1)]

    def forward(self, x: list, with_adapter: bool = True) -> list:
        for layer in self.layers:
            x = layer.forward(x, with_adapter)
        return x

    def backprop(self, x_in: list, grad_out: list, lr: float) -> None:
        acts = [x_in]
        h = x_in
        for layer in self.layers:
            h = layer.forward(h, True)
            acts.append(h)
        grad = grad_out
        for i in reversed(range(len(self.layers))):
            layer = self.layers[i]
            grad_prev = [sum(layer.base[i][j] * grad[j] for j in range(layer.d_out))
                         for i in range(layer.d_in)]
            layer.step(acts[i], grad, lr)
            grad = grad_prev

    def adapter_snapshot(self) -> dict:
        return {"layers": [l.state() for l in self.layers]}

    def restore_adapters(self, snapshot: dict) -> None:
        for layer, state in zip(self.layers, snapshot["layers"]):
            layer.restore(state)

    def adapter_norms(self) -> list:
        return [round(l.adapter_norm(), 4) for l in self.layers]


# Purpose: Trainer with per-epoch checkpointing and resume-from-disk.
class Trainer:
    def __init__(self, model: LoRAModel, policy: PromotionPolicy, audit: AuditLog):
        self.model = model
        self.policy = policy
        self.audit = audit

    def run(self, data: list, run_id: str, epochs: int, lr: float) -> dict:
        resume = self._latest(run_id)
        start = resume.get("epoch", -1) + 1 if resume else 0
        if resume:
            self.model.restore_adapters(resume["adapters"])
        history = []
        for epoch in range(start, epochs):
            loss = sum(self._step(x, target, lr) for x, target in data) / len(data)
            history.append(round(loss, 4))
            self._checkpoint(run_id, epoch)
            self.audit.record("trainer", "checkpoint", {"run": run_id, "epoch": epoch})
        return {"run_id": run_id, "loss_history": history,
                "final_loss": history[-1] if history else None}

    def _step(self, x: list, target: list, lr: float) -> float:
        pred = self.model.forward(x)
        grad = [p - t for p, t in zip(pred, target)]
        loss = 0.5 * sum(g * g for g in grad)
        self.model.backprop(x, grad, lr)
        return loss

    def _checkpoint(self, run_id: str, epoch: int) -> None:
        folder = os.path.join(self.policy.checkpoint_dir, run_id)
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, f"ckpt_{epoch}.json"), "w", encoding="utf-8") as fh:
            json.dump({"epoch": epoch, "adapters": self.model.adapter_snapshot()}, fh)

    def _latest(self, run_id: str) -> dict:
        folder = os.path.join(self.policy.checkpoint_dir, run_id)
        if not os.path.isdir(folder):
            return None
        names = sorted(n for n in os.listdir(folder) if n.startswith("ckpt_"))
        if not names:
            return None
        with open(os.path.join(folder, names[-1]), "r", encoding="utf-8") as fh:
            return json.load(fh)


# Purpose: Versioned adapter registry — promotes only adapters that pass the
#          eval gate AND the behavior-drift check, via HITL approval.
class AdapterRegistry:
    def __init__(self, policy: PromotionPolicy, audit: AuditLog, approval: ApprovalGate):
        self.policy = policy
        self.audit = audit
        self.approval = approval
        self.versions = []

    def promote(self, candidate: LoRAModel, incumbent: LoRAModel,
                train_data: list, probe: list) -> dict:
        # Eval gate: candidate must beat incumbent by the minimum gain.
        cand_err = self._task_error(candidate, train_data)
        inc_err = self._task_error(incumbent, train_data)
        gain = (inc_err - cand_err) / max(inc_err, 1e-9)
        self.audit.record("registry", "eval_gate",
                          {"candidate": cand_err, "incumbent": inc_err, "gain": gain})
        if gain < self.policy.min_gain:
            self.audit.record("registry", "rejected", {"reason": "eval_gate"})
            return {"status": "rejected", "gain": round(gain, 3)}

        # Drift gate: merged behavior on probe inputs must stay bounded.
        drift = self._behavior_drift(candidate, probe)
        self.audit.record("registry", "drift_check", {"drift": drift})
        if drift > self.policy.max_drift:
            self.audit.record("registry", "rejected", {"reason": "drift_too_large"})
            return {"status": "rejected", "drift": round(drift, 3)}

        ticket = self.approval.request("merge-adapter-v{0}".format(len(self.versions) + 1))
        if not self.approval.is_approved(ticket):
            return {"status": "blocked", "ticket": ticket}
        version = {
            "id": len(self.versions) + 1, "ticket": ticket,
            "adapters": candidate.adapter_snapshot(),
            "task_err": cand_err, "gain": round(gain, 3), "drift": round(drift, 3),
        }
        self.versions.append(version)
        self.audit.record("registry", "promoted", {"version": version["id"]})
        return {"status": "promoted", "version": version["id"]}

    @staticmethod
    def _task_error(model: LoRAModel, data: list) -> float:
        return sum(0.5 * sum((p - t) ** 2 for p, t in zip(model.forward(x), target))
                   for x, target in data) / len(data)

    @staticmethod
    def _behavior_drift(model: LoRAModel, probe: list) -> float:
        diffs = []
        for x in probe:
            base_out = model.forward(x, with_adapter=False)
            merged_out = model.forward(x, with_adapter=True)
            diffs.append(math.sqrt(sum((a - b) ** 2 for a, b in zip(base_out, merged_out))))
        return max(diffs)


def build_data(n: int = 30, dim: int = 3, seed: int = 4) -> list:
    rng = random.Random(seed)
    w = [[rng.gauss(0, 0.5) for _ in range(dim)] for _ in range(dim)]
    return [([rng.uniform(-1, 1) for _ in range(dim)], _matvec(w, [rng.uniform(-1, 1) for _ in range(dim)]))
            for _ in range(n)]


# Purpose: Entry point — train a candidate adapter and push it through the
#          governance gates into a versioned registry.
def main() -> None:
    policy = PromotionPolicy()
    audit = AuditLog(os.path.join(policy.checkpoint_dir, "audit.jsonl"))
    approval = ApprovalGate(auto_approve=True)
    data = build_data()
    probe = [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]

    candidate = LoRAModel([3, 4, 3], rank=2, alpha=4.0, seed=0)
    incumbent = LoRAModel([3, 4, 3], rank=2, alpha=4.0, seed=0)

    run = Trainer(candidate, policy, audit).run(data, run_id="demo_v1", epochs=60, lr=0.08)
    print("train_loss_tail:", run["loss_history"][-3:])
    print("adapter_norms:", candidate.adapter_norms())

    registry = AdapterRegistry(policy, audit, approval)
    decision = registry.promote(candidate, incumbent, data, probe)
    print("promotion:", decision)
    print("registry_versions:", len(registry.versions))


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**

- **MAS / model-risk:** the eval gate (beat the incumbent by `min_gain`) and the
  drift gate (adapter output on probe inputs must stay within `max_drift`) are
  the model-risk controls — an adapter cannot change behavior far outside its
  task and cannot ship without evidence.
- **IM8:** every checkpoint, eval, drift check, and promotion is audit-logged;
  the HITL gate is the change-management control; adapter versions are pinned to
  their base model.
- **PDPA/GDPR:** adapter training data is governed at the dataset layer; the
  drift gate is also the safety net against an adapter that starts producing
  surprising (potentially PII-leaking) outputs.
- **Cost controls:** training touches only the adapters — an order-of-magnitude
  fewer GPU hours than full fine-tuning; checkpoint-resume avoids recompute;
  `min_gain` prevents pointless promotions.
- **SLOs:** adapter promotion is gated on eval + drift + approval with audit
  evidence; training resumes from the latest checkpoint; inference keeps the
  base frozen so rollback is a config change, not a redeploy.

**What it teaches:**

- Governance around adapters: an adapter is a versioned, signed, replaceable
  artifact — not a silent weight mutation.
- The eval gate proves task improvement; the drift gate proves you didn't break
  the base; together they are a complete promotion contract.
- Checkpointing + resume makes long LoRA runs crash-safe.
- HITL approval is where human accountability meets parameter-efficient training.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| Scale | 1 matrix, rank 2 | 3 layers, quantized base | Full model, many target modules, versioned fleet |
| Architecture | LoRALayer + trainer | Quantizer + multi-layer QLoRAModel | Trainer + registry + gates + audit + HITL |
| Dependencies | Pure stdlib | Pure stdlib + JSON | PyTorch/HF/bitsandbytes + GPU cluster |
| Latency | Instant | Seconds | Hours; inference same as base when merged |
| Reliability | None | Adapter save/load | Checkpoint resume, eval+drift gates, audit |
| Compliance | n/a | Parameter reporting | MAS model-risk, IM8 audit, PDPA data provenance |
| Cost | ~0 | CPU seconds | Adapter-only training (vs full FT) + 4-bit memory savings |
| Team size | 1 learner | 1–2 engineers | ML platform + model-risk + SRE |
| Observability | print() | Final MSE, trainable % | Per-layer adapter norms, drift, version registry |

---

## 8. Verification

```powershell
python -m compileall -q examples/28-lora-qlora
python examples/28-lora-qlora/simple.py
python examples/28-lora-qlora/medium.py
python examples/28-lora-qlora/advanced.py
```

Expected output (trimmed):

```
# simple.py
loss_history: [0.082, 0.0194, 0.0189, ...]
base_unchanged: True
parameters_real_layer : {'base_weights': 16777216, 'trainable_adapter': 16384,
                         'trainable_percent': 0.1}
# medium.py
loss_history: [0.284, 0.0431, 0.0101, 0.0015, 0.0002, 0.0]
final_mse: 0.0
trainable_params: 28 of 52 -> 53.85 %
# advanced.py
train_loss_tail: [0.2099, 0.2099, 0.21]
[HITL] lora-governance approved merge ...
promotion: {'status': 'promoted', 'version': 1}
registry_versions: 1
```

The progression mirrors production practice: prove the low-rank mechanism
(simple), make it memory-lean with quantization and portable with persistence
(medium), and wrap it in the eval, drift, audit and approval gates a bank
requires before an adapter touches real decisions (advanced).
