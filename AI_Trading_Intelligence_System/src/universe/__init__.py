"""Universe package — symbol catalog, sector tagging, asset-class metadata.

Exposes helpers for searching/filtering symbols across equities/crypto/FX/commodities/ETF.
No external network calls; this is pure metadata.
"""
# AUTO-DOCUMENTATION: logical comments: src/universe/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from .symbols import (
    ASSET_CLASSES,
    SYMBOLS,
    Sector,
    SymbolMeta,
    find_by_sector,
    find_by_asset_class,
    search,
    universe_stats,
    get,
)

__all__ = [
    "ASSET_CLASSES",
    "SYMBOLS",
    "Sector",
    "SymbolMeta",
    "find_by_sector",
    "find_by_asset_class",
    "search",
    "universe_stats",
    "get",
]
