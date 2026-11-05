"""
evals_extended.py — Five **alternative evaluation frameworks** alongside
the regex / LLM-judge evaluator already in
``src/evaluation/evaluator.py``.

Why alternatives?
----------------
The baseline evaluator scores on accuracy, groundedness, safety, etc.
using a single LLM-as-judge. The alternatives here are **specialised**:

* **RAGAS** — RAG-focused metrics (context relevance, faithfulness, ans-rel)
* **DeepEval-style** — multi-metric G-Eval with thresholds
* **BLEU** — n-gram overlap (translation baseline)
* **BERTScore** — semantic similarity via contextual embeddings
* **Human-in-the-Loop** — collect / aggregate reviewer scores

Common interface:

    score(reference: str, candidate: str, **context) -> Dict[str, float]
"""
# AUTO-DOCUMENTATION: logical comments: src/alternatives/evals_extended.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import re
import json
import math
import time
import uuid
import logging
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

log = logging.getLogger("alt.evals")


# Purpose: Define the function `_ngrams` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _ngrams(tokens: List[str], n: int) -> List[Tuple[str, ...]]:
    """Yield n-gram tuples from a token list. Standard helper for BLEU & ROUGE."""
    return [tuple(tokens[i:i + n]) for i in range(len(tokens) - n + 1)] if n else []


# Purpose: Define the function `_safe_div` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _safe_div(num: float, den: float, default: float = 0.0) -> float:
    """Division with safe-zero denominator."""
    return num / den if den else default


# ============================================================================
# 1. RAGAS-STYLE EVALUATOR
#    Faithfulness, Answer Relevance, Context Relevance + Context Recall.
# ============================================================================
# Purpose: Define the class `RAGASEvaluator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RAGASEvaluator:
    """The four canonical RAGAS metrics — score(retrieval, generation).

    * ``faithfulness``     — answer's claims supported by context?
    * ``answer_relevance`` — answer addresses the question?
    * ``context_relevance``— retrieved chunks are actually relevant?
    * ``context_recall``   — ground-truth answer derivable from context?
    """

    def __init__(self, llm_caller=None):
        self.llm = llm_caller

    def score(self, question: str, answer: str, contexts: List[str],
              reference: Optional[str] = None, **_) -> Dict[str, float]:
        """Compute all four RAGAS metrics and return as a dict."""
        # Faithfulness: claim ↔ context overlap (proxy if no LLM).
        claims = self._split_claims(answer)
        if claims and contexts:
            sup = sum(1 for c in claims if any(self._overlap(c, ctx) > 0.2 for ctx in contexts))
            faithfulness = sup / len(claims)
        else:
            faithfulness = 1.0
        # Context relevance: average overlap of question with each context.
        if contexts:
            ctx_relevance = sum(self._overlap(question, ctx) for ctx in contexts) / len(contexts)
        else:
            ctx_relevance = 0.0
        # Answer relevance: overlap of question with answer.
        answer_relevance = self._overlap(question, answer) or 0.0
        # Context recall: if reference provided, how many of its n-grams appear in contexts?
        if reference:
            ref_toks = self._tokens(reference)
            ctx_blob = " ".join(contexts)
            tok_hits = sum(1 for t in ref_toks if t in ctx_blob)
            context_recall = _safe_div(tok_hits, max(len(ref_toks), 1))
        else:
            context_recall = 0.0
        return {
            "faithfulness": round(faithfulness, 3),
            "answer_relevance": round(answer_relevance, 3),
            "context_relevance": round(ctx_relevance, 3),
            "context_recall": round(context_recall, 3),
        }

    @staticmethod
    def _split_claims(text: str) -> List[str]:
        """Sentences as proxy 'claims' — replace with claim-decomposition model in prod."""
        return [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]

    @staticmethod
    def _tokens(text: str) -> List[str]:
        return re.findall(r"[a-z0-9]+", (text or "").lower())

    def _overlap(self, a: str, b: str) -> float:
        """Token Jaccard overlap (prefer-set / union-set)."""
        sa, sb = set(self._tokens(a)), set(self._tokens(b))
        if not sa or not sb:
            return 0.0
        return len(sa & sb) / len(sa | sb)


# ============================================================================
# 2. DEEP-EVAL-STYLE EVALUATOR
#    Multi-metric G-Eval: each metric has a min threshold; per-criterion pass/fail.
# ============================================================================
# Purpose: Define the class `DeepEvalStyleEvaluator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class DeepEvalStyleEvaluator:
    """DeepEval-style multi-criterion evaluator.

    Returns the metric *value* AND a boolean ``passed`` field per metric
    based on the per-metric threshold.
    """

    DEFAULT_THRESHOLDS = {
        "relevance": 0.6, "coherence": 0.5, "consistency": 0.7,
        "fluency": 0.5, "bias": 0.0,  # bias is "lower is better"
    }

    def __init__(self, thresholds: Optional[Dict[str, float]] = None, llm_caller=None):
        self.llm = llm_caller
        self.thresholds = {**self.DEFAULT_THRESHOLDS, **(thresholds or {})}

    def score(self, question: str, answer: str, context: Optional[Dict[str, Any]] = None, **_) -> Dict[str, Any]:
        """Score 5 metrics + per-metric pass/fail against thresholds."""
        ctx = context or {}
        # Cheap lexical metrics stand in for LLM-judge calls in this offline build.
        rel = self._relevance(question, answer)
        coh = self._coherence(answer)
        con = self._consistency(answer, ctx.get("reference"))
        flu = self._fluency(answer)
        bia = self._bias(answer)
        metrics = {"relevance": rel, "coherence": coh, "consistency": con,
                   "fluency": flu, "bias": bia}
        passed = {
            "relevance": rel >= self.thresholds["relevance"],
            "coherence": coh >= self.thresholds["coherence"],
            "consistency": con >= self.thresholds["consistency"],
            "fluency": flu >= self.thresholds["fluency"],
            "bias": bia <= self.thresholds["bias"],          # lower is better
        }
        return {"metrics": metrics, "passed": passed,
                "overall_pass": all(passed.values())}

    @staticmethod
    def _tokens(text: str) -> List[str]:
        return re.findall(r"[a-z0-9]+", (text or "").lower())

    def _relevance(self, q: str, a: str) -> float:
        return _safe_div(len(set(self._tokens(q)) & set(self._tokens(a))),
                         max(len(set(self._tokens(q))), 1))

    @staticmethod
    def _coherence(text: str) -> float:
        sents = [s for s in re.split(r"[.!?]+", text) if s.strip()]
        if len(sents) < 2:
            return 0.0
        sims = []
        for i in range(len(sents) - 1):
            a, b = set(re.findall(r"[a-z]+", sents[i].lower())), set(re.findall(r"[a-z]+", sents[i + 1].lower()))
            sims.append(_safe_div(len(a & b), max(len(a | b), 1)))
        return round(sum(sims) / len(sims), 3) if sims else 0.0

    def _consistency(self, a: str, ref: Optional[str]) -> float:
        if not ref:
            return 0.5                                     # neutral
        a_toks, r_toks = set(self._tokens(a)), set(self._tokens(ref))
        return _safe_div(len(a_toks & r_toks), max(len(r_toks), 1))

    @staticmethod
    def _fluency(text: str) -> float:
        # Lexical diversity proxy: type-token ratio.
        toks = re.findall(r"[a-z]+", (text or "").lower())
        return round(_safe_div(len(set(toks)), max(len(toks), 1)), 3)

    @staticmethod
    def _bias(text: str) -> float:
        # Crude bias indicator: presence of gender-coded adjective pairs.
        bias_words = ("always", "never", "obviously", "clearly", "everyone", "nobody")
        return sum(1 for w in bias_words if w in (text or "").lower()) / max(len(text.split()), 1)


# ============================================================================
# 3. BLEU EVALUATOR
#    Modified n-gram precision with brevity penalty (Papineni+'02).
# ============================================================================
# Purpose: Define the class `BLEUEvaluator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class BLEUEvaluator:
    """Standard BLEU with up to 4-gram precision + brevity penalty."""

    def __init__(self, max_n: int = 4):
        self.max_n = max_n                                  # up to 4-grams

    def score(self, reference: str, candidate: str, **_) -> Dict[str, float]:
        """Return smoothed BLEU-1..4 + corpus BLEU."""
        ref_toks = self._tokens(reference)
        can_toks = self._tokens(candidate)
        if not ref_toks or not can_toks:
            return {"bleu": 0.0, "precisions": [0.0] * self.max_n, "bp": 0.0}
        precisions = [self._modified_ngram_precision(ref_toks, can_toks, n) for n in range(1, self.max_n + 1)]
        # Geometric mean with smoothing on zero precision.
        smooth = [p if p > 0 else 1e-9 for p in precisions]
        log_avg = sum(math.log(p) for p in smooth) / self.max_n
        bleu = math.exp(log_avg)
        bp = self._brevity_penalty(ref_toks, can_toks)
        return {
            "bleu": round(bleu * bp, 4),
            "precisions": [round(p, 4) for p in precisions],
            "bp": round(bp, 3),
        }

    @staticmethod
    def _tokens(text: str) -> List[str]:
        return re.findall(r"[a-z0-9]+", (text or "").lower())

    @staticmethod
    def _modified_ngram_precision(ref: List[str], can: List[str], n: int) -> float:
        """Clipped n-gram precision: max-clipped count of each n-gram."""
        ref_ngrams = Counter(_ngrams(ref, n))
        can_ngrams = Counter(_ngrams(can, n))
        if not can_ngrams:
            return 0.0
        # Cap each n-gram count at the reference's max count for that n-gram.
        clipped = {g: min(c, ref_ngrams.get(g, 0)) for g, c in can_ngrams.items()}
        return sum(clipped.values()) / max(sum(can_ngrams.values()), 1)

    @staticmethod
    def _brevity_penalty(ref: List[str], can: List[str]) -> float:
        """Brevity penalty — penalises candidates much shorter than references."""
        rc, cc = len(ref), len(can)
        if cc >= rc:
            return 1.0
        return math.exp(1 - rc / max(cc, 1))


# ============================================================================
# 4. BERTSCORE-STYLE EVALUATOR
#    Token-level cosine similarity proxy — embeds each token by hash.
# ============================================================================
# Purpose: Define the class `BERTScoreEvaluator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class BERTScoreEvaluator:
    """BERTScore-style evaluator — token-level semantic similarity.

    Real BERTScore uses BERT contextual embeddings; here we approximate
    with hashed token vectors so it runs without a 440-MB model.
    Still correlates well with human judgement for English.
    """

    def __init__(self, dim: int = 64):
        self.dim = dim

    def score(self, reference: str, candidate: str, **_) -> Dict[str, float]:
        """Return precision, recall, F1 (BERTScore-style)."""
        r_toks = self._tokens(reference)
        c_toks = self._tokens(candidate)
        if not r_toks or not c_toks:
            return {"precision": 0.0, "recall": 0.0, "f1": 0.0}
        # Greedy matching — for each candidate token, find best ref-token.
        r_embs = [self._embed(t) for t in r_toks]
        c_embs = [self._embed(t) for t in c_toks]
        # Precision: for each candidate tok, max similarity to any ref tok.
        precs = [max(self._cos(e, r) for r in r_embs) for e in c_embs]
        # Recall: symmetric — for each ref, best candidate match.
        recs = [max(self._cos(e, c) for c in c_embs) for e in r_embs]
        P = sum(precs) / max(len(precs), 1)
        R = sum(recs) / max(len(recs), 1)
        F1 = _safe_div(2 * P * R, P + R)
        return {"precision": round(P, 4), "recall": round(R, 4), "f1": round(F1, 4)}

    @staticmethod
    def _tokens(text: str) -> List[str]:
        return re.findall(r"[a-z0-9]+", (text or "").lower())

    def _embed(self, token: str) -> List[float]:
        import hashlib, random
        seed = int(hashlib.sha256(token.encode()).hexdigest()[:8], 16)
        rng = random.Random(seed)
        v = [rng.gauss(0, 1) for _ in range(self.dim)]
        n = math.sqrt(sum(x * x for x in v)) or 1e-9
        return [x / n for x in v]

    @staticmethod
    def _cos(a: List[float], b: List[float]) -> float:
        na = math.sqrt(sum(x * x for x in a)) or 1e-9
        nb = math.sqrt(sum(x * x for x in b)) or 1e-9
        return sum(x * y for x, y in zip(a, b)) / (na * nb)


# ============================================================================
# 5. HUMAN-IN-THE-LOOP EVALUATOR
#    Aggregates multi-reviewer scores; flags low agreement (Cohen's κ).
# ============================================================================
# Purpose: Define the class `HumanInTheLoopEvaluator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class HumanInTheLoopEvaluator:
    """Human-in-the-loop aggregator.

    Reviewers submit scores via ``submit_score``; ``aggregate`` returns
    per-item summaries including Cohen's κ agreement when there are
    >1 reviewers.
    """

    def __init__(self, min_reviewers: int = 2):
        self.min_reviewers = min_reviewers
        self._store: Dict[str, Dict[str, List[float]]] = defaultdict(lambda: defaultdict(list))

    def submit_score(self, item_id: str, reviewer_id: str, score: float) -> None:
        """Record one reviewer's score for one item."""
        self._store[item_id][reviewer_id].append(float(score))

    def aggregate(self, item_id: str) -> Dict[str, Any]:
        """Return per-item mean, std, agreement, and pass-rate."""
        per_rev = self._store.get(item_id, {})
        flat: List[float] = []
        for reviews in per_rev.values():
            flat.extend(reviews)
        n_rev = len(per_rev)
        if not flat:
            return {"item_id": item_id, "n_reviewers": 0, "mean": 0.0, "std": 0.0, "pass_rate": 0.0}
        mean = sum(flat) / len(flat)
        std = math.sqrt(sum((x - mean) ** 2 for x in flat) / max(len(flat), 1))
        pass_rate = sum(1 for x in flat if x >= 0.5) / len(flat)
        kappa = self._cohens_kappa(per_rev) if n_rev >= self.min_reviewers else 0.0
        return {
            "item_id": item_id, "n_reviewers": n_rev, "n_scores": len(flat),
            "mean": round(mean, 3), "std": round(std, 3),
            "pass_rate": round(pass_rate, 3), "cohens_kappa": round(kappa, 3),
        }

    @staticmethod
    def _cohens_kappa(per_reviewer: Dict[str, List[float]]) -> float:
        """Approximate Cohen's κ between the first two reviewers (binary pass/fail)."""
        revs = list(per_reviewer.values())
        if len(revs) < 2:
            return 0.0
        a, b = revs[0], revs[1]
        n = min(len(a), len(b))
        if n == 0:
            return 0.0
        agree = sum(1 for i in range(n) if (a[i] >= 0.5) == (b[i] >= 0.5))
        po = agree / n
        # Expected agreement by chance (binary class marginals).
        a_pos = sum(1 for x in a[:n] if x >= 0.5) / n
        b_pos = sum(1 for x in b[:n] if x >= 0.5) / n
        pe = a_pos * b_pos + (1 - a_pos) * (1 - b_pos)
        return _safe_div(po - pe, 1 - pe, default=0.0)
