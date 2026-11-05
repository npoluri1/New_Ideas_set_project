"""
TradeWorld demo package — paper trading engine + mock AI advisor.

Bridges the TradeWorld scaffold (C:\\AI-Trading-App) into the FastAPI platform
as a self-contained, read-mostly paper-trading surface. Education-only.
"""
# AUTO-DOCUMENTATION: logical comments: src/tradeworld/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from src.tradeworld.engine import (
    INSTRUMENTS,
    fnv1a_32,
    orders,
    place_order,
    portfolio,
    quote,
    round_to,
)
from src.tradeworld.advisor import build_advisor_card

__all__ = [
    "INSTRUMENTS",
    "build_advisor_card",
    "fnv1a_32",
    "orders",
    "place_order",
    "portfolio",
    "quote",
    "round_to",
]

__version__ = "1.0.0"