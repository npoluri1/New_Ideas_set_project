"""
Account services: profile, KYC, funds and FX conversion (IBKR/Kite style).
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/account.py
# Purpose: Model the paper account: KYC level/status, fund balances per currency and the
# currency-conversion APIs the multi-market apps (moomoo/IBKR) show for global investing.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

from typing import Any, Dict, List

from src.broker import engine
from src.broker.engine import BROKER

# FX reference table: base currency = USD, cross-derived from universe fx weights.
_FX_TABLE = {"USD": 1.0, "SGD": 0.74, "INR": 0.012, "HKD": 0.128, "JPY": 0.0067, "AUD": 0.65, "EUR": 1.08, "GBP": 1.27}


def profile() -> Dict[str, Any]:
    """Account profile + KYC status (paper identity only, no PII)."""
    return {
        "accountId": BROKER.account_id,
        "type": "CASH_PLUS",          # moomoo/IBKR-style
        "baseCurrency": "USD",
        "kyc": {"level": "FULL", "status": "APPROVED", "papDocumented": True},
        "countryOfResidence": "SG",
        "regions": ["US", "SG", "IN", "HK", "JP", "EU"],
        "permissions": ["stocks", "etf", "options", "futures", "fx", "crypto"],
    }


def funds() -> Dict[str, Any]:
    """Cash balances per currency with USD-equivalent total."""
    rows: List[Dict[str, Any]] = []
    total_usd = 0.0
    for cur, amt in BROKER.cash.items():
        usd_eq = amt * _fx(cur)
        total_usd += usd_eq
        rows.append({"currency": cur, "balance": round(amt, 2), "usdEquivalent": round(usd_eq, 2), "fx": _fx(cur)})
    return {"balances": rows, "totalUsd": round(total_usd, 2)}


def convert(amount: float, from_currency: str, to_currency: str) -> Dict[str, Any]:
    """
    Simulate a currency conversion: debits the source bucket, credits the destination.
    Fails (raises ValueError) when the source bucket lacks funds.
    """
    if amount <= 0:
        raise ValueError("amount must be positive")
    direct = from_currency in BROKER.cash and to_currency in _FX_TABLE
    if direct is False:
        raise ValueError("unsupported conversion pair")
    src = BROKER.cash.get(from_currency, 0.0)
    if src < amount:
        raise ValueError(f"insufficient {from_currency} balance {src:.2f}")
    rate = _fx(from_currency) / _fx(to_currency)
    credited = amount * rate
    BROKER.cash[from_currency] = round(src - amount, 2)
    BROKER.cash[to_currency] = round(BROKER.cash.get(to_currency, 0.0) + credited, 2)
    return {"from": from_currency, "to": to_currency, "amount": amount, "rate": round(rate, 4), "result": round(credited, 2), "balances": funds()}


def rates() -> Dict[str, Any]:
    """Expose the FX table (USD base) used by the currency converter screen."""
    return {"base": "USD", "rates": {cur: round(r, 4) for cur, r in sorted(_FX_TABLE.items())}}


def _fx(cur: str) -> float:
    return _FX_TABLE.get(cur, 1.0)