"""
TradeWorld API routes — paper trading, portfolio, advisor card, and countries.

Port of the TradeWorld scaffold endpoints (C:\\AI-Trading-App\\apps\\api)
into the FastAPI platform under /api/v1/tradeworld/*. All orders and quotes
are SIMULATED and education-only — no real-money execution.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/tradeworld.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import time
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from src.tradeworld import engine as tw
from src.tradeworld import advisor as tw_advisor
from src.globalization import registry as reg

router = APIRouter(prefix="/tradeworld", tags=["tradeworld"])


# Purpose: Define the model `OrderRequest` and its public responsibility: validated paper-order input.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class OrderRequest(BaseModel):
    symbol: str
    side: str = "buy"
    qty: float
    type: str = "market"
    limitPrice: Optional[float] = None


# Purpose: Define the model `AdvisorRequest` and its public responsibility: advisor card input with guardrail hook.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AdvisorRequest(BaseModel):
    symbol: str = "AAPL"
    question: Optional[str] = None
    style: str = "balanced"


# Purpose: Define the function `health` and its public responsibility: liveness probe for the paper surface.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/health")
async def health():
    return {"ok": True, "service": "ai-trading-tradeworld", "paper": True, "ts": int(time.time() * 1000)}


# Purpose: Define the function `list_countries` and its public responsibility: all 196 regimes with flag emoji.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/countries")
async def list_countries():
    return reg.all()


# Purpose: Define the function `list_instruments` and its public responsibility: the demo tradable universe.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/instruments")
async def list_instruments():
    return [
        {k: i[k] for k in ("symbol", "name", "exchange", "currency", "type", "lot", "tick", "base")}
        for i in tw.INSTRUMENTS
    ]


# Purpose: Define the function `get_quote` and its public responsibility: deterministic simulated quote.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/quote/{symbol}")
async def get_quote(symbol: str):
    try:
        return tw.quote(symbol)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown instrument: {symbol}")


# Purpose: Define the function `get_portfolio` and its public responsibility: paper positions + P&L.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/portfolio")
async def get_portfolio():
    return tw.portfolio()


# Purpose: Define the function `post_order` and its public responsibility: validate + fill a paper order.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/orders")
async def post_order(req: OrderRequest):
    res = tw.place_order(
        symbol=req.symbol,
        side=req.side if req.side in ("sell", "buy") else "buy",
        qty=req.qty,
        order_type=req.type if req.type in ("limit", "market") else "market",
        limit_price=req.limitPrice,
    )
    return {**res, "ok": res["status"] == "filled"}


# Purpose: Define the function `post_advisor` and its public responsibility: advisor card or injection refusal.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/advisor")
async def post_advisor(req: AdvisorRequest):
    return tw_advisor.build_advisor_card(symbol=req.symbol, question=req.question, style=req.style)