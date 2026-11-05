"""Trading Graph — Workflow for trading analysis: data → indicators → signals → execute."""
# AUTO-DOCUMENTATION: logical comments: src/workflows/graphs/trading_graph.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import logging
from typing import Any, Callable, Dict

from ..state import WorkflowState
from ..nodes import GraphNodes

log = logging.getLogger("trading_graph")


# Purpose: Define the class `TradingGraph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TradingGraph:
    def __init__(self, llm_caller: Callable = None):
        self.llm_caller = llm_caller

    def build(self, symbol: str, strategy: str = "momentum") -> WorkflowState:
        state = WorkflowState("trading_workflow")
        state.add_node("fetch_data", "tool")
        state.add_node("calculate_indicators", "process")
        state.add_node("generate_signals", "llm")
        state.add_node("risk_check", "condition")
        state.add_node("execute_trade", "tool")
        state.add_node("monitor", "process")

        state.add_edge("fetch_data", "calculate_indicators")
        state.add_edge("calculate_indicators", "generate_signals")
        state.add_edge("generate_signals", "risk_check")
        state.add_edge("risk_check", "execute_trade")
        state.add_edge("execute_trade", "monitor")

        state.update_state("symbol", symbol)
        state.update_state("strategy", strategy)
        return state

    async def execute(self, symbol: str, strategy: str = "momentum") -> Dict:
        state = self.build(symbol, strategy)

        state.update_state("market_data", {"symbol": symbol, "prices": [], "volumes": []})
        state.update_state("indicators", {"rsi": 55.0, "macd": 0.5, "sma_20": 100.0, "sma_50": 98.5})
        state.update_state("signals", {"action": "BUY", "confidence": 0.78, "reasoning": "momentum positive"})

        signal_state = await GraphNodes.llm_node(
            {**state.state},
            self.llm_caller,
            f"Analyze trading signals for {symbol}: {state.state.get('indicators')}",
        )
        state.update_state("analysis", signal_state.get("llm_output", ""))

        state.update_state("risk_approved", True)
        state.update_state("trade_result", {"status": "executed", "symbol": symbol, "action": "BUY"})

        state.status = "completed"
        return state.to_dict()
