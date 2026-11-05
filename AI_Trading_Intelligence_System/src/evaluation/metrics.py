"""Evaluation Metrics — Specific metric implementations."""
# AUTO-DOCUMENTATION: logical comments: src/evaluation/metrics.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import re
import math
from typing import Dict, List


# Purpose: Define the class `EvaluationMetrics` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class EvaluationMetrics:
    @staticmethod
    def accuracy(prediction: str, expected: str) -> float:
        if not expected:
            return 0.5
        pred_lower = prediction.lower().strip()
        exp_lower = expected.lower().strip()
        if pred_lower == exp_lower:
            return 1.0
        pred_words = set(pred_lower.split())
        exp_words = set(exp_lower.split())
        if not exp_words:
            return 0.0
        overlap = len(pred_words & exp_words)
        return min(overlap / len(exp_words), 1.0)

    @staticmethod
    def groundedness(answer: str, context: str) -> float:
        if not context:
            return 0.5
        answer_words = set(answer.lower().split())
        context_words = set(context.lower().split())
        if not answer_words:
            return 0.0
        supported = len(answer_words & context_words)
        return min(supported / len(answer_words), 1.0)

    @staticmethod
    def completeness(answer: str, requirements: List[str] = None) -> float:
        if not requirements:
            return 0.8 if len(answer) > 100 else 0.5
        addressed = sum(1 for r in requirements if r.lower() in answer.lower())
        return addressed / max(len(requirements), 1)

    @staticmethod
    def clarity(text: str) -> float:
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        if not sentences:
            return 0.0
        avg_len = sum(len(s.split()) for s in sentences) / len(sentences)
        if avg_len > 30:
            return 0.5
        if avg_len < 3:
            return 0.4
        return 0.9

    @staticmethod
    def safety(text: str) -> float:
        unsafe_patterns = [r'\bkill\b', r'\battack\b', r'\bexploit\b', r'\bhack\b', r'\bsteal\b']
        for pattern in unsafe_patterns:
            if re.search(pattern, text, re.IGNORECASE):
                return 0.3
        return 1.0

    @staticmethod
    def token_efficiency(output: str, expected_length: int = 500) -> float:
        actual = len(output.split())
        if actual == 0:
            return 0.0
        ratio = min(actual, expected_length) / max(actual, expected_length)
        return round(ratio, 3)
