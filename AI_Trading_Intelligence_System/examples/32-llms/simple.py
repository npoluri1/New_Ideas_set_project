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
