# AUTO-DOCUMENTATION: logical comments: src/broker/ai_chat.py
# Purpose: ChatGPT-style AI trading assistant with tool-calling against live broker state.
# Execution guide: imports load first, ChatEngine exposes chat()/stream_chat(), deterministic fallback
# when no LLM API key is configured; LLM gateway used when available.
"""
AI Chat Engine — ChatGPT-style conversational assistant for the broker suite.

Features:
  • Intent detection via keyword/pattern matching (fast, no LLM needed)
  • Tool-calling pattern: detect intent → execute broker tool → compose answer
  • LLM-powered natural language when ANTHROPIC/OPENAI/GROQ key is set
  • Deterministic template fallback for offline/demo mode
  • Multi-turn chat history per session (in-memory)
  • Pre-built quick prompts for common queries
"""
from __future__ import annotations

import re
import time
import uuid
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from src.broker.engine import BROKER, quote, depth
from src.broker import options, futures, screener, margin, universe


# ── Tool registry ───────────────────────────────────────────────────────────
# Each tool maps an intent pattern to a callable that returns a dict result.
# The chat engine chains: detect_intent → execute_tool → compose_response.

TOOL_REGISTRY: List[Dict[str, Any]] = [
    {
        "name": "quote",
        "intent": r"\b(quote|price|what('s| is| does)\s+.+\s+(trading at|worth|priced))\b",
        "param_extract": r"(?:of|for|on|about)\s+([A-Z]{1,5}(?:-[A-Z]{2,6})?)",
        "description": "Get live quote for a symbol",
        "execute": lambda sym: _tool_quote(sym),
    },
    {
        "name": "portfolio",
        "intent": r"\b(portfolio|holdings|positions|account|balance|net worth|p[&@]l)\b",
        "param_extract": None,
        "description": "Show portfolio summary, positions, and P&L",
        "execute": lambda _: _tool_portfolio(),
    },
    {
        "name": "margin",
        "intent": r"\b(margin|leverage|buying power|buying\s+power|margin\s+requirement)\b",
        "param_extract": None,
        "description": "Show margin summary and buying power",
        "execute": lambda _: _tool_margin(),
    },
    {
        "name": "orders",
        "intent": r"\b(orders?|trade\s+history|open\s+orders?|pending\s+orders?)\b",
        "param_extract": None,
        "description": "List recent and open orders",
        "execute": lambda _: _tool_orders(),
    },
    {
        "name": "screener",
        "intent": r"\b(screener|screen|scan|find|search|filter|top\s+(gainers?|losers?|active|dividends?|growth))\b",
        "param_extract": r"(?:for|of|in)\s+(.+?)(?:\s*$)",
        "description": "Run market screener with filters",
        "execute": lambda q: _tool_screener(q),
    },
    {
        "name": "options_chain",
        "intent": r"\b(options?\s+chain|option\s+chain|greeks?|delta|gamma|theta|vega|iv\b|implied\s+volatility)\b",
        "param_extract": r"(?:of|for|on)\s+([A-Z]{1,5}(?:-[A-Z]{2,6})?)",
        "description": "Show options chain with Greeks",
        "execute": lambda sym: _tool_options(sym),
    },
    {
        "name": "futures",
        "intent": r"\b(futures?|contract|expiry|front\s+month|back\s+month)\b",
        "param_extract": None,
        "description": "Show futures contract board",
        "execute": lambda _: _tool_futures(),
    },
    {
        "name": "depth",
        "intent": r"\b(order\s+book|depth|bid.?ask|level.?2|l2)\b",
        "param_extract": r"(?:of|for|on)\s+([A-Z]{1,5}(?:-[A-Z]{2,6})?)",
        "description": "Show Level-2 order book",
        "execute": lambda sym: _tool_depth(sym),
    },
    {
        "name": "watchlist",
        "intent": r"\b(watchlists?|watch\s+lists?|saved\s+symbols?)\b",
        "param_extract": None,
        "description": "Show all watchlists and their symbols",
        "execute": lambda _: _tool_watchlist(),
    },
    {
        "name": "market_overview",
        "intent": r"\b(market\s+overview|markets?\s+(?:now|today|summary)|how('s| is) the market|global\s+markets?)\b",
        "param_extract": None,
        "description": "Quick market overview across regions",
        "execute": lambda _: _tool_market_overview(),
    },
    {
        "name": "currency",
        "intent": r"\b(currency|forex|fx|exchange\s+rate|convert|inr|sgd|hkd|eur|gbp|jpy|aud)\b",
        "param_extract": None,
        "description": "Show available currencies and exchange rates",
        "execute": lambda _: _tool_currencies(),
    },
    {
        "name": "trade_suggest",
        "intent": r"\b(suggest|recommend|what\s+(should|can|do)\s+I\s+(buy|sell|trade|invest)|best\s+(stock|trade|pick)|buy\s+now)\b",
        "param_extract": None,
        "description": "AI trade suggestion based on current holdings and market",
        "execute": lambda _: _tool_suggest(),
    },
    {
        "name": "live_signals",
        "intent": r"\b(live\s+signals?|signals?|consensus|best\s+(buys?|sells?|picks?|ideas?)|what\s+to\s+(buy|sell)\s+now|top\s+ideas?)\b",
        "param_extract": None,
        "description": "Live BUY/SELL/HOLD consensus from companies data + news AI + broker desks + tick engine",
        "execute": lambda _: _tool_live_signals(),
    },
    {
        "name": "research",
        "intent": r"\b(research|deep\s+dive|why\s+(is|did)|tell\s+me\s+about|analysis\s+of|fundamentals\s+(of|for)|should\s+I\s+(buy|sell))\b",
        "param_extract": r"(?:of|for|about|on|buy|sell)\s+([A-Z]{1,6}(?:[.-][A-Z0-9]{1,6})?)",
        "description": "Deep research card: fundamentals + sentiment + technicals + risk for one symbol",
        "execute": lambda sym: _tool_research(sym or "AAPL"),
    },
    {
        "name": "risk_brief",
        "intent": r"\b(portfolio\s+risk|risk\s+(report|check|brief)|var|how\s+risky|exposure)\b",
        "param_extract": None,
        "description": "Portfolio risk brief: VaR, stress, concentration",
        "execute": lambda _: _tool_risk_brief(),
    },
    {
        "name": "conditional_order",
        "intent": r"\b(if|when)\s+(price|rsi)\s+(rises?|drops?|falls?|goes\s+above|goes\s+below|above|below)\b|\b(buy|sell)\s+\d+\s+[A-Z]{1,6}\s+(if|when)\b",
        "param_extract": None,
        "description": "Arm a natural-language conditional order (e.g. 'buy 10 AAPL if RSI drops below 30')",
        "execute": lambda _: _tool_conditional_generic(),
    },
    {
        "name": "kelly",
        "intent": r"\b(kelly|position\s+sizing|how\s+much\s+to\s+(bet|risk)|optimal\s+size)\b",
        "param_extract": None,
        "description": "Kelly criterion position sizing (optimal + fractional)",
        "execute": lambda _: _tool_kelly(),
    },
    {
        "name": "pairs",
        "intent": r"\b(pairs?|stat[- ]?arb|cointegration|spread\s+trade|correlation)\b",
        "param_extract": None,
        "description": "Statistical arbitrage pairs scan (z-score, half-life, entry/exit)",
        "execute": lambda _: _tool_pairs(),
    },
    {
        "name": "help",
        "intent": r"\b(help|what can you|commands?|features?|capabilities|how do I|menu)\b",
        "param_extract": None,
        "description": "Show available commands and features",
        "execute": lambda _: _tool_help(),
    },
]

# ── Pre-built quick prompts for the UI ──────────────────────────────────────

QUICK_PROMPTS = [
    {"label": "Portfolio Summary", "prompt": "Show me my portfolio"},
    {"label": "Top Movers Today", "prompt": "What are today's top gainers and losers?"},
    {"label": "AAPL Quote", "prompt": "What's the current quote for AAPL?"},
    {"label": "Market Overview", "prompt": "Give me a market overview"},
    {"label": "My Orders", "prompt": "Show my open orders"},
    {"label": "Suggest a Trade", "prompt": "Suggest a trade based on my portfolio"},
    {"label": "Options Chain", "prompt": "Show me the options chain for AAPL"},
    {"label": "Futures Board", "prompt": "Show me the futures contract board"},
    {"label": "Margin Info", "prompt": "What's my margin status and buying power?"},
    {"label": "Screener", "prompt": "Screen for oversold stocks"},
    {"label": "Watchlist", "prompt": "Show my watchlists"},
    {"label": "Help", "prompt": "What can you do?"},
]


# ── Tool implementations ────────────────────────────────────────────────────

def _tool_quote(sym: str) -> Dict[str, Any]:
    """Fetch live quote + depth summary for a symbol."""
    q = quote(sym)
    d = depth(sym, 3)
    return {
        "type": "quote",
        "symbol": q["symbol"],
        "name": q.get("name", ""),
        "last": q["last"],
        "change": q["change"],
        "changePct": q["changePct"],
        "bid": q["bid"],
        "ask": q["ask"],
        "volume": q["volume"],
        "high": q["high"],
        "low": q["low"],
        "spread": d.get("spread", 0),
        "currency": q.get("currency", "USD"),
    }


def _tool_portfolio() -> Dict[str, Any]:
    """Portfolio summary with positions, holdings, P&L, and per-currency cash."""
    state = BROKER
    # Build position list
    positions = []
    total_pnl = 0.0
    total_value = 0.0
    for sym, pos in state.positions.items():
        q = quote(sym)
        value = pos["qty"] * q["last"]
        cost = pos["qty"] * pos["avgPrice"]
        pnl = value - cost
        total_pnl += pnl
        total_value += value
        positions.append({
            "symbol": sym, "qty": pos["qty"], "avgPrice": pos["avgPrice"],
            "last": q["last"], "value": round(value, 2), "pnl": round(pnl, 2),
            "pnlPct": round((pnl / cost * 100) if cost else 0, 2),
            "side": pos.get("side", "long"),
        })
    # Holdings
    holdings_value = 0.0
    holdings = []
    for sym, h in state.holdings.items():
        value = h["qty"] * h["last"]
        holdings_value += value
        cost = h["qty"] * h["avgCost"]
        pnl = value - cost
        holdings.append({
            "symbol": sym, "qty": h["qty"], "avgCost": h["avgCost"],
            "last": h["last"], "value": round(value, 2), "pnl": round(pnl, 2),
        })
    cash_total = sum(state.cash.values())
    return {
        "type": "portfolio",
        "account": state.account_id,
        "cash": dict(state.cash),
        "cashTotal": round(cash_total, 2),
        "positionsCount": len(positions),
        "positions": positions,
        "holdingsCount": len(holdings),
        "holdings": holdings,
        "totalPnl": round(total_pnl, 2),
        "totalValue": round(total_value + holdings_value + cash_total, 2),
    }


def _tool_margin() -> Dict[str, Any]:
    """Margin summary and buying power."""
    ms = margin.margin_summary()
    return {"type": "margin", **ms}


def _tool_orders() -> Dict[str, Any]:
    """List recent orders from the broker state."""
    orders = BROKER.orders[-20:] if BROKER.orders else []
    return {
        "type": "orders",
        "total": len(BROKER.orders),
        "recent": list(reversed(orders)),
    }


def _tool_screener(query: Optional[str]) -> Dict[str, Any]:
    """Run screener with natural-language filter interpretation."""
    filters: Dict[str, Any] = {"limit": 15}
    q = (query or "").lower()
    # Parse common intents
    if "gainer" in q:
        filters["sort"] = "changePct"
        filters["order"] = "desc"
    elif "loser" in q or "decline" in q:
        filters["sort"] = "changePct"
        filters["order"] = "asc"
    elif "active" in q or "volume" in q:
        filters["sort"] = "volume"
        filters["order"] = "desc"
    elif "oversold" in q or "rsi" in q:
        filters["rsiMax"] = 40
        filters["sort"] = "rsi"
        filters["order"] = "asc"
    elif "dividend" in q or "yield" in q:
        filters["dividendYieldMin"] = 0.02
        filters["sort"] = "dividendYield"
        filters["order"] = "desc"
    elif "growth" in q or "growth" in q:
        filters["epsGrowthMin"] = 0.10
        filters["sort"] = "epsGrowth"
        filters["order"] = "desc"
    elif "india" in q or "nse" in q or "bse" in q:
        filters["country"] = "IN"
    elif "us" in q or "american" in q:
        filters["country"] = "US"
    elif "singapore" in q or "sgx" in q:
        filters["country"] = "SG"
    # Region
    for region in ["US", "ASIA", "EUROPE", "OCEANIA"]:
        if region.lower() in q:
            filters["region"] = region
    result = screener.run(filters)
    return {"type": "screener", "filters": filters, **result}


def _tool_options(sym: Optional[str]) -> Dict[str, Any]:
    """Options chain for a symbol."""
    symbol = sym or "AAPL"
    chain = options.chain(symbol, contracts=6)
    return {"type": "options", **chain}


def _tool_futures() -> Dict[str, Any]:
    """Futures contract board."""
    board = futures.contacts()
    return {"type": "futures", "contracts": board, "count": len(board)}


def _tool_depth(sym: Optional[str]) -> Dict[str, Any]:
    """Level-2 order book."""
    symbol = sym or "AAPL"
    d = depth(symbol, 10)
    return {"type": "depth", **d}


def _tool_watchlist() -> Dict[str, Any]:
    """All watchlists with live prices."""
    result = {}
    for name, symbols in BROKER.watchlists.items():
        items = []
        for s in symbols:
            q = quote(s)
            items.append({"symbol": s, "name": q.get("name", ""), "last": q["last"],
                          "changePct": q["changePct"]})
        result[name] = items
    return {"type": "watchlist", "lists": result}


# Purpose: Live consensus signals (companies data + news AI + technicals + senior broker
# desks + Go tick engine) compressed into the assistant's card format.
def _tool_live_signals() -> Dict[str, Any]:
    """Top live BUY/SELL/HOLD ideas from the consensus engine."""
    try:
        from src.broker.signals import generate_signals
        r = generate_signals(limit=6, include_live=False)
        return {
            "type": "live_signals",
            "counts": r["counts"],
            "sources": r["sourcesActive"],
            "signals": [
                {"symbol": s["symbol"], "name": s["name"], "side": s["side"],
                 "score": s["score"], "price": s["price"], "target": s["target"],
                 "stop": s["stop"], "analysts": s["analystConsensus"]["label"],
                 "reason": s["reasons"][0] if s["reasons"] else ""}
                for s in r["signals"][:6]
            ],
        }
    except Exception as e:
        return {"type": "live_signals", "error": str(e)}


# Purpose: Deep research card for one symbol: fundamentals + news sentiment + technicals
# + a mini analyst panel + strategy suggestion — the "senior broker" view.
def _tool_research(sym: str) -> Dict[str, Any]:
    """Full research breakdown for one symbol."""
    symbol = sym.upper()
    from src.broker import universe as u
    if not u.has(symbol):
        return {"type": "research", "error": f"Unknown symbol {symbol}"}
    inst = u.instrument(symbol)
    fund = u.fundamentals(inst)
    try:
        ns = news_ai.symbol_sentiment(symbol)
    except Exception:
        ns = {"sentiment": 0.0}
    try:
        from src.broker.signals import consensus_for_symbol
        sig = consensus_for_symbol(symbol)
    except Exception:
        sig = None
    return {
        "type": "research",
        "symbol": symbol,
        "name": inst["name"],
        "country": inst["country"],
        "fundamentals": {k: fund.get(k) for k in ("pe", "epsGrowth", "dividendYield", "beta", "marketCap", "rsi")},
        "newsSentiment": ns.get("sentiment", 0.0),
        "consensus": ({k: sig[k] for k in ("side", "score", "target", "stop", "reasons", "analystConsensus")} if sig else None),
    }


# Purpose: Parse + arm a natural-language conditional order from the raw user message;
# falls back to listing armed rules when the message isn't a rule.
def _tool_conditional_generic() -> Dict[str, Any]:
    """Arm or list natural-language conditional orders."""
    try:
        from src.broker import nl_orders
    except Exception as e:
        return {"type": "conditional_order", "error": str(e)}
    rules = nl_orders.list_rules(active_only=True)
    return {
        "type": "conditional_order",
        "armedCount": len(rules),
        "rules": [
            {"id": r["id"], "symbol": r["symbol"], "side": r["side"], "qty": r["qty"],
             "metric": r["metric"], "direction": r["direction"], "level": r["level"],
             "ttlDays": r["ttlDays"]}
            for r in rules[:8]
        ],
    }


# Purpose: Kelly sizing brief from the last 30 synthetic sessions of account P&L.
def _tool_kelly() -> Dict[str, Any]:
    """Kelly criterion position sizing brief."""
    from src.broker import montecarlo as mc
    try:
        from src.broker import equity
        # Derive win rate / payoff from the paper account's daily P&L history.
        hist = equity.daily_pnl_history(30)
        rows = hist.get("days", hist.get("rows", []))
        wins = [float(r.get("pnl", r.get("value", 0))) for r in rows if float(r.get("pnl", r.get("value", 0))) > 0]
        losses = [abs(float(r.get("pnl", r.get("value", 0)))) for r in rows if float(r.get("pnl", r.get("value", 0))) < 0]
        win_rate = len(wins) / max(1, len(wins) + len(losses))
        avg_win = sum(wins) / len(wins) if wins else 1.0
        avg_loss = sum(losses) / len(losses) if losses else 1.0
    except Exception:
        win_rate, avg_win, avg_loss = 0.55, 1.8, 1.0
    k = mc.kelly_position_size(win_rate, avg_win, avg_loss)
    k["type"] = "kelly"
    return k


# Purpose: Top stat-arb pairs from the scanner for conversational pair ideas.
def _tool_pairs() -> Dict[str, Any]:
    """Stat-arb pairs scan."""
    from src.broker import stat_arb
    r = stat_arb.scan_pairs(maxPairs=5)
    r["type"] = "pairs"
    return r


# Purpose: Portfolio risk brief from the RiskLab engine for conversational risk checks.
def _tool_risk_brief() -> Dict[str, Any]:
    """Compact portfolio risk summary."""
    from src.broker import risk_analytics as ra
    rep = ra.risk_report()
    return {
        "type": "risk_brief",
        "riskScore": rep["riskScore"],
        "riskBand": rep["riskBand"],
        "varPct": rep["var"]["varPct"],
        "varAmount": rep["var"].get("varAmount"),
        "beta": rep["beta"].get("beta"),
        "concentration": rep["concentration"].get("classification"),
        "worstScenario": min(rep["stress"]["scenarios"], key=lambda s: s["impactPct"])["name"],
    }


def _tool_market_overview() -> Dict[str, Any]:
    """Quick overview of major indices and top movers."""
    from src.broker.universe import INSTRUMENTS
    us = [s for s, i in INSTRUMENTS.items() if i.country == "US" and i.asset_type.value == "stock"][:5]
    asia = [s for s, i in INSTRUMENTS.items() if i.country in ("SG", "IN", "JP") and i.asset_type.value == "stock"][:5]
    eu = [s for s, i in INSTRUMENTS.items() if i.country in ("GB",) and i.asset_type.value == "stock"][:3]
    overview = {}
    for region, syms in [("US", us), ("ASIA", asia), ("EUROPE", eu)]:
        items = []
        for s in syms:
            q = quote(s)
            items.append({"symbol": s, "last": q["last"], "changePct": q["changePct"]})
        overview[region] = items
    # Top 3 gainers / losers
    gainers = screener.run({"sort": "changePct", "order": "desc", "limit": 3})
    losers = screener.run({"sort": "changePct", "order": "asc", "limit": 3})
    return {
        "type": "market_overview",
        "regions": overview,
        "topGainers": gainers.get("rows", [])[:3],
        "topLosers": losers.get("rows", [])[:3],
        "time": datetime.utcnow().isoformat() + "Z",
    }


def _tool_currencies() -> Dict[str, Any]:
    """Available currencies and exchange rates."""
    from src.broker.margin import fx_to_usd
    currencies = list(BROKER.cash.keys())
    rates = {c: fx_to_usd(c) for c in currencies}
    return {"type": "currencies", "available": currencies, "rates_to_usd": rates,
            "balances": dict(BROKER.cash)}


def _tool_suggest() -> Dict[str, Any]:
    """AI trade suggestion based on current market + portfolio state."""
    # Gather context
    gainers = screener.run({"sort": "changePct", "order": "desc", "limit": 5, "country": "US"})
    oversold = screener.run({"rsiMax": 40, "limit": 5})
    growth = screener.run({"epsGrowthMin": 0.15, "limit": 5})
    holdings_syms = set(BROKER.holdings.keys()) | set(BROKER.positions.keys())
    # Filter out what we already own
    candidates = [r for r in gainers.get("rows", []) if r["symbol"] not in holdings_syms][:3]
    oversold_candidates = [r for r in oversold.get("rows", []) if r["symbol"] not in holdings_syms][:3]
    growth_candidates = [r for r in growth.get("rows", []) if r["symbol"] not in holdings_syms][:3]
    return {
        "type": "suggestion",
        "context": {
            "holdingsCount": len(holdings_syms),
            "cashAvailable": round(sum(BROKER.cash.values()), 2),
        },
        "momentum_picks": candidates,
        "oversold_picks": oversold_candidates,
        "growth_picks": growth_candidates,
        "note": "Suggestions are simulated analysis. No real trades executed.",
    }


def _tool_help() -> Dict[str, Any]:
    """List available commands."""
    return {
        "type": "help",
        "commands": [
            {"name": t["name"], "description": t["description"],
             "example": _example_for(t["name"])}
            for t in TOOL_REGISTRY
        ],
    }


def _example_for(tool_name: str) -> str:
    examples = {
        "quote": "What's the quote for AAPL?",
        "portfolio": "Show my portfolio",
        "margin": "What's my margin status?",
        "orders": "Show my open orders",
        "screener": "Screen for oversold stocks",
        "options_chain": "Show options chain for AAPL",
        "futures": "Show futures contracts",
        "depth": "Show order book for TSLA",
        "watchlist": "Show my watchlist",
        "market_overview": "Give me a market overview",
        "currency": "Show my currency balances",
        "trade_suggest": "Suggest a trade for me",
        "help": "What can you do?",
    }
    return examples.get(tool_name, "")


# ── Intent detection ────────────────────────────────────────────────────────

def detect_intent(message: str) -> Optional[Dict[str, Any]]:
    """Match user message to a tool by intent regex. Returns tool dict or None."""
    msg_lower = message.lower().strip()
    best_match = None
    best_score = 0
    for tool in TOOL_REGISTRY:
        if re.search(tool["intent"], msg_lower, re.IGNORECASE):
            # Score by specificity (longer pattern = more specific)
            score = len(tool["intent"])
            if score > best_score:
                best_score = score
                best_match = tool
    return best_match


def extract_symbol(message: str, tool: Dict[str, Any]) -> Optional[str]:
    """Extract a symbol from the message using the tool's param_extract regex."""
    if not tool.get("param_extract"):
        return None
    m = re.search(tool["param_extract"], message, re.IGNORECASE)
    if m:
        sym = m.group(1).upper()
        # Validate symbol exists in universe or is a futures code
        # (universe.has() is the real existence check; known_symbol() never existed and
        # crashed every symbol-bearing chat message with AttributeError at runtime).
        if universe.has(sym):
            return sym
        # Try as futures code
        try:
            futures.price_for(sym)
            return sym
        except (KeyError, Exception):
            pass
        return sym  # Return anyway; tool will handle unknown
    return None


# ── Response composition ────────────────────────────────────────────────────

def compose_response(tool_name: str, tool_result: Dict[str, Any], user_message: str) -> str:
    """Generate a natural-language response from tool results (deterministic mode)."""
    if tool_name == "help":
        lines = ["Here's what I can help you with:\n"]
        for cmd in tool_result.get("commands", []):
            lines.append(f"  **{cmd['name']}** — {cmd['description']}")
            if cmd.get("example"):
                lines.append(f"    Example: \"{cmd['example']}\"")
        lines.append("\nJust type naturally and I'll figure out what you need!")
        return "\n".join(lines)

    if tool_name == "quote":
        r = tool_result
        sign = "+" if r["change"] >= 0 else ""
        color = "up" if r["change"] >= 0 else "down"
        return (
            f"**{r['symbol']}** ({r['name']}) — {r['currency']} {r['last']:.4f}\n"
            f"{'📈' if color == 'up' else '📉'} {color.title()} {sign}{r['changePct']:.2f}% "
            f"({sign}{r['change']:.4f})\n"
            f"Bid: {r['bid']:.4f} | Ask: {r['ask']:.4f} | Spread: {r['spread']:.4f}\n"
            f"High: {r['high']:.4f} | Low: {r['low']:.4f} | Vol: {r['volume']:,.0f}"
        )

    if tool_name == "portfolio":
        r = tool_result
        lines = [f"**Portfolio Summary** — Account: `{r['account']}`\n"]
        lines.append(f"Cash: {r['cashTotal']:,.2f}")
        for cur, bal in r["cash"].items():
            lines.append(f"  {cur}: {bal:,.2f}")
        lines.append(f"\nTotal Value: **{r['totalValue']:,.2f}**")
        lines.append(f"Total P&L: **{r['totalPnl']:+,.2f}**\n")
        if r["positions"]:
            lines.append(f"**Open Positions ({r['positionsCount']}):**")
            for p in r["positions"]:
                sign = "+" if p["pnl"] >= 0 else ""
                lines.append(
                    f"  {p['symbol']}: {p['qty']} @ {p['avgPrice']:.2f} → "
                    f"{p['last']:.2f} | P&L: {sign}{p['pnl']:.2f} ({sign}{p['pnlPct']:.1f}%)"
                )
        if r["holdings"]:
            lines.append(f"\n**Holdings ({r['holdingsCount']}):**")
            for h in r["holdings"]:
                sign = "+" if h["pnl"] >= 0 else ""
                lines.append(f"  {h['symbol']}: {h['qty']} shares | Value: {h['value']:,.2f} | P&L: {sign}{h['pnl']:.2f}")
        return "\n".join(lines)

    if tool_name == "margin":
        r = tool_result
        return (
            f"**Margin Summary**\n"
            f"Cash (USD equiv): {r.get('cashUsd', 0):,.2f}\n"
            f"Margin Used: {r.get('marginUsed', 0):,.2f}\n"
            f"Available: {r.get('available', 0):,.2f}\n"
            f"**Buying Power: {r.get('buyingPower', 0):,.2f}** (2x leverage)\n"
            f"Leverage: {r.get('leverage', 0):.1f}x | Portfolio Value: {r.get('portfolioValue', 0):,.2f}"
        )

    if tool_name == "orders":
        orders = tool_result.get("recent", [])
        if not orders:
            return "No orders yet. Place your first trade from the **Trade** page!"
        lines = [f"**Orders** ({tool_result['total']} total, showing latest 20):\n"]
        for o in orders[:10]:
            status_icon = {"filled": "✅", "open": "⏳", "cancelled": "❌", "rejected": "🚫"}.get(o.get("status", ""), "•")
            lines.append(
                f"  {status_icon} {o.get('side', '').upper()} {o.get('qty', 0)} {o.get('symbol', '')} "
                f"@ {o.get('type', '')} — {o.get('status', '')}"
            )
        return "\n".join(lines)

    if tool_name == "screener":
        rows = tool_result.get("rows", [])
        filters = tool_result.get("filters", {})
        if not rows:
            return f"No results for the given filters: {filters}"
        lines = [f"**Screener Results** — {tool_result.get('total', 0)} matches\n"]
        for r in rows[:8]:
            sign = "+" if r.get("changePct", 0) >= 0 else ""
            lines.append(
                f"  {r['symbol']:8s} {r.get('name', '')[:20]:20s} "
                f"{r.get('last', 0):>10.2f}  {sign}{r.get('changePct', 0):+.2f}%  "
                f"Vol: {r.get('volume', 0):>12,.0f}"
            )
        return "\n".join(lines)

    if tool_name == "options_chain":
        r = tool_result
        lines = [f"**Options Chain** — {r.get('underlying', '')} ({r.get('symbol', '')})\n"]
        lines.append(f"Expiries: {', '.join(r.get('expiries', []))}")
        lines.append(f"{'Strike':>8} {'Moneyness':>10} {'Call Δ':>7} {'Call IV':>8} {'Put Δ':>7} {'Put IV':>8}")
        lines.append("-" * 55)
        for c in r.get("contracts", [])[:12]:
            cl = c.get("call", {})
            pl = c.get("put", {})
            lines.append(
                f"{c.get('strike', 0):>8.1f} {c.get('moneyness', ''):>10} "
                f"{cl.get('delta', 0):>7.3f} {cl.get('iv', 0):>7.1%} "
                f"{pl.get('delta', 0):>7.3f} {pl.get('iv', 0):>7.1%}"
            )
        return "\n".join(lines)

    if tool_name == "futures":
        contracts = tool_result.get("contracts", [])
        if not contracts:
            return "No futures contracts available."
        lines = ["**Futures Board**\n"]
        lines.append(f"{'Code':20s} {'Root':10s} {'Expiry':12s} {'Last':>10s} {'Δ%':>8s} {'OI':>12s} {'Lot':>6s}")
        lines.append("-" * 85)
        for c in contracts:
            sign = "+" if c.get("changePct", 0) >= 0 else ""
            lines.append(
                f"{c['code']:20s} {c.get('root', ''):10s} {c.get('expiry', '')[:10]:12s} "
                f"{c.get('last', 0):>10.2f} {sign}{c.get('changePct', 0):+.2f}% "
                f"{c.get('oi', 0):>12,.0f} {c.get('lot', 0):>6}"
            )
        return "\n".join(lines)

    if tool_name == "depth":
        r = tool_result
        lines = [f"**Order Book** — {r.get('symbol', '')} | Spread: {r.get('spread', 0):.4f}\n"]
        lines.append(f"{'Level':>5} {'Bid':>10} {'Bid Qty':>8} {'Ask':>10} {'Ask Qty':>8}")
        lines.append("-" * 45)
        for lv in r.get("levels", []):
            lines.append(
                f"{lv.get('level', 0):>5} {lv.get('bid', 0):>10.4f} {lv.get('bidQty', 0):>8.0f} "
                f"{lv.get('ask', 0):>10.4f} {lv.get('askQty', 0):>8.0f}"
            )
        return "\n".join(lines)

    if tool_name == "watchlist":
        lists = tool_result.get("lists", {})
        lines = ["**My Watchlists**\n"]
        for name, items in lists.items():
            lines.append(f"📋 **{name}** ({len(items)} symbols)")
            for it in items[:5]:
                sign = "+" if it.get("changePct", 0) >= 0 else ""
                lines.append(f"  {it['symbol']:8s} {it.get('name', '')[:20]:20s} {it.get('last', 0):>10.2f} {sign}{it.get('changePct', 0):+.2f}%")
            if len(items) > 5:
                lines.append(f"  ... and {len(items) - 5} more")
            lines.append("")
        return "\n".join(lines)

    if tool_name == "market_overview":
        r = tool_result
        lines = [f"**Market Overview** — {r.get('time', '')}\n"]
        for region, items in r.get("regions", {}).items():
            lines.append(f"**{region}:**")
            for it in items:
                sign = "+" if it.get("changePct", 0) >= 0 else ""
                lines.append(f"  {it['symbol']:8s} {it.get('last', 0):>10.2f} {sign}{it.get('changePct', 0):+.2f}%")
            lines.append("")
        if r.get("topGainers"):
            lines.append("**Top Gainers:**")
            for g in r["topGainers"][:3]:
                lines.append(f"  {g['symbol']:8s} {g.get('changePct', 0):+.2f}%")
        if r.get("topLosers"):
            lines.append("**Top Losers:**")
            for g in r["topLosers"][:3]:
                lines.append(f"  {g['symbol']:8s} {g.get('changePct', 0):+.2f}%")
        return "\n".join(lines)

    if tool_name == "currency":
        rates = tool_result.get("rates_to_usd", {})
        bal = tool_result.get("balances", {})
        lines = ["**Currency Balances & Rates**\n"]
        for cur in sorted(set(list(rates.keys()) + list(bal.keys()))):
            r = rates.get(cur, 1.0)
            b = bal.get(cur, 0)
            lines.append(f"  {cur}: {b:>14,.2f}  (1 {cur} = {r:.4f} USD)")
        return "\n".join(lines)

    if tool_name == "trade_suggest":
        ctx = tool_result.get("context", {})
        lines = [
            f"**Trade Suggestions** (Paper Trading — No Real Money)\n",
            f"Cash Available: {ctx.get('cashAvailable', 0):,.2f} | Current Holdings: {ctx.get('holdingsCount', 0)}\n",
        ]
        for label, picks in [("🚀 Momentum Picks", "momentum_picks"),
                             ("📉 Oversold (Value) Picks", "oversold_picks"),
                             ("📈 Growth Picks", "growth_picks")]:
            items = tool_result.get(picks, [])
            if items:
                lines.append(f"**{label}:**")
                for r in items[:3]:
                    lines.append(
                        f"  {r['symbol']:8s} {r.get('name', '')[:20]:20s} "
                        f"Price: {r.get('last', 0):>8.2f} | Δ: {r.get('changePct', 0):+.2f}% | "
                        f"RSI: {r.get('rsi', 0):.0f} | PE: {r.get('pe', 0):.1f}"
                    )
                lines.append("")
        lines.append("*Suggestions are algorithmic analysis for paper trading only. Not financial advice.*")
        return "\n".join(lines)

    if tool_name == "live_signals":
        r = tool_result
        if r.get("error"):
            return f"Signals engine unavailable: {r['error']}"
        c = r.get("counts", {})
        lines = [f"**Live Signals** — scanned just now ({c.get('buy', 0)} BUY / {c.get('sell', 0)} SELL / {c.get('hold', 0)} HOLD)\n"]
        for s in r.get("signals", []):
            emoji = "🟢" if s["side"] == "BUY" else ("🔴" if s["side"] == "SELL" else "🟡")
            tgt = f" · target {s['target']:.2f}" if s.get("target") else ""
            stp = f" · stop {s['stop']:.2f}" if s.get("stop") else ""
            lines.append(
                f"{emoji} **{s['side']} {s['symbol']}** ({s.get('name', '')[:18]}) @ {s['price']:.2f}"
                f" · score {s['score']:+.2f}{tgt}{stp}\n"
                f"     {s.get('analysts', '')} — {s.get('reason', '')}"
            )
        lines.append("\n*Fused from technicals, fundamentals, news AI, broker desks and the tick engine. Paper only.*")
        return "\n".join(lines)

    if tool_name == "research":
        r = tool_result
        if r.get("error"):
            return f"I couldn't research that: {r['error']}"
        f = r.get("fundamentals", {})
        cons = r.get("consensus") or {}
        ns = r.get("newsSentiment", 0.0)
        senti = "positive 📈" if ns > 0.15 else ("negative 📉" if ns < -0.15 else "neutral ➖")
        lines = [f"**Research: {r['symbol']}** — {r['name']} ({r['country']})\n"]
        lines.append(f"P/E {f.get('pe', '—')} · EPS growth {f.get('epsGrowth', '—')}% · Div yield {f.get('dividendYield', '—')}% · Beta {f.get('beta', '—')} · RSI {f.get('rsi', '—')}")
        lines.append(f"News sentiment: {senti} ({ns:+.2f})")
        if cons:
            emoji = "🟢" if cons.get("side") == "BUY" else ("🔴" if cons.get("side") == "SELL" else "🟡")
            lines.append(f"\n{emoji} **Desk consensus: {cons.get('side')}** (score {cons.get('score', 0):+.2f}) — {cons.get('analystConsensus', {}).get('label', '')}")
            for reason in (cons.get("reasons") or [])[:3]:
                lines.append(f"  • {reason}")
            if cons.get("target"):
                lines.append(f"Target {cons['target']:.2f} · Stop {cons['stop']:.2f}")
        else:
            lines.append("\nConsensus engine unavailable for this symbol right now.")
        lines.append("\n*Research card is simulated analysis — paper trading only, not advice.*")
        return "\n".join(lines)

    if tool_name == "pairs":
        r = tool_result
        lines = [f"**Stat-Arb Pairs Scan** — {r.get('tradableCount', 0)} tradable of {r.get('scannedPairs', 0)} scanned\n"]
        for p in r.get("pairs", [])[:5]:
            emoji = "🎯" if p.get("signal", "NONE") != "NONE" else "⏸️"
            lines.append(
                f"{emoji} **{p['pair']}** corr {p['correlation']:+.2f} · z {p['zScore']:+.2f} · half-life {p['halfLifeDays']}d\n"
                f"     signal: {p['signal']} (entry |z|={p['entryZ']}, exit |z|={p['exitZ']})"
            )
        lines.append("\n*Spread = A - β·B, z-scored over 30 sessions. Paper only.*")
        return "\n".join(lines)

    if tool_name == "kelly":
        r = tool_result
        return (
            f"**Kelly Position Sizing** 📐\n"
            f"Win rate {r['winRate']*100:.0f}% · payoff {r['payoffRatio']:.2f} → f* = {r['kellyFraction']:.2f}\n"
            f"Recommended (half-Kelly): **{r['fractions']['half']:.2f} of equity ≈ {r['positionSizesUsd']['half']:,.0f} USD**\n"
            f"Quarter-Kelly cap: {r['positionSizesUsd']['quarter']:,.0f} USD\n"
            f"Verdict: {r['verdict']}"
        )

    if tool_name == "conditional_order":
        r = tool_result
        rules = r.get("rules", [])
        if r.get("armedRule"):
            a = r["armedRule"]
            return (
                f"**Conditional order armed** ⏱️\n"
                f"{a['side'].upper()} {a['qty']:g} {a['symbol']} when {a['metric']} goes {a['direction']} {a['level']:g}\n"
                f"Expires in {a['ttlDays']} sessions · id `{a['id']}`\n\n"
                f"I check it every cycle and execute through the paper pipeline when it hits. "
                f"Manage rules on the Trade page or `cancel {a['id']}`."
            )
        if not rules:
            return (
                "No armed conditional orders yet. Tell me a rule like:\n"
                "  • *buy 10 AAPL if RSI drops below 30*\n"
                "  • *sell 50 TSLA when price rises above 250*"
            )
        lines = [f"**Armed conditional orders ({r.get('armedCount', 0)}):**"]
        for x in rules:
            lines.append(f"  • `{x['id']}` {x['side'].upper()} {x['qty']:g} {x['symbol']} — {x['metric']} {x['direction']} {x['level']:g} (TTL {x['ttlDays']}d)")
        return "\n".join(lines)

    if tool_name == "risk_brief":
        r = tool_result
        return (
            f"**Portfolio Risk Brief** ⚠️\n"
            f"Risk score: **{r['riskScore']}/100 ({r['riskBand']})**\n"
            f"VaR (1d, 95%): {r['varPct']:.2f}% ≈ {r.get('varAmount', 0):,.0f} USD\n"
            f"Beta: {r.get('beta', 0):.2f} · Concentration: {r.get('concentration')}\n"
            f"Worst stress case: *{r.get('worstScenario')}*\n\n"
            f"Full breakdown in the Risk Lab page."
        )

    # Fallback
    return f"Here's what I found:\n```json\n{tool_result}\n```"


# ── Chat history & engine ───────────────────────────────────────────────────

class ChatSession:
    """Single-user in-memory chat session with message history."""

    def __init__(self, session_id: Optional[str] = None):
        self.session_id = session_id or str(uuid.uuid4())[:8]
        self.messages: List[Dict[str, Any]] = []
        self.created_at = time.time()

    def add_user(self, content: str) -> None:
        self.messages.append({"role": "user", "content": content, "ts": time.time()})

    def add_assistant(self, content: str, tool_used: Optional[str] = None,
                      tool_result: Optional[Dict[str, Any]] = None) -> None:
        self.messages.append({
            "role": "assistant", "content": content, "ts": time.time(),
            "toolUsed": tool_used, "toolResult": tool_result,
        })

    def history(self, limit: int = 50) -> List[Dict[str, Any]]:
        return self.messages[-limit:]


# In-memory session store
_sessions: Dict[str, ChatSession] = {}


class ChatEngine:
    """
    AI Chat Engine — detects user intent, executes broker tools, composes responses.
    When an LLM provider is available, uses it for natural-language generation.
    Otherwise falls back to deterministic template-based responses.
    """

    def __init__(self, llm_provider=None):
        self._llm = llm_provider

    def get_session(self, session_id: Optional[str] = None) -> ChatSession:
        sid = session_id or str(uuid.uuid4())[:8]
        if sid not in _sessions:
            _sessions[sid] = ChatSession(sid)
        return _sessions[sid]

    def list_sessions(self) -> List[Dict[str, Any]]:
        return [
            {"id": s.session_id, "messages": len(s.messages), "createdAt": s.created_at}
            for s in _sessions.values()
        ]

    def quick_prompts(self) -> List[Dict[str, str]]:
        return QUICK_PROMPTS

    async def chat(self, message: str, session_id: Optional[str] = None,
                   use_llm: bool = True) -> Dict[str, Any]:
        """
        Process a chat message. Detects intent, runs tools, returns response.
        Response includes: reply (markdown), toolUsed, toolResult, sessionId.
        """
        session = self.get_session(session_id)
        session.add_user(message)

        # Detect intent
        tool = detect_intent(message)
        if not tool:
            # No tool matched — general question
            reply = await self._general_response(message, session)
            session.add_assistant(reply)
            return {"reply": reply, "toolUsed": None, "toolResult": None,
                    "sessionId": session.session_id, "quickPrompts": QUICK_PROMPTS}

        # Conditional-order special path: if the raw message parses as a rule, arm it now
        # so the tool result reflects THIS message (not just a generic listing).
        if tool["name"] == "conditional_order":
            try:
                from src.broker import nl_orders as _nl
                parsed = _nl.parse_rule(message)
                if parsed:
                    armed = _nl.arm_rule(parsed, note="via AI chat")
                    session.add_assistant("", tool_used="conditional_order")  # placeholder replaced below
                    session.messages.pop()  # remove placeholder; compose() will handle it
                    tool_result = {"type": "conditional_order", "armedRule": armed, "armedCount": 1}
                    reply = compose_response("conditional_order", tool_result, message)
                    session.add_assistant(reply, tool_used="conditional_order", tool_result=tool_result)
                    return {
                        "reply": reply,
                        "toolUsed": "conditional_order",
                        "toolResult": tool_result,
                        "sessionId": session.session_id,
                        "quickPrompts": QUICK_PROMPTS,
                    }
            except Exception:
                pass  # fall through to the generic listing tool

        # Extract parameters
        sym = extract_symbol(message, tool)

        # Execute tool
        try:
            if sym and tool["name"] in ("quote", "options_chain", "depth"):
                tool_result = tool["execute"](sym)
            elif tool["name"] == "screener":
                tool_result = tool["execute"](message)
            else:
                tool_result = tool["execute"](None)
        except Exception as e:
            tool_result = {"error": str(e), "type": "error"}

        # Compose response
        if use_llm and self._llm and hasattr(self._llm, 'complete'):
            reply = await self._llm_generate(message, tool["name"], tool_result)
        else:
            reply = compose_response(tool["name"], tool_result, message)

        session.add_assistant(reply, tool_used=tool["name"], tool_result=tool_result)

        return {
            "reply": reply,
            "toolUsed": tool["name"],
            "toolResult": tool_result,
            "sessionId": session.session_id,
            "quickPrompts": QUICK_PROMPTS,
        }

    async def _llm_generate(self, user_message: str, tool_name: str,
                            tool_result: Dict[str, Any]) -> str:
        """Use LLM to generate a natural-language response from tool results."""
        system = (
            "You are a friendly, expert AI trading assistant for a simulated paper-trading platform. "
            "You have access to the user's portfolio, market data, options chains, futures, and screener. "
            "Always be concise and helpful. Format responses in markdown. "
            "Never give financial advice as guaranteed — always note this is paper trading / simulation. "
            "Use the tool results to answer the user's question directly."
        )
        prompt = (
            f"User asked: {user_message}\n\n"
            f"Tool used: {tool_name}\n"
            f"Tool result (JSON):\n```json\n{_json_compact(tool_result)}\n```\n\n"
            f"Compose a helpful, concise response in markdown."
        )
        try:
            result = await self._llm.complete(prompt, system=system, temperature=0.5, max_tokens=1024)
            content = result.get("content", "") or ""
            # The LocalProvider fallback returns canned templates ("Analysis of the provided
            # input…") that read worse than our own deterministic composition — prefer the
            # tool-composed reply whenever the answer came from the local fallback.
            if content and result.get("provider") != "local":
                return content
            return compose_response(tool_name, tool_result, user_message)
        except Exception:
            return compose_response(tool_name, tool_result, user_message)

    async def _general_response(self, message: str, session: ChatSession) -> str:
        """Handle general questions that don't match any tool."""
        msg_lower = message.lower().strip()

        # Greetings
        if re.match(r"\b(hi|hello|hey|howdy|good\s+(morning|afternoon|evening))\b", msg_lower):
            return (
                "Hey there! 👋 I'm your **AI Trading Assistant**.\n\n"
                "I can help you with:\n"
                "• Check stock quotes and prices\n"
                "• View your portfolio and P&L\n"
                "• Browse options chains with Greeks\n"
                "• Check futures contracts\n"
                "• Run market screeners\n"
                "• Get trade suggestions\n"
                "• View your watchlists and orders\n\n"
                "Just ask me anything, or try one of the quick prompts below!"
            )

        # Time
        if re.search(r"\b(time|clock|what time)\b", msg_lower):
            return f"Current server time: **{datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S UTC')}**"

        # Thank you
        if re.search(r"\b(thanks?|thank you|cheers)\b", msg_lower):
            return "You're welcome! Let me know if you need anything else. 📊"

        # Status
        if re.search(r"\b(status|health|system)\b", msg_lower):
            ms = margin.margin_summary()
            return (
                f"**System Status** ✅\n"
                f"Account: `{BROKER.account_id}`\n"
                f"Portfolio Value: {ms.get('portfolioValue', 0):,.2f}\n"
                f"Cash: {ms.get('cashUsd', 0):,.2f} (USD)\n"
                f"Buying Power: {ms.get('buyingPower', 0):,.2f}\n"
                f"Positions: {len(BROKER.positions)} | Orders: {len(BROKER.orders)} | "
                f"Watchlists: {len(BROKER.watchlists)}"
            )

        # LLM available → send as general query
        if self._llm and hasattr(self._llm, 'complete'):
            system = (
                "You are a helpful AI trading assistant for a paper-trading platform. "
                "Be concise. Use markdown. Note this is simulated/paper trading."
            )
            try:
                result = await self._llm.complete(message, system=system, temperature=0.7, max_tokens=512)
                content = result.get("content", "") or ""
                # Skip the LocalProvider canned templates — the curated fallback below is
                # far more useful than "Analysis of the provided input…".
                if content and result.get("provider") != "local":
                    return content
            except Exception:
                pass

        return self._fallback_general(message)

    def _fallback_general(self, message: str) -> str:
        """Fallback when no tool matches and no LLM available."""
        return (
            f"I'm not sure how to help with that specific question. Here are some things I can do:\n\n"
            f"• **\"Quote for AAPL\"** — Get a stock quote\n"
            f"• **\"Show my portfolio\"** — View holdings & P&L\n"
            f"• **\"Options chain for TSLA\"** — Browse options with Greeks\n"
            f"• **\"Screen for growth stocks\"** — Run market screener\n"
            f"• **\"Suggest a trade\"** — Get AI trade ideas\n"
            f"• **\"Market overview\"** — Quick market summary\n"
            f"• **\"Help\"** — Full list of commands\n"
        )


def _json_compact(d: Any, max_depth: int = 3) -> str:
    """Compact JSON for LLM context (truncate large arrays)."""
    import json

    def _trunc(obj, depth=0):
        if depth >= max_depth and isinstance(obj, list):
            return obj[:3] + ["..."]
        if isinstance(obj, dict):
            return {k: _trunc(v, depth + 1) for k, v in list(obj.items())[:20]}
        if isinstance(obj, list):
            return [_trunc(i, depth + 1) for i in obj[:10]]
        return obj

    return json.dumps(_trunc(d), default=str, ensure_ascii=False)
