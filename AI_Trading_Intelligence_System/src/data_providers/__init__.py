"""Live data providers — Yahoo Finance, CoinGecko, AlphaVantage with TTL cache.

Used by /api/v1/live/* endpoints. Falls back to /api/v1/trading/* (simulated) when no provider
has fresh data. NEVER modifies the existing simulated MarketDataEngine.
"""
# AUTO-DOCUMENTATION: logical comments: src/data_providers/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from .manager import (
    DataProvider,
    YFinanceProvider,
    CoinGeckoProvider,
    AlphaVantageProvider,
    MultiMarketProvider,
    AssetSnapshot,
    SnapshotCache,
)
