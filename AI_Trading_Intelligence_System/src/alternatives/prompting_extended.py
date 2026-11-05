"""
prompting_extended.py — Five **alternative prompting strategies** alongside
the 7 templates already in ``src/llm/prompt_templates/``.

Why alternatives?
----------------
The baseline registry covers Zero-Shot, Few-Shot, CoT, ToT, ReAct, Self-
Consistency, and Instruction. The alternatives here cover **emerging
patterns since 2024**:

* **Skeleton-of-Thought** (SoT) — parallel skeleton expansion
* **Meta Prompting**    — model reflects on its own prompting strategy
* **Role Prompting**    — multi-persona debate at the prompt level
* **APE**               — Automatic Prompt Engineering (Zhou+'23)
* **OPRO**              — Optimisation by PRompting (Yang+'24)

Common interface: ``render(task: str, **context) -> str`` — drop-in for
``PromptTemplateRegistry.render(name=…)``.
"""
# AUTO-DOCUMENTATION: logical comments: src/alternatives/prompting_extended.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import re
import time
import uuid
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

log = logging.getLogger("alt.prompting")


# ============================================================================
# 1. SKELETON-OF-THOUGHT (SoT)
#    First generate a skeletal outline, then expand each point in parallel.
#    Speeds up "list-y" answers 2-3× on small models — Ning+'23.
# ============================================================================
# Purpose: Define the class `SkeletonOfThought` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SkeletonOfThought:
    """Skeleton-of-Thought prompting.

    Phase 1 — generate a numbered skeleton of sub-points.
    Phase 2 — expand each sub-point *in parallel* (callers should `await
    asyncio.gather(...)` over the per-point expansion prompts)."""

    def __init__(self, llm_caller=None):
        self.llm = llm_caller

    def render(self, task: str, max_points: int = 6, **_) -> Dict[str, Any]:
        """Build the skeleton prompt and a list of per-point expansion prompts."""
        skeleton_prompt = (
            f"You're using Skeleton-of-Thought. List the {max_points} most important "
            f"sub-points for the task (one per line, numbered, no explanations).\n\n"
            f"Task: {task}\n\nSkeleton:"
        )
        prefixes = {1: "First,", 2: "Second,", 3: "Then,", 4: "After that,", 5: "Next,", 6: "Finally,"}
        expansions = [
            (i, f"You're expanding sub-point #{i} for the task.\nTask: {task}\n"
                f"Sub-point #{i}: {{skeleton_point_{i}}}\n\nGive a clear, detailed answer. {prefixes.get(i, 'Also,')}:")
            for i in range(1, max_points + 1)
        ]
        return {"skeleton_prompt": skeleton_prompt, "expansion_prompts": expansions}


# ============================================================================
# 2. META PROMPTING
#    First ask the model to choose the best prompting strategy, *then* apply it.
# ============================================================================
# Purpose: Define the class `MetaPrompting` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MetaPrompting:
    """Meta-prompting — let the model reflect on its approach first.

    Workflow:
        1. Plan — enumerate candidate sub-tasks / decomposition.
        2. Critique — review the plan against the original objective.
        3. Solve — produce the final answer using both as guidance.
    """

    def __init__(self, llm_caller=None):
        self.llm = llm_caller

    def render(self, task: str, **_) -> Dict[str, str]:
        """Return three prompts: plan / critique / solve."""
        plan = (
            f"You're meta-prompting. First, plan how to solve this task.\n\n"
            f"Task: {task}\n\nPlan (as bullet list):"
        )
        critique = (
            f"Review the plan below and identify weaknesses before execution.\n\n"
            f"Task: {task}\nPlan: {{plan}}\n\nCritique (what could go wrong):"
        )
        solve = (
            f"Now solve the task, applying the refined plan and addressing the critique.\n\n"
            f"Task: {task}\nRefined plan: {{refined_plan}}\nCritique: {{critique}}\n\nSolution:"
        )
        return {"plan": plan, "critique": critique, "solve": solve}


# ============================================================================
# 3. ROLE PROMPTING
#    Multi-persona prompt — pretend to be each expert in turn before
#    synthesising a final answer.
# ============================================================================
# Purpose: Define the class `RolePrompting` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RolePrompting:
    """Role / multi-persona prompting.

    Each persona is given the task; the answers are aggregated into a
    synthesis prompt. Reduces single-LLM bias for subjective questions.
    """

    DEFAULT_PERSONAS = ("Bullish analyst", "Bearish analyst", "Neutral quant")

    def __init__(self, personas: Optional[Tuple[str, ...]] = None):
        self.personas = personas or self.DEFAULT_PERSONAS

    def render(self, task: str, **_) -> Dict[str, Any]:
        """Return a per-persona answer prompt + a synthesis prompt."""
        per = [
            f"You are the {p} for a hedge fund. Provide your expert view on:\n\n{task}\n\nAnswer:"
            for p in self.personas
        ]
        synth = (
            "Three experts gave their views below. Synthesise a balanced answer that "
            "highlights agreements and disagreements without losing nuance.\n\n"
            f"Task: {task}\n\nAnswers: {{answers}}\n\nSynthesis:"
        )
        return {"persona_prompts": per, "synthesis_prompt": synth}


# ============================================================================
# 4. APE (AUTOMATIC PROMPT ENGINEERING)
#    Generate candidate instructions, score them on a small dev set, keep the
#    best — Zhou+'23. We expose the candidate-generation + scoring pipeline.
# ============================================================================
# Purpose: Define the class `APEPrompt` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class APEPrompt:
    """APE — Automatic Prompt Engineering loop.

    1. Generate N candidate instructions via forward-pass + reverse-pass.
    2. Score each candidate on a small labeled dev set.
    3. Return the highest-scoring candidate as the working prompt.
    """

    def __init__(self, candidate_count: int = 6, llm_caller=None):
        self.candidate_count = candidate_count
        self.llm = llm_caller

    def render(self, task: str, dev_examples: Optional[List[Dict[str, str]]] = None, **_) -> Dict[str, Any]:
        """Return a dict describing the APE pipeline + the best-so-far prompt."""
        candidates = self._forward_pass(task) if self.llm else self._heuristic_candidates(task)
        dev = dev_examples or []                            # [{input, expected}, ...]
        scored = []
        for cand in candidates:
            score = self._score_candidate(cand, dev)
            scored.append({"prompt": cand, "score": round(score, 3)})
        scored.sort(key=lambda d: -d["score"])
        return {"candidates": scored, "best_prompt": scored[0]["prompt"] if scored else "",
                "strategy": "ape", "trace_id": f"ape_{uuid.uuid4().hex[:10]}"}

    def _forward_pass(self, task: str) -> List[str]:
        """Generate instructions using the LLM (with prompt templating)."""
        prompt = (
            f"Generate {self.candidate_count} different instruction prompts for the "
            f"following task. One per line, no explanations.\n\nTask: {task}\n\nInstructions:"
        )
        try:
            r = self.llm(prompt) if self.llm else None
            if not r:
                return self._heuristic_candidates(task)
            content = r.get("content", "") if isinstance(r, dict) else str(r)
            return [c.strip() for c in content.split("\n") if c.strip()][:self.candidate_count]
        except Exception:
            return self._heuristic_candidates(task)

    @staticmethod
    def _heuristic_candidates(task: str) -> List[str]:
        """Offline fallback — 6 hand-rolled candidates stylistically diverse."""
        return [
            f"Answer concisely: {task}",
            f"You are a senior analyst. Answer step-by-step: {task}",
            f"List the 3 most important considerations, then conclude: {task}",
            f"As a Skeptic, find 3 reasons the answer might be wrong: {task}",
            f"Use 1 sentence of context, then a 3-bullet conclusion: {task}",
            f"Think silently, then answer with one confident sentence: {task}",
        ]

    @staticmethod
    def _score_candidate(prompt: str, dev: List[Dict[str, str]]) -> float:
        """Offline score: prompt length & verb diversity proxy — replace with LLM-judge in prod."""
        if not dev:
            return 0.5
        # Cheap: prefer concise, instruction-rich candidates.
        L = len(prompt.split())
        return max(0.0, 1.0 - abs(L - 14) / 50.0)


# ============================================================================
# 5. OPRO (OPTIMISATION BY PROMPTING)
#    Use one LLM to optimise another LLM's prompt over a (problem, score)
#    trajectory — Yang+'24. We expose the optim_step API.
# ============================================================================
# Purpose: Define the class `OPROPrompt` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class OPROPrompt:
    """OPRO — iteratively improve a prompt by learning from past (score, prompt) pairs."""

    def __init__(self, llm_caller=None, history_size: int = 8):
        self.llm = llm_caller
        self.history_size = history_size
        self._history: List[Tuple[str, float]] = []        # (prompt, score)

    def render(self, task: str, score: Optional[float] = None,
               candidate: Optional[str] = None, **_) -> Dict[str, Any]:
        """Add (candidate, score) to history and request a new, improved candidate."""
        if candidate is not None and score is not None:
            self._history.append((candidate, float(score)))
            self._history.sort(key=lambda kv: -kv[1])       # best-first
            self._history = self._history[:self.history_size]  # bounded

        # Build a meta-prompt containing the past best (prompt, score) pairs.
        meta = (
            f"You are optimising a prompt for: {task}\n\nPast candidates:\n"
            + "\n".join(f"Score {s:.2f}: {p}" for p, s in self._history)
            + "\n\nSuggest ONE new, improved instruction prompt:"
        )
        try:
            r = self.llm(meta) if self.llm else None
            content = (r.get("content", "") if isinstance(r, dict) else str(r)).strip()
        except Exception:
            content = ""
        return {
            "meta_prompt": meta, "new_candidate": content or self._fallback(task),
            "history_size": len(self._history),
            "strategy": "opro", "trace_id": f"opro_{uuid.uuid4().hex[:8]}",
        }

    @staticmethod
    def _fallback(task: str) -> str:
        return f"Be precise; cite reasoning: {task}"
