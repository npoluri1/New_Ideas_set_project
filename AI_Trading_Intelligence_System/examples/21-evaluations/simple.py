# AUTO-DOCUMENTATION: logical comments: examples/21-evaluations/simple.py
# Purpose: Minimal reference-based evaluator that scores a candidate answer
#          against a gold reference using exact-match and token F1, then gates
#          each metric against a pass threshold.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import List


# Purpose: Normalise free text into a lowercase alphanumeric token bag.
# Important: Normalisation must be identical for candidate and reference or
#            every overlap metric becomes unreliable.
def _tokens(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", (text or "").lower())


@dataclass
class EvalResult:
    """One metric outcome: name, score in [0,1], and pass/fail against a gate."""
    metric: str
    score: float
    passed: bool


# Purpose: Compute the two core reference-based metrics used across the repo.
# Important: Exact match is brittle; token F1 tolerates paraphrase. Banking
#            prompts keep both because correctness needs the strict signal.
class SimpleEvaluator:
    def __init__(self, pass_threshold: float = 0.5):
        self.pass_threshold = pass_threshold

    def exact_match(self, candidate: str, reference: str) -> float:
        """Return 1.0 when token bags are identical, otherwise 0.0."""
        return 1.0 if _tokens(candidate) == _tokens(reference) else 0.0

    def token_f1(self, candidate: str, reference: str) -> float:
        """F1 over token overlap -- harmonic mean of precision and recall."""
        cand, ref = set(_tokens(candidate)), set(_tokens(reference))
        if not ref:
            return 0.0
        overlap = len(cand & ref)
        precision = overlap / max(len(cand), 1)
        recall = overlap / len(ref)
        if precision + recall == 0.0:
            return 0.0
        return 2.0 * precision * recall / (precision + recall)

    def evaluate(self, candidate: str, reference: str) -> List[EvalResult]:
        """Score one candidate/reference pair with both metrics."""
        em = self.exact_match(candidate, reference)
        f1 = self.token_f1(candidate, reference)
        return [
            EvalResult("exact_match", em, em >= self.pass_threshold),
            EvalResult("token_f1", round(f1, 3), f1 >= self.pass_threshold),
        ]


# Purpose: Exercise the evaluator on representative good/paraphrased/bad answers.
def main() -> None:
    cases = [
        ("The capital of France is Paris.", "The capital of France is Paris."),
        ("Paris is the capital of France.", "The capital of France is Paris."),
        ("I like pizza.", "The capital of France is Paris."),
    ]
    evaluator = SimpleEvaluator(pass_threshold=0.5)
    print(f"{'candidate':<40} {'metric':<12} {'score':<6} {'pass'}")
    print("-" * 72)
    for candidate, reference in cases:
        for result in evaluator.evaluate(candidate, reference):
            print(f"{candidate[:38]:<40} {result.metric:<12} {result.score:<6.3f} {result.passed}")
        print("-" * 72)


if __name__ == "__main__":
    main()
