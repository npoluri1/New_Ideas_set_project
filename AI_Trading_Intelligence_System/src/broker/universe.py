"""
Broker-grade global instrument universe.

Purpose: supply the tradable symbols, exchanges, countries and asset classes that
mirror moomoo (US/HK/SG/CN), Kite/Groww/Upstox/Angel One (IN), and IBKR Mobile
(global multi-market) — all SIMULATED for the paper suite. This is the single
source of symbols for quotes, depth, options, futures, screener and order routing.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/universe.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import math
from typing import Any, Dict, List

# Deterministic per-symbol hashing reused by quotes/options/metrics.
from src.broker.hashutil import hash32

# ---------------------------------------------------------------------------
# Instrument catalog. fx = approximate FX rate to USD (used by margin/analytics).
# region groups by geography for the moomoo/IBKR multi-market navigation.
# ---------------------------------------------------------------------------

_INSTRUMENTS: List[Dict[str, Any]] = [
    # --- United States (moomoo / IBKR core) ---
    {"symbol": "AAPL", "name": "Apple Inc", "exchange": "NASDAQ", "country": "US", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 232, "fx": 1.0, "sector": "Technology", "region": "americas"},
    {"symbol": "MSFT", "name": "Microsoft Corp", "exchange": "NASDAQ", "country": "US", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 428, "fx": 1.0, "sector": "Technology", "region": "americas"},
    {"symbol": "NVDA", "name": "NVIDIA Corp", "exchange": "NASDAQ", "country": "US", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 142, "fx": 1.0, "sector": "Technology", "region": "americas"},
    {"symbol": "TSLA", "name": "Tesla Inc", "exchange": "NASDAQ", "country": "US", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 248, "fx": 1.0, "sector": "Consumer Cyclical", "region": "americas"},
    {"symbol": "AMZN", "name": "Amazon.com Inc", "exchange": "NASDAQ", "country": "US", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 186, "fx": 1.0, "sector": "Consumer Cyclical", "region": "americas"},
    {"symbol": "GOOGL", "name": "Alphabet Inc", "exchange": "NASDAQ", "country": "US", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 176, "fx": 1.0, "sector": "Technology", "region": "americas"},
    {"symbol": "META", "name": "Meta Platforms", "exchange": "NASDAQ", "country": "US", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 507, "fx": 1.0, "sector": "Technology", "region": "americas"},
    {"symbol": "JPM", "name": "JPMorgan Chase", "exchange": "NYSE", "country": "US", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 205, "fx": 1.0, "sector": "Financials", "region": "americas"},
    {"symbol": "V", "name": "Visa Inc", "exchange": "NYSE", "country": "US", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 275, "fx": 1.0, "sector": "Financials", "region": "americas"},
    {"symbol": "XOM", "name": "Exxon Mobil", "exchange": "NYSE", "country": "US", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 112, "fx": 1.0, "sector": "Energy", "region": "americas"},
    {"symbol": "UNH", "name": "UnitedHealth Group", "exchange": "NYSE", "country": "US", "currency": "USD", "type": "stock", "lot": 1, "tick": 0.01, "base": 495, "fx": 1.0, "sector": "Healthcare", "region": "americas"},
    {"symbol": "VOO", "name": "Vanguard S&P 500 ETF", "exchange": "NYSE Arca", "country": "US", "currency": "USD", "type": "etf", "lot": 1, "tick": 0.01, "base": 520, "fx": 1.0, "sector": "ETF", "region": "americas"},
    {"symbol": "QQQ", "name": "Invesco QQQ Trust", "exchange": "NASDAQ", "country": "US", "currency": "USD", "type": "etf", "lot": 1, "tick": 0.01, "base": 475, "fx": 1.0, "sector": "ETF", "region": "americas"},
    # --- India (Kite / Groww / Upstox / Angel One via NSE) ---
    {"symbol": "RELIANCE", "name": "Reliance Industries", "exchange": "NSE", "country": "IN", "currency": "INR", "type": "stock", "lot": 1, "tick": 0.05, "base": 2950, "fx": 0.012, "sector": "Energy", "region": "apac"},
    {"symbol": "TCS", "name": "Tata Consultancy Services", "exchange": "NSE", "country": "IN", "currency": "INR", "type": "stock", "lot": 1, "tick": 0.05, "base": 3850, "fx": 0.012, "sector": "Technology", "region": "apac"},
    {"symbol": "HDFCBANK", "name": "HDFC Bank", "exchange": "NSE", "country": "IN", "currency": "INR", "type": "stock", "lot": 1, "tick": 0.05, "base": 1510, "fx": 0.012, "sector": "Financials", "region": "apac"},
    {"symbol": "INFY", "name": "Infosys Ltd", "exchange": "NSE", "country": "IN", "currency": "INR", "type": "stock", "lot": 1, "tick": 0.05, "base": 1450, "fx": 0.012, "sector": "Technology", "region": "apac"},
    {"symbol": "ICICIBANK", "name": "ICICI Bank", "exchange": "NSE", "country": "IN", "currency": "INR", "type": "stock", "lot": 1, "tick": 0.05, "base": 1120, "fx": 0.012, "sector": "Financials", "region": "apac"},
    {"symbol": "SBIN", "name": "State Bank of India", "exchange": "NSE", "country": "IN", "currency": "INR", "type": "stock", "lot": 1, "tick": 0.05, "base": 790, "fx": 0.012, "sector": "Financials", "region": "apac"},
    {"symbol": "LT", "name": "Larsen & Toubro", "exchange": "NSE", "country": "IN", "currency": "INR", "type": "stock", "lot": 1, "tick": 0.05, "base": 3450, "fx": 0.012, "sector": "Industrials", "region": "apac"},
    {"symbol": "BHARTIARTL", "name": "Bharti Airtel", "exchange": "NSE", "country": "IN", "currency": "INR", "type": "stock", "lot": 1, "tick": 0.05, "base": 1250, "fx": 0.012, "sector": "Telecom", "region": "apac"},
    {"symbol": "TATAMOTORS", "name": "Tata Motors", "exchange": "NSE", "country": "IN", "currency": "INR", "type": "stock", "lot": 1, "tick": 0.05, "base": 940, "fx": 0.012, "sector": "Consumer Cyclical", "region": "apac"},
    {"symbol": "HDFC", "name": "HDFC Ltd", "exchange": "BSE", "country": "IN", "currency": "INR", "type": "stock", "lot": 1, "tick": 0.05, "base": 2730, "fx": 0.012, "sector": "Financials", "region": "apac"},
    {"symbol": "NIFTYSB", "name": "NIFTY 50 Index", "exchange": "NSE", "country": "IN", "currency": "INR", "type": "index", "lot": 1, "tick": 0.1, "base": 24850, "fx": 0.012, "sector": "Index", "region": "apac"},
    # --- Singapore (moomoo SGX) ---
    {"symbol": "DBS", "name": "DBS Group Holdings", "exchange": "SGX", "country": "SG", "currency": "SGD", "type": "stock", "lot": 100, "tick": 0.01, "base": 36.2, "fx": 0.74, "sector": "Financials", "region": "apac"},
    {"symbol": "O39", "name": "OCBC Bank", "exchange": "SGX", "country": "SG", "currency": "SGD", "type": "stock", "lot": 100, "tick": 0.01, "base": 14.9, "fx": 0.74, "sector": "Financials", "region": "apac"},
    {"symbol": "U11", "name": "UOB Group", "exchange": "SGX", "country": "SG", "currency": "SGD", "type": "stock", "lot": 100, "tick": 0.01, "base": 31.5, "fx": 0.74, "sector": "Financials", "region": "apac"},
    {"symbol": "C6L", "name": "Singapore Airlines", "exchange": "SGX", "country": "SG", "currency": "SGD", "type": "stock", "lot": 100, "tick": 0.01, "base": 6.4, "fx": 0.74, "sector": "Industrials", "region": "apac"},
    # --- Hong Kong (moomoo HKEX) ---
    {"symbol": "0700.HK", "name": "Tencent Holdings", "exchange": "HKEX", "country": "HK", "currency": "HKD", "type": "stock", "lot": 100, "tick": 0.01, "base": 380, "fx": 0.128, "sector": "Technology", "region": "apac"},
    {"symbol": "9988.HK", "name": "Alibaba Group", "exchange": "HKEX", "country": "HK", "currency": "HKD", "type": "stock", "lot": 100, "tick": 0.01, "base": 72, "fx": 0.128, "sector": "Technology", "region": "apac"},
    {"symbol": "0941.HK", "name": "China Mobile", "exchange": "HKEX", "country": "HK", "currency": "HKD", "type": "stock", "lot": 100, "tick": 0.01, "base": 75, "fx": 0.128, "sector": "Telecom", "region": "apac"},
    # --- Japan (moomoo/IBKR TSE) ---
    {"symbol": "7203.T", "name": "Toyota Motor", "exchange": "TSE", "country": "JP", "currency": "JPY", "type": "stock", "lot": 100, "tick": 1, "base": 2900, "fx": 0.0067, "sector": "Consumer Cyclical", "region": "apac"},
    {"symbol": "9984.T", "name": "SoftBank Group", "exchange": "TSE", "country": "JP", "currency": "JPY", "type": "stock", "lot": 100, "tick": 1, "base": 8450, "fx": 0.0067, "sector": "Technology", "region": "apac"},
    # --- Australia (IBKR ASX) ---
    {"symbol": "BHP.AX", "name": "BHP Group", "exchange": "ASX", "country": "AU", "currency": "AUD", "type": "stock", "lot": 1, "tick": 0.01, "base": 42, "fx": 0.65, "sector": "Materials", "region": "apac"},
    {"symbol": "CBA.AX", "name": "Commonwealth Bank", "exchange": "ASX", "country": "AU", "currency": "AUD", "type": "stock", "lot": 1, "tick": 0.01, "base": 128, "fx": 0.65, "sector": "Financials", "region": "apac"},
    # --- Europe (IBKR multi-market) ---
    {"symbol": "SAP.X", "name": "SAP SE", "exchange": "XETRA", "country": "DE", "currency": "EUR", "type": "stock", "lot": 1, "tick": 0.01, "base": 235, "fx": 1.08, "sector": "Technology", "region": "emea"},
    {"symbol": "SHEL.L", "name": "Shell plc", "exchange": "LSE", "country": "GB", "currency": "GBP", "type": "stock", "lot": 1, "tick": 0.01, "base": 26.2, "fx": 1.27, "sector": "Energy", "region": "emea"},
    {"symbol": "VOD.L", "name": "Vodafone Group", "exchange": "LSE", "country": "GB", "currency": "GBP", "type": "stock", "lot": 1, "tick": 0.01, "base": 0.74, "fx": 1.27, "sector": "Telecom", "region": "emea"},
    {"symbol": "VWRA.L", "name": "Vanguard FTSE All-World ETF", "exchange": "LSE", "country": "GB", "currency": "USD", "type": "etf", "lot": 1, "tick": 0.01, "base": 128, "fx": 1.0, "sector": "ETF", "region": "emea"},
    # --- Commodities (moomoo/IBKR futures-adjacent) ---
    {"symbol": "XAU", "name": "Gold (spot)", "exchange": "COMEX", "country": "US", "currency": "USD", "type": "commodity", "lot": 0.01, "tick": 0.1, "base": 2400, "fx": 1.0, "sector": "Commodity", "region": "americas"},
    {"symbol": "CL", "name": "WTI Crude Oil", "exchange": "NYMEX", "country": "US", "currency": "USD", "type": "commodity", "lot": 10, "tick": 0.01, "base": 81.5, "fx": 1.0, "sector": "Commodity", "region": "americas"},
    {"symbol": "NG", "name": "Natural Gas", "exchange": "NYMEX", "country": "US", "currency": "USD", "type": "commodity", "lot": 10, "tick": 0.001, "base": 2.65, "fx": 1.0, "sector": "Commodity", "region": "americas"},
    {"symbol": "BTC-USD", "name": "Bitcoin", "exchange": "Crypto", "country": "US", "currency": "USD", "type": "crypto", "lot": 0.0001, "tick": 1, "base": 67000, "fx": 1.0, "sector": "Crypto", "region": "americas"},
    {"symbol": "ETH-USD", "name": "Ethereum", "exchange": "Crypto", "country": "US", "currency": "USD", "type": "crypto", "lot": 0.001, "tick": 0.1, "base": 2480, "fx": 1.0, "sector": "Crypto", "region": "americas"},
    # --- FX pairs (IBKR forex) ---
    {"symbol": "EURUSD", "name": "Euro / US Dollar", "exchange": "FX", "country": "US", "currency": "USD", "type": "forex", "lot": 1000, "tick": 0.0001, "base": 1.08, "fx": 1.0, "sector": "FX", "region": "emea"},
    {"symbol": "USDINR", "name": "US Dollar / Indian Rupee", "exchange": "FX", "country": "IN", "currency": "USD", "type": "forex", "lot": 1000, "tick": 0.0001, "base": 83.3, "fx": 1.0, "sector": "FX", "region": "apac"},
    {"symbol": "GBPUSD", "name": "British Pound / US Dollar", "exchange": "FX", "country": "GB", "currency": "USD", "type": "forex", "lot": 1000, "tick": 0.0001, "base": 1.27, "fx": 1.0, "sector": "FX", "region": "emea"},
    {"symbol": "USDJPY", "name": "US Dollar / Japanese Yen", "exchange": "FX", "country": "JP", "currency": "USD", "type": "forex", "lot": 1000, "tick": 0.001, "base": 149.2, "fx": 1.0, "sector": "FX", "region": "apac"},
    {"symbol": "AUDUSD", "name": "Australian Dollar / US Dollar", "exchange": "FX", "country": "AU", "currency": "USD", "type": "forex", "lot": 1000, "tick": 0.0001, "base": 0.652, "fx": 1.0, "sector": "FX", "region": "apac"},
    {"symbol": "USDSGD", "name": "US Dollar / Singapore Dollar", "exchange": "FX", "country": "SG", "currency": "USD", "type": "forex", "lot": 1000, "tick": 0.0001, "base": 1.351, "fx": 1.0, "sector": "FX", "region": "apac"},
]

_BY_SYMBOL: Dict[str, Dict[str, Any]] = {i["symbol"]: i for i in _INSTRUMENTS}


def all_instruments() -> List[Dict[str, Any]]:
    """Return every instrument with deterministic fake fundamentals appended."""
    return [fundamentals(i) for i in _INSTRUMENTS]


def instrument(symbol: str) -> Dict[str, Any]:
    """Return the instrument row for a symbol (raises KeyError if unknown)."""
    return fundamentals(_BY_SYMBOL[symbol])


def has(symbol: str) -> bool:
    return symbol in _BY_SYMBOL


# Purpose: Attach deterministic synthetic fundamentals (P/E, growth, yield, beta, RSI, vol)
# so the screener and option/futures surfaces have realistic-looking metrics offline.
def fundamentals(inst: Dict[str, Any]) -> Dict[str, Any]:
    h = hash32(inst["symbol"])
    base_mc = max(1.0, (h % 900) / 10.0 + inst["base"] * 0.35)  # billions USD-ish
    return {
        **inst,
        "pe": round(9 + (h % 40), 1),
        "epsGrowth": round(2 + (h % 25), 1),
        "dividendYield": round((h % 7) * 0.4, 2),
        "beta": round(0.5 + (h % 150) / 100.0, 2),
        "marketCap": round(base_mc, 2),
        "volume": int(1_000_000 + (h % 9_000_000)),
        "shortable": inst["type"] in ("stock", "etf") and (h % 5) != 0,
        "borrowFee": round(((h % 12) + 0.5) / 10.0, 2) if (h % 5) != 0 else 0.0,
        "rsi": 20 + (h % 55),  # 20..74
    }


def markets() -> List[Dict[str, Any]]:
    """Roll up the universe by country/exchange for the multi-market home screen."""
    by: Dict[str, Dict[str, Any]] = {}
    for i in _INSTRUMENTS:
        country = i["country"]
        bucket = by.setdefault(country, {"country": country, "currencies": [], "symbols": 0, "exchanges": []})
        if i["currency"] not in bucket["currencies"]:
            bucket["currencies"].append(i["currency"])
        if i["exchange"] not in bucket["exchanges"]:
            bucket["exchanges"].append(i["exchange"])
        bucket["symbols"] += 1
    return sorted(by.values(), key=lambda m: -m["symbols"])