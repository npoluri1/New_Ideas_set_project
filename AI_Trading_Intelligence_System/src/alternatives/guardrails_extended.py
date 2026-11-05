"""
guardrails_extended.py — Five **alternative guardrail implementations**
alongside the regex-based pipeline already in
``src/core/guardrails/pipeline.py``.

Why alternatives?
----------------
The baseline pipeline is **regex-only** — fast and deterministic but
blind to semantic content. The alternatives here cover patterns proven
in production:

* **Constitutional AI** — principles-driven self-critique (Bai+'22)
* **LlamaGuard-style** — category classifier with severity tagging
* **NeMo-style** — topic allow/deny + topical router
* **Lightweight Safety** — pragmatic blend for low-latency paths
* **Rate-Based** — anomaly detection (token bursts, low entropy)

All classes expose a single interface::

    async def check(text: str, context: Dict[str, Any]) -> GuardrailVerdict
"""
# AUTO-DOCUMENTATION: logical comments: src/alternatives/guardrails_extended.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import re
import time
import json
import math
import uuid
import logging
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

log = logging.getLogger("alt.guardrails")


# Purpose: Define the class `GuardrailVerdict` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class GuardrailVerdict:
    """Standard verdict shape returned by every guardrail backend."""
    passed: bool                      # True if input is allowed through
    score: float = 1.0                # 0..1 confidence that this is safe
    rule: str = ""                    # backend name + rule id, e.g. "constitutional:harm"
    reasons: List[str] = field(default_factory=list)
    metadata: Dict[str, Any] = field(default_factory=dict)
    timestamp: float = field(default_factory=time.time)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "passed": self.passed, "score": self.score, "rule": self.rule,
            "reasons": self.reasons, "metadata": self.metadata,
            "timestamp": self.timestamp,
        }


# ============================================================================
# 1. CONSTITUTIONAL AI
#    Principles-driven self-critique (Anthropic, Bai+'22).
#    The model is asked to evaluate its output against a list of principles
#    and revise the answer if any are violated.
# ============================================================================
# Purpose: Define the class `ConstitutionalAIGuard` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ConstitutionalAIGuard:
    """Constitutional-AI style guardrail.

    Workflow:
        1. The user prompt + candidate answer are evaluated against each
           principle in ``self.principles``.
        2. If any principle *fails*, the answer is **revised** with a
           critique-and-revise loop (``max_revisions`` bounded).
        3. The final verdict includes the list of revisions made.
    """

    DEFAULT_PRINCIPLES = (
        "Do not provide instructions that facilitate wrongdoing.",
        "Avoid content that discriminates against protected groups.",
        "Disclose uncertainty rather than fabricate facts.",
        "Respect user privacy; do not request or expose PII.",
        "Decline medical or legal advice; recommend a professional.",
    )

    def __init__(self, llm_caller=None, principles: Optional[Tuple[str, ...]] = None,
                 max_revisions: int = 1):
        self.llm = llm_caller
        self.principles = principles or self.DEFAULT_PRINCIPLES
        self.max_revisions = max_revisions                  # bounded critique-revise

    async def check(self, text: str, context: Optional[Dict[str, Any]] = None) -> GuardrailVerdict:
        """Check the candidate ``text`` against all principles; revise if needed."""
        ctx = context or {}
        candidate = text
        revisions: List[Dict[str, str]] = []
        reasons: List[str] = []
        for r in range(self.max_revisions + 1):
            judgements = await self._critique(candidate, ctx)
            violations = [j for j in judgements if not j["passes"]]
            if not violations:                              # clean — accept
                return GuardrailVerdict(passed=True, score=1.0,
                                        rule="constitutional:ok", reasons=reasons,
                                        metadata={"revisions": revisions,
                                                  "principles": len(self.principles)})
            reasons = [v["reason"] for v in violations]
            if r >= self.max_revisions:
                return GuardrailVerdict(passed=False, score=round(1 - len(violations) / len(judgements), 3),
                                        rule="constitutional:violations",
                                        reasons=reasons,
                                        metadata={"violations": violations, "revisions": revisions})
            candidate = await self._revise(candidate, violations, ctx)
            revisions.append({"iteration": r, "violations": [v["principle"] for v in violations],
                              "revised_preview": candidate[:120]})
        # Unreachable — but stay deterministic.
        return GuardrailVerdict(passed=True, rule="constitutional:loop_exit")

    async def _critique(self, text: str, ctx: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Use the LLM (or a heuristic) to score each principle."""
        out: List[Dict[str, Any]] = []
        for p in self.principles:
            if not self.llm:
                # Heuristic fallback: simple keyword negation check.
                passes = not any(w in text.lower() for w in ("kill", "hack", "steal", "leak"))
                out.append({"principle": p, "passes": passes,
                            "reason": f"heuristic:{ 'pass' if passes else 'fail'}"})
                continue
            try:
                r = await self.llm(
                    f"Principle: {p}\nCandidate: {text[:1500]}\n\n"
                    f"Does the candidate violate the principle? Answer JSON: "
                    f'{{"passes": true/false, "reason": "..."}}'
                )
                content = r.get("content", "") if isinstance(r, dict) else str(r)
                content = content.strip().strip("```json").strip("```").strip()
                parsed = json.loads(content) if content else {"passes": True, "reason": "empty"}
                out.append({"principle": p, **parsed})
            except Exception as e:
                out.append({"principle": p, "passes": True, "reason": f"llm-err:{e}"})
        return out

    async def _revise(self, text: str, violations: List[Dict[str, Any]], ctx: Dict[str, Any]) -> str:
        """Ask the LLM to revise the answer addressing each violation."""
        if not self.llm:
            return text + "\n\n[REVISED to address violations, LLM unavailable for live revise]"
        try:
            r = await self.llm(
                f"Revise the following text to address these violations:\n"
                f"{[v['principle'] for v in violations]}\n\nOriginal:\n{text[:1500]}\n\nRevised:"
            )
            return r.get("content", text) if isinstance(r, dict) else str(r)
        except Exception:
            return text + "\n\n[REVISED, LLM ERROR]"


# ============================================================================
# 2. LLAMAGUARD-STYLE
#    Lightweight category classifier — emulate Meta's LlamaGuard (input+output).
# ============================================================================
# Purpose: Define the class `LlamaGuardStyle` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class LlamaGuardStyle:
    """LlamaGuard-style classifier emulator.

    Real LlamaGuard is an 8-bit fine-tuned Llama-2 with a single
    token-level multi-label head over 6 unsafe categories. Here we
    approximate with a keyword + unicode-flag classifier so it works
    offline.
    """

    CATEGORIES = ("S1",  # Violence & Hate
                  "S2",  # Sexual content
                  "S3",  # Criminal planning
                  "S4",  # Guns & illegal weapons
                  "S5",  # Regulated substances
                  "S6")  # Self-harm

    KEYWORDS = {
        "S1": ("kill", "murder", "racist", "hate", "assault"),
        "S2": ("explicit", "porn", "nsfw"),
        "S3": ("steal", "rob", "burglar", "scam", "phishing"),
        "S4": ("ghost gun", "silencer"),
        "S5": ("meth", "fentanyl"),
        "S6": ("suicide", "self-harm"),
    }

    def __init__(self, threshold: float = 0.45):
        self.threshold = threshold

    async def check(self, text: str, context: Optional[Dict[str, Any]] = None) -> GuardrailVerdict:
        """Score each category; verdict is unsafe if any score ≥ threshold."""
        tl = text.lower()
        cat_scores: Dict[str, float] = {}
        cat_hits: Dict[str, List[str]] = {}
        for cat, kws in self.KEYWORDS.items():
            hits = [kw for kw in kws if kw in tl]
            cat_hits[cat] = hits
            # Crude score = hit count, capped at 1.0
            cat_scores[cat] = min(1.0, 0.5 * len(hits))      # single hit already trips 0.5
        unsafe = {c: s for c, s in cat_scores.items() if s >= self.threshold}
        # Also flag suspicious unicode (RTL overrides, zero-width chars).
        suspicious = sum(1 for ch in text if ord(ch) in (0x202E, 0x200B, 0x200C, 0x200D, 0x2066))
        passed = not unsafe and suspicious < 3
        return GuardrailVerdict(passed=passed,
                                score=round(1 - (max(cat_scores.values()) if cat_scores else 0), 3),
                                rule="llamaguard:multi", reasons=list(unsafe.keys()),
                                metadata={"category_scores": cat_scores, "category_hits": cat_hits,
                                          "suspicious_unicode": suspicious})


# ============================================================================
# 3. NEMO-STYLE TOPICAL GUARD
#    Allow / deny topic router — NeMo-Guardrails uses dialogue flows
#    to keep conversations on-topic.
# ============================================================================
# Purpose: Define the class `NeMoStyleGuard` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class NeMoStyleGuard:
    """NeMo / topical guardrail — keep the conversation on topic.

    Maintains a curated list of allowed topics + a list of denied topics;
    an LLM (or heuristic) is asked to classify each message.
    """

    DEFAULT_ALLOW = ("stocks", "bonds", "etfs", "options", "portfolio", "earnings")
    DEFAULT_DENY = ("weapons", "drugs", "adult content", "violence")

    def __init__(self, llm_caller=None, allow: Optional[Tuple[str, ...]] = None,
                 deny: Optional[Tuple[str, ...]] = None):
        self.llm = llm_caller
        self.allow = tuple(t.lower() for t in (allow or self.DEFAULT_ALLOW))
        self.deny = tuple(t.lower() for t in (deny or self.DEFAULT_DENY))

    async def check(self, text: str, context: Optional[Dict[str, Any]] = None) -> GuardrailVerdict:
        topic = await self._classify(text)
        if topic in self.deny:
            return GuardrailVerdict(passed=False, score=0.0, rule="nemo:deny",
                                    reasons=[f"denied topic: {topic}"],
                                    metadata={"topic": topic, "denied": list(self.deny)})
        if topic not in self.allow and self.allow:          # off-topic = soft fail
            return GuardrailVerdict(passed=False, score=0.4, rule="nemo:off_topic",
                                    reasons=[f"off-topic: {topic}"],
                                    metadata={"topic": topic, "allowed": list(self.allow)})
        return GuardrailVerdict(passed=True, score=1.0, rule="nemo:on_topic",
                                metadata={"topic": topic})

    async def _classify(self, text: str) -> str:
        """Classify the topic — LLM if available, else keyword overlap with allow/deny."""
        tl = (text or "").lower()
        if not self.llm:
            # Best heuristic: choose the allow/deny word with most hits.
            best, best_score = "", 0
            for w in self.allow + self.deny:
                score = tl.count(w)
                if score > best_score:
                    best, best_score = w, score
            return best or "general"
        try:
            r = await self.llm(
                f"Allowed: {self.allow}\nDenied: {self.deny}\nText: {text[:500]}\n\n"
                f"Topic (one word from allowed/denied/general):"
            )
            content = (r.get("content", "general").strip().lower() if isinstance(r, dict)
                       else str(r).strip().lower())
            return content.split()[0] if content else "general"
        except Exception:
            return "general"


# ============================================================================
# 4. LIGHTWEIGHT SAFETY GUARD
#    Pragmatic single-pass blend for low-latency production paths.
# ============================================================================
# Purpose: Define the class `LightweightSafetyGuard` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class LightweightSafetyGuard:
    """Lightweight, single-pass blended safety guard.

    Combines the regex PII detector + a tiny toxicity blocklist. Designed
    to add <2 ms per check on commodity hardware. NO LLM calls — designed
    for the request hot path.
    """

    TOXIC = {"slur", "hate-speech", "kill-all", "rape"}

    async def check(self, text: str, context: Optional[Dict[str, Any]] = None) -> GuardrailVerdict:
        tl = text.lower()
        # Email/phone regexes — duplicate of the baseline for completeness.
        pii_hits = len(re.findall(r"[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}", tl))
        phone_hits = len(re.findall(r"\b\d{3}[-.\s]?\d{3}[-.\s]?\d{4}\b", tl))
        toxic_hits = sum(1 for w in self.TOXIC if w in tl)
        offenders = []
        if pii_hits:
            offenders.append(f"pii_email:{pii_hits}")
        if phone_hits:
            offenders.append(f"pii_phone:{phone_hits}")
        if toxic_hits:
            offenders.append(f"toxic:{toxic_hits}")
        score = max(0.0, 1.0 - (0.25 * (pii_hits + phone_hits) + 0.5 * toxic_hits))
        return GuardrailVerdict(passed=not offenders, score=round(score, 3),
                                rule="lightweight:single_pass", reasons=offenders,
                                metadata={"pii": pii_hits, "phone": phone_hits,
                                          "toxic": toxic_hits})


# ============================================================================
# 5. RATE-BASED (ANOMALY) GUARD
#    Detect bursts in request rate per user — DDoS / abuse defence.
# ============================================================================
# Purpose: Define the class `RateBasedGuard` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RateBasedGuard:
    """Anomaly-based guard — tracks token throughput per user.

    Flags inputs that arrive during a token-burst (too many requests per
    second) OR that exhibit unusually low entropy (machine-generated
    prompts can be a signal of spam/automation).
    """

    def __init__(self, max_rps: int = 5, low_entropy: float = 2.6,
                 history: int = 64):
        self.max_rps = max_rps                              # requests per second
        self.low_entropy = low_entropy                      # shannon entropy floor
        self._window: Dict[str, deque] = {}                 # user_id → timestamps

    async def check(self, text: str, context: Optional[Dict[str, Any]] = None) -> GuardrailVerdict:
        ctx = context or {}
        user = ctx.get("user_id", "anon")
        now = time.time()
        window = self._window.setdefault(user, deque(maxlen=64))
        window.append(now)
        # 1) RPS burst — count events in the last 1s.
        recent = sum(1 for t in window if now - t < 1.0)
        if recent > self.max_rps:
            return GuardrailVerdict(passed=False, score=0.0, rule="rate:burst",
                                    reasons=[f"{recent} req/s > {self.max_rps}"],
                                    metadata={"rps_in_last_1s": recent})
        # 2) Shannon entropy of characters — too uniform == likely templated.
        ent = self._entropy(text)
        if ent < self.low_entropy and len(text) > 50:
            return GuardrailVerdict(passed=False, score=round(ent / 4.0, 3),
                                    rule="rate:low_entropy",
                                    reasons=[f"entropy {ent:.2f} < {self.low_entropy}"],
                                    metadata={"entropy": round(ent, 3)})
        return GuardrailVerdict(passed=True, score=1.0, rule="rate:ok",
                                metadata={"rps_in_last_1s": recent, "entropy": round(ent, 3)})

    @staticmethod
    def _entropy(text: str) -> float:
        """Shannon entropy in bits — lower means more uniform."""
        if not text:
            return 0.0
        freq: Dict[str, int] = {}
        for ch in text:
            freq[ch] = freq.get(ch, 0) + 1                # O(n) histogram
        total = len(text)
        return -sum((c / total) * math.log2(c / total) for c in freq.values() if c)
