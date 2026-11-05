"""Trading Engine — Real-time market data, order management, portfolio, risk, AI agents, options, alerts, news."""
# AUTO-DOCUMENTATION: logical comments: src/trading/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from .market_data import MarketDataEngine
from .order_management import OrderManagementSystem, OrderSide, OrderType, TimeInForce
from .portfolio_management import PortfolioManager
from .risk_management import RiskManager
from .watchlist_alerts import AlertManager, AlertType
from .news_sentiment import NewsEngine
from .options_pricing import OptionsEngine
# `OptionType` exists in both market_data.py and options_pricing.py; alias to
# avoid silent shadowing when importing from the package root.
from .options_pricing import OptionType as OptionPricingType
from .options_pricing import OptionContract as OptionsPricingContract
from .ai_agents import AIPortfolioManager
