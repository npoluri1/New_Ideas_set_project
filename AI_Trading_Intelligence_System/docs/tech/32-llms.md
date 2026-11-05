# 32. LLMs — Deep Dive

A Large Language Model is a transformer trained to predict the next token; an
LLM *service* is everything wrapped around that prediction — provider
abstraction, failover, retries, budgets, idempotency, audit and human
approval. This doc explains the true inner mechanism (embedding → attention →
feed-forward → softmax → sampling) and shows the repository's gateway
architecture, then rebuilds both in pure Python.

## 1. End-to-End Lifecycle

| # | Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|-------|------|----------------|---------------------|--------------|----------------|
| 1 | Frame | Scope the LLM capability | Use cases, latency/cost budget, risk class | Capability brief | `prompts/enterprise-implementation-guide.md` | Model-risk intake |
| 2 | Discover | Assess models and data | Model cards, data sensitivity, PII | Model assessment | `src/llm/provider.py` | PDPA; vendor model risk |
| 3 | Design | Choose provider topology | Primary/fallback, temperature, retry policy | Architecture doc | `src/core/gateway.py` (`ModelRouter`, line 200) | IM8 security review |
| 4 | Build | Wire the gateway | Providers, cache, rate limit, cost tracker | Gateway code | `src/core/gateway.py` (`AIGateway`, line 237) | Code review |
| 5 | Validate | Safety and quality evals | Injection tests, format checks | Eval reports | `src/evaluation/` | Model-risk sign-off |
| 6 | Release | Expose the API | Versioned endpoints, key management | API routes | `src/api/gateway.py`, `main.py:209` | IM8 change management |
| 7 | Operate | Run within budget | Cost dashboards, latency SLO, alerts | Dashboards | `src/observability/` | Cost anomaly alerts |
| 8 | Improve | Optimise prompts/models | Prompt versioning, fine-tuning | New versions | `src/llm/prompt_templates/`, `src/fine_tuning/` | Model-risk re-approval |

## 2. How It Really Works

```
tokens ─► embedding + position ─► attention (Q·Kᵀ/√d) ─► FFN ─► logits
                                                                  │
                                                             softmax / temperature
                                                                  │
                                                          sample next token ──┐
                                                                              │
                                                          append & loop (autoregressive)
```

1. Text is tokenised into ids; each id looks up a learned embedding row and is
   combined with a sinusoidal position encoding.
2. Scaled dot-product attention mixes information across positions: Q and K
   vote on which tokens should influence each other, V supplies the content.
3. A residual two-layer feed-forward block transforms the mixed vector — the
   "thinking" stage.
4. The final projection yields logits over the vocabulary; softmax converts
   them to probabilities, temperature sharpens or flattens them, and sampling
   picks the next token.
5. Generation is autoregressive: the sampled token is appended and the forward
   pass repeats, so every step conditions on everything produced so far.

Core mechanism: next-token prediction with attention. A causal mask stops
future tokens leaking into earlier positions, which is what makes generation
sequential and safe. Everything else in the gateway exists to make that call
reliable (retry/failover), affordable (budget), compliant (audit, approval)
and reproducible (idempotency).

| Failure mode | Symptom | Control |
|--------------|---------|---------|
| Upstream outage | 5xx / hangs | Retry + backoff + provider failover |
| Runaway spend | Token bill spikes | Pre-flight cost cap + rate limit |
| Duplicate requests | Double billing | Idempotency by request hash |
| Sensitive prompts | PII to model | HITL gate + prompt masking |
| Model drift | Poor answers | Circuit breaker + observability |

## 3. Repo Reference Implementation

- `src/llm/provider.py` — `LLMProvider` ABC (25) and four implementations
  (53/101/143/185), unified by `MultiProvider` (212): one call surface, many
  backends, which is the foundation of failover.
- `src/core/gateway.py` — `CostTracker` (64), `RateLimiter` (121),
  `ResponseCache` (154), `ModelRouter` (200) with `select_model` (211), and
  `AIGateway.process` (270): every request passes budget, throttle, cache and
  routing before reaching a model.
- `src/api/gateway.py` — `GET /stats` (34), `POST /config` (43), and
  `/cache/invalidate` (58): the operational control surface for the gateway.
- `prompts/` — the versioned, priority-ordered prompt library the gateway
  renders (see tech 33).
- `main.py` — the gateway router is mounted at line 209.

## 4. Level 1 — Full Code: `examples/32-llms/simple.py`

A `TinyTransformer` that implements the entire forward pass — char
tokenization, Glorot-initialised weights, sinusoidal position encoding,
scaled dot-product attention, residual feed-forward, softmax logits, and
temperature sampling. Autoregressive generation feeds each sampled token back
in, so the temperature effect is visible directly.

```python
# AUTO-DOCUMENTATION: logical comments: examples/32-llms/simple.py
# Purpose: Demonstrate the TRUE inner mechanism of an LLM forward pass in pure
#          Python: char tokenization -> embedding lookup -> single-head scaled
#          dot-product attention -> feed-forward block -> logits -> softmax ->
#          temperature sampling. Tiny and educational, not trained.
# Execution guide: imports first, TransformerConfig + TinyTransformer
#          declarations, then main() tokenizes a phrase and samples the next
#          token several times to show the temperature effect.
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional


# Purpose: Define the class `Tokenizer` and its public responsibility.
# Important: Maps characters <-> ids with fixed special tokens, mirroring how
#            real LLM tokenizers map text to embedding rows (they use BPE; we
#            use chars so the whole mechanism is visible).
class Tokenizer:
    PAD = 0
    BOS = 1
    EOS = 2

    def __init__(self, chars: str):
        unique = sorted(set(chars))
        self.stoi: Dict[str, int] = {c: i + 3 for i, c in enumerate(unique)}
        self.itos: Dict[int, str] = {i: c for c, i in self.stoi.items()}
        self.stoi["<pad>"], self.stoi["<bos>"], self.stoi["<eos>"] = self.PAD, self.BOS, self.EOS
        self.itos[self.PAD], self.itos[self.BOS], self.itos[self.EOS] = "<pad>", "<bos>", "<eos>"
        self.vocab_size = len(self.stoi)

    def encode(self, text: str) -> List[int]:
        return [self.BOS] + [self.stoi.get(c, self.PAD) for c in text]

    def decode(self, ids: List[int]) -> str:
        return "".join(self.itos.get(i, "?") for i in ids if i not in (self.BOS, self.EOS, self.PAD))


# Purpose: Define the class `TransformerConfig` and its public responsibility.
# Important: All hyperparameters in one dataclass; tiny values keep the forward
#            pass fast while preserving every real stage of the computation.
@dataclass
class TransformerConfig:
    vocab_size: int
    d_model: int = 16
    d_ff: int = 32
    max_len: int = 32
    seed: int = 0


# Purpose: Define the class `TinyTransformer` and its public responsibility.
# Important: Implements the forward pass only (this is inference, not training):
#            embed + positional -> attention -> residual + FFN -> logits.
#            Weights are fixed random values; the point is the *pipeline*.
class TinyTransformer:
    def __init__(self, config: TransformerConfig, tokenizer: Tokenizer):
        self.config = config
        self.tokenizer = tokenizer
        rng = random.Random(config.seed)
        d, v, d_ff = config.d_model, config.vocab_size, config.d_ff

        # Purpose: Bound helpers for the init distribution.
        # Important: Glorot-style init keeps activation magnitudes ~unit scale;
        #            random weights that are too large make softmax saturate to
        #            a single token (a degenerate distribution) instead of a
        #            temperature-tunable spread.
        def mat(rows: int, cols: int) -> List[List[float]]:
            bound = math.sqrt(6.0 / (rows + cols))
            return [[rng.uniform(-bound, bound) for _ in range(cols)] for _ in range(rows)]

        self.W_emb = mat(v, d)
        self.W_q = mat(d, d)
        self.W_k = mat(d, d)
        self.W_v = mat(d, d)
        self.W_o = mat(d, d)
        self.W_1 = mat(d_ff, d)
        self.W_2 = mat(d, d_ff)
        self.W_out = mat(v, d)

    def forward(self, token_ids: List[int]) -> List[float]:
        # 1) Embedding lookup + sinusoidal position, so order information exists.
        d = self.config.d_model
        X = []
        for pos, tok in enumerate(token_ids):
            x = list(self.W_emb[tok])
            for i in range(d):
                x[i] += math.sin(pos / 10000 ** (2 * i / d)) if i % 2 == 0 else math.cos(pos / 10000 ** (2 * i / d))
            X.append(x)
        n = len(X)

        # 2) Scaled dot-product attention across the sequence.
        Q = [self._mat_vec(self.W_q, X[i]) for i in range(n)]
        K = [self._mat_vec(self.W_k, X[i]) for i in range(n)]
        V = [self._mat_vec(self.W_v, X[i]) for i in range(n)]
        attn_out = []
        for i in range(n):
            scores = [self._dot(Q[i], K[j]) / math.sqrt(d) for j in range(n)]
            weights = self._softmax(scores)
            ctx = [sum(w * V[j][k] for j, w in enumerate(weights)) for k in range(d)]
            attn_out.append(self._mat_vec(self.W_o, ctx))

        # 3) Residual + two-layer feed-forward (ReLU) — the "thinking" block.
        h = []
        for i in range(n):
            hidden = [max(0.0, self._dot(self.W_1[k], attn_out[i])) for k in range(self.config.d_ff)]
            ffn = self._mat_vec(self.W_2, hidden)
            h.append([attn_out[i][k] + ffn[k] for k in range(d)])

        # 4) Project to vocab logits using only the LAST position (autoregressive).
        logits = [self._dot(self.W_out[t], h[-1]) for t in range(self.config.vocab_size)]
        return logits

    @staticmethod
    def _softmax(xs: List[float]) -> List[float]:
        m = max(xs)
        exps = [math.exp(x - m) for x in xs]
        total = sum(exps)
        return [e / total for e in exps]

    def _mat_vec(self, mat: List[List[float]], vec: List[float]) -> List[float]:
        return [sum(a * b for a, b in zip(row, vec)) for row in mat]

    def _dot(self, a: List[float], b: List[float]) -> float:
        return sum(x * y for x, y in zip(a, b))


# Purpose: Define the function `sample_next_token` and its public responsibility.
# Important: Temperature sharpens/flattens the distribution before sampling;
#            temp -> 0 picks the argmax, high temp makes output more random.
def sample_next_token(logits: List[float], temperature: float, tokenizer: Tokenizer) -> int:
    scaled = [x / temperature for x in logits]
    probs = TinyTransformer._softmax(scaled)
    r = random.random()
    cumulative = 0.0
    for idx, p in enumerate(probs):
        cumulative += p
        if r <= cumulative:
            return idx
    return len(probs) - 1


def main() -> None:
    tokenizer = Tokenizer("the quick brown fox jumps over lazy dog. ")
    config = TransformerConfig(vocab_size=tokenizer.vocab_size)
    model = TinyTransformer(config, tokenizer)

    prompt = "the quick brown fox"
    token_ids = tokenizer.encode(prompt)

    # Autoregressive generation: each new token is fed back into the forward
    # pass so the model conditions on everything it has produced so far.
    for temp in (0.2, 1.5):
        ids = list(token_ids)
        out_tokens = []
        for _ in range(6):
            logits = model.forward(ids)
            nxt = sample_next_token(logits, temp, tokenizer)
            out_tokens.append(tokenizer.itos[nxt])
            ids.append(nxt)
        print(f"temp={temp}: {prompt} -> {' '.join(out_tokens)}")


if __name__ == "__main__":
    main()
```

## 5. Level 2 — Key Code: `examples/32-llms/medium.py`

Extends the transformer with a **causal mask** (position i attends only to
positions ≤ i — the real autoregressive property), top-p nucleus sampling,
generation budgets with stop conditions, and JSON checkpoint persistence: a
model can be saved, reloaded in a fresh process, and generate again.


```python
# AUTO-DOCUMENTATION: logical comments: examples/32-llms/medium.py
# Purpose: Extend the LLM forward pass from simple.py into a reusable service:
#          causal (autoregressive) masking, top-p + temperature sampling,
#          generation budget with stop conditions, and JSON persistence of the
#          whole model so a "trained" checkpoint can be saved and reloaded.
# Execution guide: imports/config first, then Tokenizer -> MiniTransformer ->
#          MiniLLM, and finally main() generates text, persists, reloads, and
#          generates again to prove the checkpoint round-trip.
from __future__ import annotations

import json
import logging
import math
import os
import random
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
LOG = logging.getLogger("llm-medium")


# Purpose: Define the function `atomic_write_json` and its public responsibility.
# Important: Temp-file write + rename is atomic; retried because Windows
#            AV/indexer processes can briefly lock a freshly written file.
def atomic_write_json(path: str, data: Any) -> None:
    tmp = path + ".tmp"
    for attempt in range(5):
        try:
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(data, fh)
            os.replace(tmp, path)
            return
        except OSError:
            if attempt == 4:
                raise
            time.sleep(0.02 * (2 ** attempt))


# Purpose: Define the dataclass `LLMConfig` and its public responsibility.
# Important: Centralizes all hyperparameters and generation knobs so callers
#            can tune temperature/top_p without touching model internals.
@dataclass
class LLMConfig:
    vocab_chars: str
    d_model: int = 24
    d_ff: int = 48
    max_len: int = 24
    seed: int = 7
    temperature: float = 0.8
    top_p: float = 0.9
    max_tokens: int = 12


# Purpose: Define the class `Tokenizer` and its public responsibility.
# Important: Char-level mapping keeps the whole LLM inspectable; `<pad>`,
#            `<bos>`, `<eos>` mirror the special tokens of real tokenizers.
class Tokenizer:
    PAD, BOS, EOS = 0, 1, 2

    def __init__(self, vocab_chars: str):
        unique = sorted(set(vocab_chars))
        self.stoi: Dict[str, int] = {c: i + 3 for i, c in enumerate(unique)}
        self.itos: Dict[int, str] = {i: c for c, i in self.stoi.items()}
        self.stoi["<pad>"], self.stoi["<bos>"], self.stoi["<eos>"] = self.PAD, self.BOS, self.EOS
        self.itos[self.PAD], self.itos[self.BOS], self.itos[self.EOS] = "<pad>", "<bos>", "<eos>"
        self.vocab_size = len(self.stoi)

    def encode(self, text: str) -> List[int]:
        return [self.BOS] + [self.stoi.get(c, self.PAD) for c in text]

    def decode(self, ids: List[int]) -> str:
        return "".join(self.itos.get(i, "?") for i in ids if i not in (self.BOS, self.EOS, self.PAD))


# Purpose: Define the class `MiniTransformer` and its public responsibility.
# Important: The forward pass is identical in shape to a real transformer but
#            adds a CAUSAL mask: position i may only attend to positions <= i,
#            which is what makes generation genuinely autoregressive.
class MiniTransformer:
    def __init__(self, config: LLMConfig, tokenizer: Tokenizer):
        self.config = config
        self.tokenizer = tokenizer
        rng = random.Random(config.seed)
        d, v, d_ff = config.d_model, len(tokenizer.stoi), config.d_ff

        def mat(rows: int, cols: int) -> List[List[float]]:
            bound = math.sqrt(6.0 / (rows + cols))
            return [[rng.uniform(-bound, bound) for _ in range(cols)] for _ in range(rows)]

        self.W_emb, self.W_q, self.W_k = mat(v, d), mat(d, d), mat(d, d)
        self.W_v, self.W_o = mat(d, d), mat(d, d)
        self.W_1, self.W_2 = mat(d_ff, d), mat(d, d_ff)
        self.W_out = mat(v, d)

    def forward(self, token_ids: List[int], temperature: float = 1.0, top_p: float = 1.0) -> Dict[str, Any]:
        # Purpose: One forward pass; returns the sampled next-token id plus the
        #          probability of the chosen token (for logging/audit).
        d = self.config.d_model
        n = len(token_ids)
        X = []
        for pos, tok in enumerate(token_ids):
            x = list(self.W_emb[tok])
            for i in range(d):
                x[i] += math.sin(pos / 10000 ** (2 * i / d)) if i % 2 == 0 else math.cos(pos / 10000 ** (2 * i / d))
            X.append(x)

        Q = [self._mat_vec(self.W_q, X[i]) for i in range(n)]
        K = [self._mat_vec(self.W_k, X[i]) for i in range(n)]
        V = [self._mat_vec(self.W_v, X[i]) for i in range(n)]
        attn_out = []
        for i in range(n):
            scores = [self._dot(Q[i], K[j]) / math.sqrt(d) for j in range(n)]
            # Causal mask: future tokens must not leak into position i.
            for j in range(i + 1, n):
                scores[j] = -1e9
            weights = self._softmax(scores)
            ctx = [sum(weights[j] * V[j][k] for j in range(n)) for k in range(d)]
            attn_out.append(self._mat_vec(self.W_o, ctx))

        h = []
        for i in range(n):
            hidden = [max(0.0, self._dot(self.W_1[k], attn_out[i])) for k in range(self.config.d_ff)]
            ffn = self._mat_vec(self.W_2, hidden)
            h.append([attn_out[i][k] + ffn[k] for k in range(d)])

        logits = [self._dot(self.W_out[t], h[-1]) for t in range(self.tokenizer.vocab_size)]
        next_id, prob = self._sample(logits, temperature, top_p)
        return {"next_id": next_id, "prob": prob, "logits": logits}

    def _sample(self, logits: List[float], temperature: float, top_p: float):
        # Purpose: Top-p nucleus sampling: keep the smallest set of tokens whose
        #          cumulative probability exceeds top_p, renormalize, sample.
        # Important: temperature first, then nucleus truncation, then sampling;
        #            top_p=1 disables truncation (plain temperature sampling).
        scaled = [x / temperature for x in logits]
        probs = self._softmax(scaled)
        order = sorted(range(len(probs)), key=lambda i: -probs[i])
        keep = []
        cumulative = 0.0
        for idx in order:
            keep.append(idx)
            cumulative += probs[idx]
            if cumulative >= top_p:
                break
        keep = set(keep)
        filtered = [p if i in keep else 0.0 for i, p in enumerate(probs)]
        total = sum(filtered)
        filtered = [p / total for p in filtered]
        r = random.random()
        cumulative = 0.0
        for idx, p in enumerate(filtered):
            cumulative += p
            if r <= cumulative:
                return idx, p
        return len(filtered) - 1, filtered[-1]

    @staticmethod
    def _softmax(xs: List[float]) -> List[float]:
        m = max(xs)
        exps = [math.exp(x - m) for x in xs]
        total = sum(exps)
        return [e / total for e in exps]

    def _mat_vec(self, mat: List[List[float]], vec: List[float]) -> List[float]:
        return [sum(a * b for a, b in zip(row, vec)) for row in mat]

    def _dot(self, a: List[float], b: List[float]) -> float:
        return sum(x * y for x, y in zip(a, b))


# Purpose: Define the class `MiniLLM` and its public responsibility.
# Important: Service facade: validates input, runs generation to a budget with
#            stop conditions, and persists/reloads the checkpoint. Models
#            themselves are heavy, so weights are stored as a JSON blob.
class MiniLLM:
    def __init__(self, config: LLMConfig, model_path: Optional[str] = None):
        self.config = config
        self.tokenizer = Tokenizer(config.vocab_chars)
        self.model = MiniTransformer(config, self.tokenizer)
        self.model_path = model_path
        self.generations: List[Dict[str, Any]] = []

    def generate(self, prefix: str, max_tokens: Optional[int] = None) -> Dict[str, Any]:
        # Purpose: Autoregressive generation with budget and stop conditions.
        # Important: Guard rails protect the loop: empty prefix rejected, token
        #            count capped, and generation halts on EOS or the budget.
        if not prefix.strip():
            raise ValueError("prefix must not be empty")
        budget = max_tokens or self.config.max_tokens
        budget = min(budget, self.config.max_len)
        ids = self.tokenizer.encode(prefix)
        start = time.time()
        total_logprob = 0.0
        stopped = "budget"
        for _ in range(budget):
            step = self.model.forward(ids, self.config.temperature, self.config.top_p)
            total_logprob += math.log(step["prob"])
            next_id = step["next_id"]
            if next_id == self.tokenizer.EOS:
                stopped = "eos"
                break
            ids.append(next_id)
            if len(ids) >= self.config.max_len:
                stopped = "max_len"
                break
        elapsed = time.time() - start
        result = {
            "prefix": prefix,
            "text": self.tokenizer.decode(ids),
            "tokens": len(ids),
            "avg_logprob": total_logprob / max(1, len(ids)),
            "stopped": stopped,
            "latency_ms": round(elapsed * 1000, 2),
        }
        self.generations.append(result)
        return result

    def save(self, path: Optional[str] = None) -> str:
        target = path or self.model_path
        if not target:
            raise ValueError("model_path is required to save")
        os.makedirs(os.path.dirname(target), exist_ok=True)
        blob = {
            "config": {k: v for k, v in self.config.__dict__.items()},
            "vocab": sorted(self.tokenizer.stoi.items(), key=lambda kv: kv[1]),
            "weights": {name: getattr(self.model, name) for name in ("W_emb", "W_q", "W_k", "W_v", "W_o", "W_1", "W_2", "W_out")},
            "generations": self.generations,
        }
        atomic_write_json(target, blob)
        return target

    def load(self, path: Optional[str] = None) -> None:
        target = path or self.model_path
        if not target or not os.path.exists(target):
            raise FileNotFoundError(target)
        with open(target, "r", encoding="utf-8") as fh:
            blob = json.load(fh)
        loaded_cfg = LLMConfig(**blob["config"])
        self.tokenizer = Tokenizer(loaded_cfg.vocab_chars)
        self.model = MiniTransformer(loaded_cfg, self.tokenizer)
        for name, weights in blob["weights"].items():
            setattr(self.model, name, weights)
        self.generations = blob.get("generations", [])
        LOG.info("reloaded %d weights from %s", len(blob["weights"]), target)


def main() -> None:
    chars = "the quick brown fox jumps over lazy dog,? "
    config = LLMConfig(vocab_chars=chars, seed=7)
    service = MiniLLM(config)

    # A "policy" prompt; low temperature means near-deterministic output.
    service.config.temperature = 0.3
    first = service.generate("high risk trade")
    print(json.dumps({"prompt": first["prefix"], "completion": first["text"],
                      "stopped": first["stopped"], "latency_ms": first["latency_ms"]}, indent=2))

    path = service.save("data/llm_medium/model.json")
    print(f"saved checkpoint -> {path}")

    # Reload from disk (simulates a fresh process hosting the same model).
    restored = MiniLLM(config)
    restored.load(path)
    second = restored.generate("high risk trade")
    print(json.dumps({"reloaded_prompt": second["prefix"], "reloaded_completion": second["text"],
                      "same_prefix_generations": len(restored.generations)}, indent=2))

    # Top-p effect: at high temperature with top_p=1 the output is more varied.
    restored.config.temperature = 1.5
    restored.config.top_p = 0.6
    varied = restored.generate("lazy")
    print(f"top_p=0.6 temp=1.5 -> {varied['text']!r} stopped={varied['stopped']}")


if __name__ == "__main__":
    main()
```

## 6. Level 3 — Key Code: `examples/32-llms/advanced.py`

`LLMGateway` is the bank-grade surface: `PromptGuard` HITL-gates high-risk
categories (pii, trade-order, market-impact); `IdempotencyCache` replays
duplicate requests; `RateLimiter` and pre-flight `CostTracker` cap spend;
`RetryPolicy` + `CircuitBreaker` + provider failover keep the service alive
when the primary endpoint dies. Every decision lands in the `AuditLog`.


```python
# AUTO-DOCUMENTATION: logical comments: examples/32-llms/advanced.py
# Purpose: Production-shaped LLM gateway for a bank: provider abstraction with
#          automatic failover, retry + exponential backoff, circuit breaker,
#          token-bucket rate limiting, idempotency by request hash, HITL
#          approval for high-risk prompt categories, cost tracking, and an
#          audit trail. Mirrors src/core/gateway.py + src/llm/provider.py.
# Execution guide: primitives first (retry/breaker/rate/audit), then providers,
#          then LLMGateway, then main() exercising failover, replay, gate, cost.
from __future__ import annotations

import hashlib
import json
import os
import random
import time
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

HIGH_RISK = {"pii", "trade-order", "market-impact"}


# Purpose: Define the dataclass `GatewayRequest` and its public responsibility.
# Important: `category` drives the HITL gate; `idempotency_key` lets callers
#            replay safely; `budget_usd` caps cost per call.
@dataclass
class GatewayRequest:
    prompt: str
    category: str = "generic"
    temperature: float = 0.4
    idempotency_key: str = ""
    budget_usd: float = 0.10


@dataclass
class GatewayResponse:
    provider: str
    text: str
    cached: bool = False
    cost_usd: float = 0.0
    latency_ms: float = 0.0
    events: List[str] = field(default_factory=list)


# Purpose: Define the class `RetryPolicy` and its public responsibility.
# Important: Exponentially backs off only for transient errors; permanent
#            failures are raised immediately so the caller can fail over.
class RetryPolicy:
    def __init__(self, max_attempts: int = 3, base_delay: float = 0.02):
        self.max_attempts = max_attempts
        self.base_delay = base_delay

    def run(self, fn: Callable[[], str]) -> str:
        attempt = 0
        while True:
            try:
                return fn()
            except (ConnectionError, TimeoutError, OSError):
                attempt += 1
                if attempt >= self.max_attempts:
                    raise
                time.sleep(self.base_delay * (2 ** (attempt - 1)))


# Purpose: Define the class `CircuitBreaker` and its public responsibility.
# Important: After `threshold` consecutive failures the breaker opens and fast-
#            fails; a trial call after `cooldown` re-checks provider health.
class CircuitBreaker:
    def __init__(self, threshold: int = 3, cooldown: float = 1.0):
        self.threshold = threshold
        self.cooldown = cooldown
        self.failures = 0
        self.open_until = 0.0

    def allow(self) -> bool:
        if time.time() < self.open_until:
            return False
        return True

    def record_success(self) -> None:
        self.failures = 0

    def record_failure(self) -> None:
        self.failures += 1
        if self.failures >= self.threshold:
            self.open_until = time.time() + self.cooldown


# Purpose: Define the class `RateLimiter` and its public responsibility.
# Important: Token-bucket: `capacity` tokens refill at `rate` per second; each
#            call consumes one token and is rejected while the bucket is empty.
class RateLimiter:
    def __init__(self, capacity: int = 5, rate: float = 10.0):
        self.capacity = float(capacity)
        self.rate = rate
        self.tokens = float(capacity)
        self.updated = time.time()

    def acquire(self) -> bool:
        now = time.time()
        self.tokens = min(self.capacity, self.tokens + (now - self.updated) * self.rate)
        self.updated = now
        if self.tokens < 1.0:
            return False
        self.tokens -= 1.0
        return True


# Purpose: Define the class `AuditLog` and its public responsibility.
# Important: Every decision (allowed, replayed, gated, approved, failed) is
#            appended with a timestamp so the trail is complete and immutable
#            in practice; this is the MAS audit trail in miniature.
class AuditLog:
    def __init__(self) -> None:
        self.events: List[Dict[str, Any]] = []

    def record(self, event: Dict[str, Any]) -> None:
        self.events.append({"ts": time.time(), **event})

    def to_json(self) -> str:
        return json.dumps(self.events, indent=2)


# Purpose: Define the class `PromptGuard` and its public responsibility.
# Important: HITL gate: requests in HIGH_RISK categories are parked pending
#            approval; the approve() call records who approved what, which is
#            what regulators require for high-impact LLM actions.
class PromptGuard:
    def __init__(self) -> None:
        self.pending: Dict[str, Dict[str, Any]] = {}
        self.approved: Dict[str, str] = {}

    def check(self, request: GatewayRequest) -> str:
        if request.category in HIGH_RISK:
            key = self._key(request)
            if key in self.approved:
                return "approved"
            self.pending.setdefault(key, {"request": request, "approver": None})
            return "awaiting_approval"
        return "allowed"
    def approve(self, request: GatewayRequest, approver: str) -> str:
        if approver not in ("compliance_officer", "model_risk_officer"):
            return "approval_required"
        key = self._key(request)
        if key not in self.pending:
            raise KeyError("no pending request for this prompt")
        self.approved[key] = approver
        self.pending.pop(key, None)
        return "approved"

    @staticmethod
    def _key(request: GatewayRequest) -> str:
        return hashlib.sha256(request.prompt.encode("utf-8")).hexdigest()[:16]


# Purpose: Define the class `CostTracker` and its public responsibility.
# Important: Approximates tokens (chars/4) and applies a per-1K-token rate per
#            provider; a simple way to surface that LLM calls cost money.
class CostTracker:
    def __init__(self, price_per_1k: float = 0.01):
        self.price_per_1k = price_per_1k
        self.total_usd = 0.0

    def cost(self, text: str) -> float:
        tokens = len(text) / 4.0
        return round(tokens / 1000.0 * self.price_per_1k, 6)


# Purpose: Define the class `MockProvider` and its public responsibility.
# Important: A fake model endpoint. `fail_on` makes the primary provider raise
#            transient errors for some prompts so main() can demo failover.
class MockProvider:
    def __init__(self, name: str, fail_on: Optional[set] = None, flakiness: float = 0.0, seed: int = 0):
        self.name = name
        self.fail_on = fail_on or set()
        self.flakiness = flakiness
        self.rng = random.Random(seed)

    def complete(self, prompt: str, temperature: float) -> str:
        if any(tag in prompt.lower() for tag in self.fail_on) or self.rng.random() < self.flakiness:
            raise ConnectionError(f"{self.name} upstream unavailable")
        if "summary" in prompt.lower():
            return f"[{self.name}] executive summary for: {prompt[:40]}..."
        return f"[{self.name}] reasoned response to: {prompt[:40]}..."


# Purpose: Define the class `LLMGateway` and its public responsibility.
# Important: Orchestrates the whole request path in one place so callers get a
#            single surface: gate -> dedupe -> throttle -> provider with retry
#            and failover -> audit + cost. This is the enterprise pattern.
class LLMGateway:
    def __init__(self, primary: MockProvider, fallback: MockProvider, model_path: Optional[str] = None):
        self.primary = primary
        self.fallback = fallback
        self.retry = RetryPolicy()
        self.breaker = CircuitBreaker()
        self.rate = RateLimiter(capacity=8, rate=20.0)
        self.audit = AuditLog()
        self.guard = PromptGuard()
        self.cost = CostTracker()
        self.cache: Dict[str, GatewayResponse] = {}
        self.model_path = model_path

    def complete(self, request: GatewayRequest) -> GatewayResponse:
        # Purpose: Public entry point; returns a GatewayResponse and records the
        #          whole lifecycle in the audit log.
        start = time.time()
        events: List[str] = []

        gate = self.guard.check(request)
        if gate == "awaiting_approval":
            events.append("gated:awaiting_approval")
            self.audit.record({"event": "gate", "category": request.category, "result": gate})
            resp = GatewayResponse(provider="gate", text="", events=events)
            resp.cost_usd = 0.0
            resp.latency_ms = round((time.time() - start) * 1000, 2)
            return resp
        if gate == "approved":
            events.append("gated:approved")
            self.audit.record({"event": "gate", "category": request.category, "result": gate})

        key = request.idempotency_key or hashlib.sha256(request.prompt.encode("utf-8")).hexdigest()[:16]
        if key in self.cache:
            cached = self.cache[key]
            events.append("replayed:idempotent")
            self.audit.record({"event": "replay", "key": key})
            return GatewayResponse(provider=cached.provider, text=cached.text, cached=True,
                                   cost_usd=cached.cost_usd, latency_ms=0.0, events=events)

        if not self.rate.acquire():
            events.append("rejected:rate_limited")
            self.audit.record({"event": "rate_limit", "key": key})
            return GatewayResponse(provider="gate", text="", events=events)

        if not self.breaker.allow():
            events.append("rejected:circuit_open")
            self.audit.record({"event": "circuit_open", "key": key})
            return GatewayResponse(provider="gate", text="", events=events)

        # Purpose: Pre-flight budget check. Cost is estimated from the prompt
        #          length before any provider call so a runaway spend is
        #          rejected up front rather than billed after the fact.
        est_cost = self.cost.cost(request.prompt)
        if est_cost > request.budget_usd and request.budget_usd > 0:
            events.append("rejected:cost_cap")
            self.audit.record({"event": "cost_cap", "key": key, "est_usd": est_cost})
            return GatewayResponse(provider="gate", text="", events=events)

        # Purpose: Failover loop: try the primary provider under retry; if it
        #          gives up, fall through to the secondary provider.
        text = ""
        provider = self.primary
        try:
            text = self.retry.run(lambda: self.primary.complete(request.prompt, request.temperature))
            self.breaker.record_success()
        except (ConnectionError, TimeoutError, OSError):
            self.breaker.record_failure()
            events.append("failed_over:primary_down")
            provider = self.fallback
            text = self.fallback.complete(request.prompt, request.temperature)

        if len(text) == 0:
            raise ValueError("provider returned empty completion")

        cost = self.cost.cost(text)
        self.cost.total_usd += cost
        resp = GatewayResponse(provider=provider.name, text=text, cost_usd=cost,
                               latency_ms=round((time.time() - start) * 1000, 2), events=events)
        self.cache[key] = resp
        self.audit.record({"event": "complete", "key": key, "provider": provider.name, "cost_usd": cost})
        return resp

    def approve(self, request: GatewayRequest, approver: str) -> str:
        return self.guard.approve(request, approver)


def main() -> None:
    primary = MockProvider("tradesim-a", fail_on={"system down"}, flakiness=0.05, seed=1)
    fallback = MockProvider("tradesim-b", seed=2)
    gateway = LLMGateway(primary, fallback)

    # 1) Normal low-risk call.
    normal = gateway.complete(GatewayRequest("Summarize yesterday's credit risk position", category="research"))
    print(json.dumps({"call": "normal", "provider": normal.provider, "events": normal.events}, indent=2))

    # 2) Primary is flaky/down for this prompt -> transparent failover.
    risky = gateway.complete(GatewayRequest("Summary on the system down event", category="research"))
    print(json.dumps({"call": "failover", "provider": risky.provider, "events": risky.events}, indent=2))

    # 3) Identical request is served from the idempotency cache (no new cost).
    replay = gateway.complete(GatewayRequest("Summarize yesterday's credit risk position", category="research"))
    print(json.dumps({"call": "replay", "cached": replay.cached, "provider": replay.provider, "events": replay.events}, indent=2))

    # 4) High-risk category is gated for human approval.
    trade = GatewayRequest("Recommend a large sell order for the market impact", category="trade-order")
    gated = gateway.complete(trade)
    print(json.dumps({"call": "gated", "result": "awaiting_approval", "events": gated.events}, indent=2))

    # 5) Wrong approver is still blocked; the compliance officer approves, and
    #    only then does the trade-order prompt reach a provider.
    blocked = gateway.approve(trade, approver="auditor")
    approved = gateway.approve(trade, approver="compliance_officer")
    final = gateway.complete(trade)
    print(json.dumps({"call": "approved", "wrong_approver": blocked, "approved": approved,
                      "provider": final.provider, "events": final.events}, indent=2))

    # 6) A long prompt whose estimated cost exceeds its budget is rejected
    #    before any provider is contacted.
    oversized = gateway.complete(GatewayRequest("L" * 4000, category="research", budget_usd=0.00001))
    print(json.dumps({"call": "cost_cap", "events": oversized.events, "text": oversized.text}, indent=2))

    print(f"total cost tracked: ${gateway.cost.total_usd:.6f}; audit entries: {len(gateway.audit.events)}")


if __name__ == "__main__":
    main()
```

- Compliance: high-risk categories wait for a compliance-officer approval;
  wrong approvers are blocked; everything is audited.
- Cost: duplicate requests replay from cache at zero cost; a prompt whose
  estimated cost exceeds its budget is rejected before any provider call.
- SLO: primary provider failure fails over transparently; a saturated breaker
  rejects fast instead of queueing.

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very big (real bank) |
|-----------|--------|--------|----------------------|
| Scale | One forward pass | One model, one process | Multi-region, many models |
| Architecture | Functions | Service + checkpoint | Gateway mesh + provider pools |
| Dependencies | stdlib | stdlib + JSON | GPU inference, K8s, observability |
| Latency | ms | ms per token | p99 token latency budgets |
| Reliability | None | Persistence | Failover, SLA, chaos-tested |
| Compliance | None | Versioned model | IM8, model-risk, data residency |
| Cost | Negligible | Negligible | USD per M tokens; FinOps |
| Team size | 1 | 1-2 | LLM platform + security + cost |
| Observability | Prints | Latency logs | Tracing, cost dashboards, evals |

## 8. Verification

```
python -m compileall -q examples/32-llms
python examples/32-llms/simple.py
python examples/32-llms/medium.py
python examples/32-llms/advanced.py
```

All three run clean under pure Python 3.11 stdlib. The advanced example shows
normal completion, transparent failover, a replay served from cache, a
trade-order prompt gated for approval, wrong-approver rejection, approval, and
a pre-flight cost-cap rejection.
