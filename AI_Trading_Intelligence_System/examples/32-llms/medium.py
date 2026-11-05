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
