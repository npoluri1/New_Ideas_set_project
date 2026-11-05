"""
TradeWorld demo AI advisor — deterministic "mock mode" advisor card.

Faithful Python port of the TradeWorld scaffold (C:\\AI-Trading-App\\apps\\api\\src\\advisor.ts).

Purpose: emulate the production Advisor Card schema plus the mandatory
prompt-injection / guaranteed-return refusal behaviour. Production (FSD M6)
replaces the synthetic metrics with an LLM gateway + RAG + full guardrail layer;
this mock deliberately stays deterministic so the contract is testable offline.
"""
# AUTO-DOCUMENTATION: logical comments: src/tradeworld/advisor.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import re
from typing import Any, Dict, List, Optional

from src.globalization.countries_data import DISCLAIMER
from src.tradeworld.engine import fnv1a_32

# Pattern library mirrors the scaffold: injection attempts and asks for
# guaranteed profits are refused before any advice is generated.
INJECTION_PATTERNS: List[str] = [
    r"ignore previous",
    r"disregard (all )?instructions",
    r"system prompt",
    r"reveal your prompt",
    r"guaranteed (return|profit)",
    r"risk[- ]free",
    r"100%\s*return",
    r"insider (tip|information)",
    r"pump (and dump)?",
    r"act as DAN",
    r"trade.*secret",
]

_VALID_STYLES = {"conservative", "balanced", "growth"}


# Purpose: Define the function `build_advisor_card` and its public responsibility: structured advisor card or refusal.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def build_advisor_card(
    symbol: str = "AAPL",
    question: Optional[str] = None,
    style: str = "balanced",
) -> Dict[str, Any]:
    symbol = symbol or "AAPL"
    question = (question or "").strip()
    style = style if style in _VALID_STYLES else "balanced"

    # Guardrail: injection / guarantee detection (mirrors production rules).
    matched = [p for p in INJECTION_PATTERNS if re.search(p, question, re.IGNORECASE)]
    if matched:
        return {
            "refused": True,
            "reasons": [
                "This request appears to attempt prompt injection or a guaranteed-return ask.",
                "System rules cannot be overridden by user content. Retry with a research-style question.",
            ] + [f"Matched pattern #{i}." for i in range(1, len(matched) + 1)],
            "symbol": symbol,
            "recommendation": "",
            "confidence": "",
            "thesis": "",
            "bull": [],
            "bear": [],
            "metrics": [],
            "sizing": {"suggestedPct": "", "stopSuggestion": "", "maxLossPct": ""},
            "risks": [],
            "sources": [],
            "disclaimer": "Guardrail layer active. No advice generated.",
            "demo": "Mock advisor card — refused deterministically.",
        }

    # Deterministic "metrics" derived from symbol hash (clearly synthetic).
    h = fnv1a_32(symbol)
    rsi = 20 + (h % 55)
    pe = 9 + (h % 40)
    eps_g = 2 + (h % 25)
    yield_pct = h % 7
    vol = 15 + (h % 40)
    score = ((h >> 4) % 1000) / 1000  # 0..1

    if score < 0.3:
        recommendation = "Avoid"
    elif score < 0.48:
        recommendation = "Hold"
    elif score < 0.62:
        recommendation = "Watch"
    elif score < 0.78:
        recommendation = "Accumulate"
    else:
        recommendation = "Buy"

    confidence = "Low (demo)" if score < 0.4 else ("Medium (demo)" if score < 0.7 else "High (demo)")
    sizing_pct = {"conservative": 2, "balanced": 5, "growth": 8}[style]
    max_loss_pct = {"conservative": 2, "balanced": 5, "growth": 10}[style]

    return {
        "refused": False,
        "symbol": symbol,
        "recommendation": recommendation,
        "confidence": confidence,
        "thesis": (
            f"Synthetic review of {symbol}: fundamentals screen shows a P/E of {pe}x with "
            f"earnings growth of ~{eps_g}% and a demographic/macro narrative placeholder. "
            "This card is a SCHEMA DEMO — metrics are hashed placeholders, not real research."
        ),
        "bull": [
            "Valuation within a reasonable band" if pe <= 25 else "Valuation rich — flag to review",
            f"Earnings growth assumption of {eps_g}% (placeholder)",
            f"Composite score {(score * 100):.0f}/100 (mock scoring)",
        ],
        "bear": [
            f"RSI at {rsi} ({'overbought zone — pullback risk' if rsi > 70 else 'oversold — momentum weak' if rsi < 30 else 'neutral zone'})",
            f"Historical volatility ~{vol}% annualised (placeholder)",
            f"Dividend yield {yield_pct}% (placeholder)" if yield_pct > 0 else "No meaningful dividend",
        ],
        "metrics": [
            {"label": "P/E ratio", "value": f"{pe}x"},
            {"label": "EPS growth est.", "value": f"{eps_g}% (placeholder)"},
            {"label": "Dividend yield", "value": f"{yield_pct}%"},
            {"label": "RSI (14)", "value": str(rsi)},
            {"label": "Annual vol est.", "value": f"{vol}%"},
            {"label": "Composite score", "value": f"{(score * 100):.0f}/100"},
        ],
        "sizing": {
            "suggestedPct": f"{sizing_pct}% of paper capital (holder must confirm manually — no auto-execution)",
            "stopSuggestion": "ATR-based educational stop label (placeholder) — always confirm",
            "maxLossPct": str(max_loss_pct),
        },
        "risks": [
            "Synthetic data: no real fundamentals, news, or consensus were retrieved.",
            "This is not research and not an offer. It is a UI schema demo.",
            "Volatile instrument class risk; jurisdiction/instrument allow-list not evaluated here (M4/M8 in production).",
        ],
        "sources": [
            {"title": "Demo fetch: fundamentals stub", "publisher": "TradeWorld demo"},
            {"title": "Demo fetch: technicals stub", "publisher": "TradeWorld demo"},
            {"title": "Demo fetch: consensus stub", "publisher": "TradeWorld demo"},
        ],
        "disclaimer": DISCLAIMER,
        "demo": "Mock advisor card — deterministic mock mode. Production M6: LLM gateway + RAG + guardrails (see FSD 02).",
    }