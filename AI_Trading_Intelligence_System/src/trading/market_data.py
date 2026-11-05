# AUTO-DOCUMENTATION: logical comments: src/trading/market_data.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
"""
Real-Time Market Data Engine — Simulated live market data with WebSocket streaming.
Supports: Stocks, Crypto, Forex, Commodities, Indices, Options, Futures.
Features: OHLCV candles, order book depth, tick data, market status, sector data.
"""

import math
import random
import time
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple


class AssetType(Enum):
    STOCK = "stock"
    CRYPTO = "crypto"
    FOREX = "forex"
    COMMODITY = "commodity"
    INDEX = "index"
    OPTION = "option"
    FUTURE = "future"


class MarketState(Enum):
    PRE_MARKET = "pre_market"
    REGULAR = "regular"
    AFTER_HOURS = "after_hours"
    CLOSED = "closed"


class OptionType(Enum):
    CALL = "call"
    PUT = "put"


@dataclass
class Asset:
    symbol: str
    name: str
    asset_type: AssetType
    sector: str = ""
    industry: str = ""
    exchange: str = ""
    currency: str = "USD"
    tick_size: float = 0.01
    lot_size: int = 1
    margin_rate: float = 1.0
    max_leverage: float = 1.0
    trading_fee_rate: float = 0.001
    description: str = ""
    market_cap: float = 0.0
    pe_ratio: float = 0.0
    dividend_yield: float = 0.0
    beta: float = 1.0
    avg_volume: float = 0.0
    shares_outstanding: float = 0.0
    base_volatility: float = 0.2

    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol, "name": self.name,
            "asset_type": self.asset_type.value, "sector": self.sector,
            "industry": self.industry, "exchange": self.exchange,
            "currency": self.currency, "tick_size": self.tick_size,
            "lot_size": self.lot_size, "margin_rate": self.margin_rate,
            "max_leverage": self.max_leverage, "trading_fee_rate": self.trading_fee_rate,
            "description": self.description, "market_cap": self.market_cap,
            "pe_ratio": self.pe_ratio, "dividend_yield": self.dividend_yield,
            "beta": self.beta, "avg_volume": self.avg_volume,
            "shares_outstanding": self.shares_outstanding,
            "base_volatility": self.base_volatility,
        }


@dataclass
class OHLCV:
    timestamp: float
    open: float
    high: float
    low: float
    close: float
    volume: float
    vwap: float = 0.0
    change: float = 0.0
    change_pct: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp, "open": round(self.open, 4),
            "high": round(self.high, 4), "low": round(self.low, 4),
            "close": round(self.close, 4), "volume": round(self.volume, 2),
            "vwap": round(self.vwap, 4), "change": round(self.change, 4),
            "change_pct": round(self.change_pct, 4),
        }


@dataclass
class TickData:
    symbol: str
    timestamp: float
    price: float
    bid: float
    ask: float
    spread: float
    volume: float
    bid_size: float = 0.0
    ask_size: float = 0.0
    trade_size: float = 0.0
    trade_side: str = ""
    tick_type: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol, "timestamp": self.timestamp,
            "price": round(self.price, 4), "bid": round(self.bid, 4),
            "ask": round(self.ask, 4), "spread": round(self.spread, 4),
            "volume": round(self.volume, 2), "bid_size": round(self.bid_size, 2),
            "ask_size": round(self.ask_size, 2), "trade_size": round(self.trade_size, 2),
            "trade_side": self.trade_side, "tick_type": self.tick_type,
        }


@dataclass
class OrderBookLevel:
    price: float
    quantity: float
    order_count: int = 0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "price": round(self.price, 4), "quantity": round(self.quantity, 2),
            "order_count": self.order_count,
        }


@dataclass
class OrderBook:
    symbol: str
    timestamp: float
    bids: List[OrderBookLevel] = field(default_factory=list)
    asks: List[OrderBookLevel] = field(default_factory=list)
    spread: float = 0.0
    mid_price: float = 0.0
    bid_depth: float = 0.0
    ask_depth: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol, "timestamp": self.timestamp,
            "bids": [b.to_dict() for b in self.bids],
            "asks": [a.to_dict() for a in self.asks],
            "spread": round(self.spread, 4), "mid_price": round(self.mid_price, 4),
            "bid_depth": round(self.bid_depth, 2), "ask_depth": round(self.ask_depth, 2),
        }


@dataclass
class MarketSnapshot:
    symbol: str
    asset_type: str
    name: str
    price: float
    open: float
    high: float
    low: float
    close: float
    prev_close: float
    volume: float
    avg_volume: float
    market_cap: float
    pe_ratio: float
    change: float
    change_pct: float
    bid: float
    ask: float
    spread: float
    vwap: float
    week52_high: float
    week52_low: float
    timestamp: float
    sector: str = ""
    industry: str = ""
    dividend_yield: float = 0.0
    beta: float = 1.0
    eps: float = 0.0
    shares_outstanding: float = 0.0

    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol, "asset_type": self.asset_type, "name": self.name,
            "price": round(self.price, 4), "open": round(self.open, 4),
            "high": round(self.high, 4), "low": round(self.low, 4),
            "close": round(self.close, 4), "prev_close": round(self.prev_close, 4),
            "volume": round(self.volume, 2), "avg_volume": round(self.avg_volume, 2),
            "market_cap": round(self.market_cap, 2), "pe_ratio": round(self.pe_ratio, 2),
            "change": round(self.change, 4), "change_pct": round(self.change_pct, 4),
            "bid": round(self.bid, 4), "ask": round(self.ask, 4),
            "spread": round(self.spread, 4), "vwap": round(self.vwap, 4),
            "week52_high": round(self.week52_high, 4), "week52_low": round(self.week52_low, 4),
            "timestamp": self.timestamp, "sector": self.sector, "industry": self.industry,
            "dividend_yield": round(self.dividend_yield, 4), "beta": round(self.beta, 2),
            "eps": round(self.eps, 4), "shares_outstanding": self.shares_outstanding,
        }


@dataclass
class OptionContract:
    symbol: str
    underlying: str
    option_type: str
    strike: float
    expiry: float
    bid: float
    ask: float
    mid: float
    last: float
    volume: float
    open_interest: float
    implied_volatility: float
    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float
    intrinsic_value: float
    time_value: float
    moneyness: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol, "underlying": self.underlying,
            "option_type": self.option_type, "strike": round(self.strike, 2),
            "expiry": self.expiry, "bid": round(self.bid, 4),
            "ask": round(self.ask, 4), "mid": round(self.mid, 4),
            "last": round(self.last, 4), "volume": self.volume,
            "open_interest": self.open_interest,
            "implied_volatility": round(self.implied_volatility, 4),
            "delta": round(self.delta, 4), "gamma": round(self.gamma, 6),
            "theta": round(self.theta, 4), "vega": round(self.vega, 4),
            "rho": round(self.rho, 4), "intrinsic_value": round(self.intrinsic_value, 4),
            "time_value": round(self.time_value, 4), "moneyness": round(self.moneyness, 4),
        }

SECTORS = [
    "Technology", "Healthcare", "Financials", "Consumer Discretionary",
    "Communication Services", "Industrials", "Consumer Staples",
    "Energy", "Utilities", "Real Estate", "Materials",
]

STOCKS = [
    ("AAPL","Apple Inc.","Technology","Hardware",178.50,2800000000000),
    ("MSFT","Microsoft Corp.","Technology","Software",415.20,3100000000000),
    ("GOOGL","Alphabet Inc.","Communication Services","Internet",141.80,1780000000000),
    ("AMZN","Amazon.com Inc.","Consumer Discretionary","E-Commerce",178.90,1850000000000),
    ("NVDA","NVIDIA Corp.","Technology","Semiconductors",875.30,2150000000000),
    ("META","Meta Platforms Inc.","Communication Services","Social Media",505.75,1280000000000),
    ("TSLA","Tesla Inc.","Consumer Discretionary","Auto",245.60,780000000000),
    ("BRK.B","Berkshire Hathaway B","Financials","Insurance",408.20,875000000000),
    ("UNH","UnitedHealth Group","Healthcare","Health Insurance",527.40,485000000000),
    ("JNJ","Johnson & Johnson","Healthcare","Pharmaceuticals",156.80,380000000000),
    ("V","Visa Inc.","Financials","Credit Services",279.30,560000000000),
    ("JPM","JPMorgan Chase","Financials","Banks",195.40,565000000000),
    ("WMT","Walmart Inc.","Consumer Staples","Retail",165.70,445000000000),
    ("PG","Procter & Gamble","Consumer Staples","Household Products",162.90,385000000000),
    ("MA","Mastercard Inc.","Financials","Credit Services",458.60,420000000000),
    ("HD","Home Depot","Consumer Discretionary","Retail",365.40,365000000000),
    ("DIS","Walt Disney Co.","Communication Services","Media",112.30,205000000000),
    ("BAC","Bank of America","Financials","Banks",34.85,275000000000),
    ("XOM","Exxon Mobil","Energy","Oil & Gas",104.60,430000000000),
    ("PFE","Pfizer Inc.","Healthcare","Pharmaceuticals",28.45,159000000000),
    ("KO","Coca-Cola Co.","Consumer Staples","Beverages",60.25,260000000000),
    ("ABBV","AbbVie Inc.","Healthcare","Pharmaceuticals",171.30,302000000000),
    ("CRM","Salesforce Inc.","Technology","Cloud Computing",298.50,290000000000),
    ("COST","Costco Wholesale","Consumer Staples","Retail",726.40,322000000000),
    ("NFLX","Netflix Inc.","Communication Services","Streaming",628.70,272000000000),
    ("AMD","Advanced Micro Devices","Technology","Semiconductors",178.20,287000000000),
    ("T","AT&T Inc.","Communication Services","Telecom",17.35,124000000000),
    ("VZ","Verizon Communications","Communication Services","Telecom",41.20,173000000000),
    ("INTC","Intel Corp.","Technology","Semiconductors",43.75,185000000000),
    ("CSCO","Cisco Systems","Technology","Telecom Equipment",50.40,203000000000),
    ("ADBE","Adobe Inc.","Technology","Software",575.80,255000000000),
    ("ORCL","Oracle Corp.","Technology","Software",125.60,340000000000),
    ("NKE","Nike Inc.","Consumer Discretionary","Apparel",98.70,152000000000),
    ("MRK","Merck & Co.","Healthcare","Pharmaceuticals",125.40,317000000000),
    ("LLY","Eli Lilly & Co.","Healthcare","Pharmaceuticals",752.30,714000000000),
    ("AVGO","Broadcom Inc.","Technology","Semiconductors",1340.50,556000000000),
    ("TMO","Thermo Fisher Scientific","Healthcare","Diagnostics",578.20,223000000000),
    ("ACN","Accenture plc","Technology","Software",352.40,222000000000),
    ("COP","ConocoPhillips","Energy","Oil & Gas",118.90,140000000000),
    ("WFC","Wells Fargo & Co.","Financials","Banks",56.30,196000000000),
    ("CVX","Chevron Corp.","Energy","Oil & Gas",155.70,294000000000),
    ("MCD","McDonald's Corp.","Consumer Discretionary","Restaurants",293.40,212000000000),
    ("ABT","Abbott Laboratories","Healthcare","Medical Devices",113.50,197000000000),
    ("LIN","Linde plc","Materials","Chemicals",462.80,225000000000),
    ("PM","Philip Morris International","Consumer Staples","Tobacco",98.60,154000000000),
    ("TXN","Texas Instruments","Technology","Semiconductors",172.40,158000000000),
    ("UPS","United Parcel Service","Industrials","Trucking",155.20,132000000000),
    ("NEE","NextEra Energy","Utilities","Renewable Energy",72.80,150000000000),
    ("MS","Morgan Stanley","Financials","Investment Banking",89.40,144000000000),
    ("GS","Goldman Sachs Group","Financials","Investment Banking",465.30,158000000000),
    ("CAT","Caterpillar Inc.","Industrials","Construction",348.70,172000000000),
    ("BLK","BlackRock Inc.","Financials","Asset Management",812.50,122000000000),
    ("ISRG","Intuitive Surgical","Healthcare","Medical Devices",392.60,139000000000),
    ("AXP","American Express","Financials","Credit Services",228.90,168000000000),
    ("SPGI","S&P Global Inc.","Financials","Capital Markets",458.30,145000000000),
    ("GILD","Gilead Sciences","Healthcare","Pharmaceuticals",82.40,103000000000),
    ("AMGN","Amgen Inc.","Healthcare","Biotechnology",283.50,151000000000),
    ("CVS","CVS Health Corp.","Healthcare","Health Insurance",79.30,103000000000),
    ("RTX","RTX Corp.","Industrials","Aerospace",92.80,124000000000),
    ("QCOM","Qualcomm Inc.","Technology","Semiconductors",168.90,188000000000),
    ("BA","Boeing Co.","Industrials","Aerospace",205.40,123000000000),
    ("DE","Deere & Company","Industrials","Construction",412.60,118000000000),
    ("PYPL","PayPal Holdings","Technology","Fintech",63.40,69000000000),
    ("SNOW","Snowflake Inc.","Technology","Cloud Computing",195.70,65000000000),
    ("UBER","Uber Technologies","Technology","E-Commerce",72.80,150000000000),
    ("SQ","Block Inc.","Technology","Fintech",78.50,47000000000),
    ("NOW","ServiceNow Inc.","Technology","Cloud Computing",785.30,162000000000),
    ("INTU","Intuit Inc.","Technology","Software",625.40,176000000000),
    ("PLTR","Palantir Technologies","Technology","AI/ML",22.80,50000000000),
    ("COIN","Coinbase Global","Financials","Fintech",225.60,55000000000),
    ("SHOP","Shopify Inc.","Technology","E-Commerce",78.90,101000000000),
    ("NET","Cloudflare Inc.","Technology","Cloud Computing",92.40,31000000000),
    ("DDOG","Datadog Inc.","Technology","Cloud Computing",128.50,40000000000),
    ("CRWD","CrowdStrike Holdings","Technology","Cybersecurity",312.70,75000000000),
    ("ZS","Zscaler Inc.","Technology","Cybersecurity",218.30,32000000000),
    ("PANW","Palo Alto Networks","Technology","Cybersecurity",342.60,112000000000),
    ("WDAY","Workday Inc.","Technology","Cloud Computing",265.80,69000000000),
    ("VEEV","Veeva Systems","Healthcare","Digital Health",208.40,34000000000),
    ("TEAM","Atlassian Corp.","Technology","Software",212.50,55000000000),
    ("DASH","DoorDash Inc.","Technology","E-Commerce",135.70,54000000000),
    ("RBLX","Roblox Corp.","Communication Services","Gaming",45.20,26000000000),
    ("ABNB","Airbnb Inc.","Consumer Discretionary","Hotels",152.80,47000000000),
    ("RIVN","Rivian Automotive","Consumer Discretionary","Auto",18.40,18000000000),
    ("LCID","Lucid Group Inc.","Consumer Discretionary","Auto",4.25,9700000000),
    ("ARM","Arm Holdings","Technology","Semiconductors",162.30,168000000000),
    ("SMCI","Super Micro Computer","Technology","Hardware",825.40,48000000000),
    ("MU","Micron Technology","Technology","Semiconductors",108.60,120000000000),
    ("MRVL","Marvell Technology","Technology","Semiconductors",72.30,62000000000),
    ("NXPI","NXP Semiconductors","Technology","Semiconductors",278.50,72000000000),
    ("SNPS","Synopsys Inc.","Technology","Software",582.40,88000000000),
    ("CDNS","Cadence Design Systems","Technology","Software",312.60,86000000000),
    ("PWR","Quanta Services","Industrials","Construction",245.30,35000000000),
    ("SCHW","Charles Schwab","Financials","Asset Management",78.40,140000000000),
    ("CB","Chubb Ltd.","Financials","Insurance",258.60,107000000000),
    ("CME","CME Group Inc.","Financials","Capital Markets",212.80,77000000000),
    ("USB","U.S. Bancorp","Financials","Banks",45.60,68000000000),
    ("TGT","Target Corp.","Consumer Staples","Retail",142.30,66000000000),
    ("LOW","Lowe's Companies","Consumer Discretionary","Retail",232.40,135000000000),
    ("SBUX","Starbucks Corp.","Consumer Discretionary","Restaurants",98.50,112000000000),
    ("MGM","MGM Resorts","Consumer Discretionary","Hotels",48.70,18000000000),
    ("DAL","Delta Air Lines","Industrials","Airlines",48.20,31000000000),
    ("UAL","United Airlines","Industrials","Airlines",58.40,19000000000),
    ("LUV","Southwest Airlines","Industrials","Airlines",32.10,19000000000),
    ("GE","GE Aerospace","Industrials","Aerospace",172.50,187000000000),
    ("HON","Honeywell International","Industrials","Aerospace",208.30,137000000000),
    ("LMT","Lockheed Martin","Industrials","Defense",478.60,119000000000),
    ("GD","General Dynamics","Industrials","Defense",285.40,78000000000),
    ("NOC","Northrop Grumman","Industrials","Defense",492.70,74000000000),
    ("FDX","FedEx Corp.","Industrials","Trucking",298.50,76000000000),
    ("CL","Colgate-Palmolive","Consumer Staples","Household Products",88.40,74000000000),
    ("KMB","Kimberly-Clark","Consumer Staples","Household Products",128.60,43000000000),
    ("GIS","General Mills","Consumer Staples","Food",68.90,39000000000),
    ("KHC","Kraft Heinz Co.","Consumer Staples","Food",35.20,43000000000),
    ("PEP","PepsiCo Inc.","Consumer Staples","Beverages",172.40,236000000000),
    ("STZ","Constellation Brands","Consumer Staples","Beverages",252.30,47000000000),
    ("NEM","Newmont Corp.","Materials","Mining",42.80,48000000000),
    ("FCX","Freeport-McMoRan","Materials","Mining",45.60,64000000000),
    ("NUE","Nucor Corp.","Materials","Steel",185.30,45000000000),
    ("VMC","Vulcan Materials","Materials","Construction",262.40,35000000000),
    ("SLB","Schlumberger","Energy","Oil & Gas",48.70,69000000000),
    ("EOG","EOG Resources","Energy","Oil & Gas",128.40,74000000000),
    ("OXY","Occidental Petroleum","Energy","Oil & Gas",62.30,55000000000),
    ("PSX","Phillips 66","Energy","Oil & Gas",138.60,58000000000),
    ("VLO","Valero Energy","Energy","Oil & Gas",152.40,52000000000),
    ("MPC","Marathon Petroleum","Energy","Oil & Gas",168.50,62000000000),
    ("AEP","American Electric Power","Utilities","Utilities",92.40,49000000000),
    ("SO","Southern Company","Utilities","Utilities",78.60,85000000000),
    ("D","Dominion Energy","Utilities","Utilities",48.30,41000000000),
    ("DUK","Duke Energy","Utilities","Utilities",98.70,76000000000),
    ("SRE","Sempra","Utilities","Utilities",78.40,49000000000),
    ("O","Realty Income Corp.","Real Estate","REITs",55.20,47000000000),
    ("AMT","American Tower","Real Estate","REITs",218.40,101000000000),
    ("PLD","Prologis Inc.","Real Estate","REITs",128.60,119000000000),
    ("CCI","Crown Castle","Real Estate","REITs",118.30,51000000000),
    ("EQIX","Equinix Inc.","Real Estate","REITs",812.50,76000000000),
    ("DLR","Digital Realty","Real Estate","REITs",142.80,44000000000),
    ("PSA","Public Storage","Real Estate","REITs",285.40,50000000000),
    ("SPG","Simon Property Group","Real Estate","REITs",148.60,48000000000),
    ("BDX","Becton Dickinson","Healthcare","Medical Devices",238.40,69000000000),
    ("SYK","Stryker Corp.","Healthcare","Medical Devices",345.60,131000000000),
    ("ZTS","Zoetis Inc.","Healthcare","Pharmaceuticals",178.40,82000000000),
    ("BSX","Boston Scientific","Healthcare","Medical Devices",68.50,98000000000),
    ("HCA","HCA Healthcare","Healthcare","Hospitals",312.40,80000000000),
    ("FISV","Fiserv Inc.","Technology","Fintech",162.30,93000000000),
    ("ADI","Analog Devices","Technology","Semiconductors",198.60,98000000000),
    ("KLAC","KLA Corp.","Technology","Semiconductors",742.30,100000000000),
    ("LRCX","Lam Research","Technology","Semiconductors",878.50,118000000000),
    ("AMAT","Applied Materials","Technology","Semiconductors",185.40,154000000000),
    ("ON","ON Semiconductor","Technology","Semiconductors",78.60,34000000000),
    ("WBD","Warner Bros. Discovery","Communication Services","Media",8.40,20500000000),
    ("PARA","Paramount Global","Communication Services","Media",11.20,7400000000),
    ("TTWO","Take-Two Interactive","Communication Services","Gaming",168.40,28000000000),
    ("EA","Electronic Arts","Communication Services","Gaming",142.30,36000000000),
    ("MTCH","Match Group Inc.","Communication Services","Internet",42.60,12000000000),
    ("BIDU","Baidu Inc.","Communication Services","Internet",118.40,41000000000),
    ("JD","JD.com Inc.","Consumer Discretionary","E-Commerce",32.80,50000000000),
    ("BABA","Alibaba Group","Consumer Discretionary","E-Commerce",78.50,200000000000),
    ("PDD","PDD Holdings","Consumer Discretionary","E-Commerce",128.60,171000000000),
    ("TME","Tencent Music","Communication Services","Streaming",12.40,7200000000),
    ("NIO","NIO Inc.","Consumer Discretionary","Auto",7.80,15000000000),
    ("XPEV","XPeng Inc.","Consumer Discretionary","Auto",9.20,8600000000),
    ("LI","Li Auto Inc.","Consumer Discretionary","Auto",38.40,40000000000),
    ("ASML","ASML Holding","Technology","Semiconductors",985.40,388000000000),
    ("TSM","Taiwan Semiconductor","Technology","Semiconductors",168.20,875000000000),
    ("SAP","SAP SE","Technology","Software",198.60,232000000000),
    ("SONY","Sony Group","Technology","Hardware",92.40,115000000000),
    ("TM","Toyota Motor","Consumer Discretionary","Auto",248.50,425000000000),
    ("NVS","Novartis AG","Healthcare","Pharmaceuticals",108.30,202000000000),
    ("ROCHE","Roche Holding","Healthcare","Pharmaceuticals",38.20,205000000000),
    ("SHEL","Shell plc","Energy","Oil & Gas",68.40,220000000000),
    ("BP","BP plc","Energy","Oil & Gas",38.50,108000000000),
    ("AZN","AstraZeneca plc","Healthcare","Pharmaceuticals",68.70,215000000000),
    ("UL","Unilever plc","Consumer Staples","Household Products",52.40,142000000000),
    ("BUD","Anheuser-Busch InBev","Consumer Staples","Beverages",58.60,115000000000),
    ("NGG","National Grid plc","Utilities","Utilities",68.20,46000000000),
    ("DEO","Diageo plc","Consumer Staples","Beverages",178.30,102000000000),
    ("INFY","Infosys Ltd.","Technology","Software",18.40,76000000000),
    ("WIT","Wipro Ltd.","Technology","Software",5.60,29000000000),
    ("HDB","HDFC Bank Ltd.","Financials","Banks",68.40,168000000000),
]

CRYPTO = [
    ("BTC","Bitcoin",67500.0,0.025),("ETH","Ethereum",3420.0,0.032),
    ("SOL","Solana",172.50,0.045),("XRP","Ripple",0.62,0.038),
    ("ADA","Cardano",0.48,0.042),("DOGE","Dogecoin",0.165,0.055),
    ("AVAX","Avalanche",38.20,0.048),("DOT","Polkadot",7.85,0.044),
    ("LINK","Chainlink",18.40,0.040),("MATIC","Polygon",0.72,0.050),
    ("UNI","Uniswap",12.30,0.046),("ATOM","Cosmos",9.80,0.042),
    ("LTC","Litecoin",84.50,0.035),("BCH","Bitcoin Cash",485.20,0.038),
    ("FIL","Filecoin",6.20,0.052),("APT","Aptos",9.85,0.054),
    ("ARB","Arbitrum",1.25,0.048),("OP","Optimism",2.45,0.050),
    ("SUI","Sui",1.42,0.056),("NEAR","NEAR Protocol",7.60,0.046),
    ("PEPE","Pepe",0.0000118,0.085),("SHIB","Shiba Inu",0.0000248,0.072),
    ("FTM","Fantom",0.82,0.052),("RENDER","Render Token",10.80,0.048),
    ("INJ","Injective",28.40,0.054),("TIA","Celestia",12.30,0.052),
    ("SEI","Sei Network",0.68,0.058),("IMX","Immutable X",2.18,0.050),
    ("ALGO","Algorand",0.18,0.044),("XLM","Stellar",0.12,0.042),
    ("VET","VeChain",0.038,0.048),("HBAR","Hedera",0.11,0.046),
    ("CRO","Cronos",0.12,0.050),("MANA","Decentraland",0.42,0.058),
    ("AAVE","Aave",108.50,0.044),("CRV","Curve DAO",0.62,0.052),
    ("MKR","Maker",2850.0,0.038),("SNX","Synthetix",3.80,0.054),
    ("COMP","Compound",68.40,0.048),("ENS","Ethereum Name Service",18.60,0.050),
    ("GALA","Gala Games",0.042,0.062),("AXS","Axie Infinity",8.40,0.056),
    ("CHZ","Chiliz",0.12,0.052),("FLOW","Flow",0.82,0.050),
    ("EGLD","MultiversX",52.40,0.046),("KAVA","Kava",0.82,0.048),
    ("OSMO","Osmosis",1.42,0.054),("TON","Toncoin",7.20,0.046),
    ("SAND","Sandbox",0.52,0.054),("CRV","Curve",0.62,0.052),
]

FOREX = [
    ("EUR/USD","Euro/US Dollar",1.0865,0.0005),("GBP/USD","British Pound/US Dollar",1.2720,0.0006),
    ("USD/JPY","US Dollar/Japanese Yen",154.25,0.08),("USD/CHF","US Dollar/Swiss Franc",0.8845,0.0005),
    ("AUD/USD","Australian Dollar/US Dollar",0.6580,0.0004),("USD/CAD","US Dollar/Canadian Dollar",1.3680,0.0005),
    ("NZD/USD","New Zealand Dollar/US Dollar",0.6085,0.0004),("EUR/GBP","Euro/British Pound",0.8542,0.0004),
    ("EUR/JPY","Euro/Japanese Yen",167.65,0.10),("GBP/JPY","British Pound/Japanese Yen",196.20,0.12),
    ("AUD/JPY","Australian Dollar/Japanese Yen",101.50,0.08),("USD/CNY","US Dollar/Chinese Yuan",7.2450,0.003),
    ("USD/HKD","US Dollar/Hong Kong Dollar",7.8120,0.0003),("USD/SGD","US Dollar/Singapore Dollar",1.3420,0.0004),
    ("USD/INR","US Dollar/Indian Rupee",83.45,0.03),("EUR/CHF","Euro/Swiss Franc",0.9610,0.0004),
    ("GBP/CHF","British Pound/Swiss Franc",1.1260,0.0005),("AUD/NZD","Australian Dollar/New Zealand Dollar",1.0815,0.0005),
    ("USD/MXN","US Dollar/Mexican Peso",17.12,0.015),("USD/ZAR","US Dollar/South African Rand",18.85,0.012),
    ("USD/BRL","US Dollar/Brazilian Real",4.98,0.008),("USD/TRY","US Dollar/Turkish Lira",32.45,0.025),
    ("USD/SEK","US Dollar/Swedish Krona",10.62,0.005),("USD/NOK","US Dollar/Norwegian Krone",10.85,0.005),
    ("USD/DKK","US Dollar/Danish Krone",6.8540,0.002),("EUR/AUD","Euro/Australian Dollar",1.6510,0.0006),
    ("EUR/CAD","Euro/Canadian Dollar",1.4870,0.0005),("GBP/AUD","British Pound/Australian Dollar",1.9340,0.0007),
    ("GBP/CAD","British Pound/Canadian Dollar",1.7405,0.0006),("USD/THB","US Dollar/Thai Baht",35.80,0.02),
    ("USD/KRW","US Dollar/South Korean Won",1365.0,0.50),("USD/PLN","US Dollar/Polish Zloty",4.02,0.005),
]

COMMODITIES = [
    ("GC","Gold",2345.80,0.008),("SI","Silver",27.85,0.015),("HG","Copper",4.18,0.012),
    ("CL","WTI Crude Oil",78.45,0.018),("BZ","Brent Crude Oil",82.60,0.016),
    ("NG","Natural Gas",2.42,0.025),("PL","Platinum",1025.40,0.012),
    ("PA","Palladium",985.20,0.014),("ZC","Corn",448.50,0.010),
    ("ZW","Wheat",582.30,0.012),("ZS","Soybeans",1185.60,0.010),
    ("KC","Coffee",192.40,0.014),("SB","Sugar",22.85,0.011),
    ("CT","Cotton",82.40,0.013),("CC","Cocoa",9850.0,0.016),
    ("OJ","Orange Juice",412.30,0.018),("AL","Aluminum",2385.40,0.012),
    ("NI","Nickel",17850.0,0.014),("ZN","Zinc",2785.0,0.012),
    ("LE","Live Cattle",185.60,0.008),("HE","Feeder Cattle",258.40,0.009),
    ("RB","RBOB Gasoline",2.42,0.016),
]

INDICES = [
    ("SPX","S&P 500",5280.40),("NDX","Nasdaq 100",18420.60),
    ("DJI","Dow Jones Industrial Average",39850.20),("RUT","Russell 2000",2085.40),
    ("VIX","CBOE Volatility Index",14.25),("SOX","Philadelphia Semiconductor Index",4850.30),
    ("NYA","NYSE Composite",17850.40),("MID","S&P 400 MidCap",2980.50),
    ("SML","S&P 600 SmallCap",1285.30),("FTSE","FTSE 100",8240.60),
    ("DAX","DAX 40",18420.30),("N225","Nikkei 225",39850.40),
    ("HSI","Hang Seng Index",18240.50),("SSEC","Shanghai Composite",3180.40),
    ("STI","Straits Times Index",3380.20),("ASX","S&P/ASX 200",7820.40),
    ("CAC","CAC 40",8120.30),("KS11","KOSPI",2680.40),
    ("BSESN","BSE Sensex",75850.20),("BVSP","Bovespa",128500.40),
]

class MarketDataEngine:
    def __init__(self, seed: int = 42):
        self._rng = random.Random(seed)
        self._time_base = time.time()
        self._current_time = self._time_base
        self._assets: Dict[str, Asset] = {}
        self._prices: Dict[str, float] = {}
        self._prev_close: Dict[str, float] = {}
        self._day_open: Dict[str, float] = {}
        self._day_high: Dict[str, float] = {}
        self._day_low: Dict[str, float] = {}
        self._day_volume: Dict[str, float] = {}
        self._avg_volume: Dict[str, float] = {}
        self._market_cap: Dict[str, float] = {}
        self._pe_ratio: Dict[str, float] = {}
        self._dividend_yield: Dict[str, float] = {}
        self._beta: Dict[str, float] = {}
        self._volatility: Dict[str, float] = {}
        self._mean_prices: Dict[str, float] = {}
        self._momentum: Dict[str, float] = {}
        self._week52_high: Dict[str, float] = {}
        self._week52_low: Dict[str, float] = {}
        self._shares_outstanding: Dict[str, float] = {}
        self._sector_perf: Dict[str, float] = {}
        self._market_state = MarketState.REGULAR
        self._vix_level = 14.25
        self._fear_greed = 55
        self._breadth_adv = 0
        self._breadth_dec = 0
        self._breadth_unc = 0
        self._init_all()
    def _now(self) -> float:
        self._current_time += self._rng.uniform(0.001, 0.05)
        return self._current_time

    def _clamp(self, v: float, lo: float, hi: float) -> float:
        return max(lo, min(hi, v))

    def _rnd(self, price: float, sym: str) -> float:
        a = self._assets.get(sym)
        if a and a.tick_size > 0:
            t = a.tick_size
            return round(round(price / t) * t, 6)
        if price < 1:
            return round(price, 6)
        return round(price, 2)

    def _gbm(self, price: float, mu: float, sigma: float, dt: float) -> float:
        z = self._rng.gauss(0, 1)
        return price * math.exp((mu - 0.5 * sigma ** 2) * dt + sigma * math.sqrt(dt) * z)

    def _norm_cdf(self, x: float) -> float:
        a1, a2, a3, a4, a5, p = 0.254829592, -0.284496736, 1.421413741, -1.453152027, 1.061405429, 0.3275911
        sign = 1.0 if x >= 0 else -1.0
        x = abs(x)
        t = 1.0 / (1.0 + p * x)
        y = 1.0 - (((((a5 * t + a4) * t) + a3) * t + a2) * t + a1) * t * math.exp(-x * x / 2.0)
        return 0.5 * (1.0 + sign * y)

    def _bs_greeks(self, s, k, t, r, sigma, otype):
        if t <= 0:
            t = 1 / 365
        st = math.sqrt(t)
        d1 = (math.log(s / k) + (r + 0.5 * sigma ** 2) * t) / (sigma * st)
        d2 = d1 - sigma * st
        nd1 = self._norm_cdf(d1)
        nd2 = self._norm_cdf(d2)
        npd1 = math.exp(-d1 ** 2 / 2.0) / math.sqrt(2 * math.pi)
        if otype == "call":
            delta = nd1
            theta_val = (-(s * npd1 * sigma) / (2 * st) - r * k * math.exp(-r * t) * nd2) / 365
            price = s * nd1 - k * math.exp(-r * t) * nd2
        else:
            delta = nd1 - 1
            theta_val = (-(s * npd1 * sigma) / (2 * st) + r * k * math.exp(-r * t) * (1 - nd2)) / 365
            price = k * math.exp(-r * t) * (1 - nd2) - s * (1 - nd1)
        gamma = npd1 / (s * sigma * st)
        vega = s * npd1 * st / 100
        rho_val = (k * t * math.exp(-r * t) * (nd2 if otype == "call" else (1 - nd2))) / 100
        return {"price": max(price, 0.01), "delta": delta, "gamma": gamma, "theta": theta_val, "vega": vega, "rho": rho_val}

    def _init_all(self):
        self._init_stocks()
        self._init_crypto()
        self._init_forex()
        self._init_commodities()
        self._init_indices()
        self._init_breadth()
        self._init_sectors()
        self._init_earnings()
        self._init_econ_calendar()

    def _init_stocks(self):
        for sym, name, sector, industry, price, mcap in STOCKS:
            tick = 0.01 if price < 100 else 0.05
            shares = mcap / price if price > 0 else 1e9
            vol = self._rng.uniform(5e6, 120e6)
            a = Asset(symbol=sym, name=name, asset_type=AssetType.STOCK, sector=sector,
                      industry=industry, exchange="NASDAQ/NYSE", currency="USD", tick_size=tick,
                      market_cap=mcap, pe_ratio=round(self._rng.uniform(12, 45), 2),
                      dividend_yield=round(self._rng.uniform(0, 0.04), 4),
                      beta=round(self._rng.uniform(0.6, 1.8), 2), avg_volume=vol,
                      shares_outstanding=shares, base_volatility=round(self._rng.uniform(0.15, 0.35), 3))
            self._assets[sym] = a
            self._prices[sym] = price
            self._prev_close[sym] = round(price * (1 + self._rng.uniform(-0.03, 0.03)), 4)
            self._day_open[sym] = round(self._prev_close[sym] * (1 + self._rng.uniform(-0.005, 0.005)), 4)
            self._day_high[sym] = round(max(price, self._day_open[sym]) * (1 + self._rng.uniform(0, 0.02)), 4)
            self._day_low[sym] = round(min(price, self._day_open[sym]) * (1 - self._rng.uniform(0, 0.02)), 4)
            self._day_volume[sym] = round(vol * self._rng.uniform(0.3, 2.5), 0)
            self._avg_volume[sym] = vol
            self._market_cap[sym] = mcap
            self._pe_ratio[sym] = a.pe_ratio
            self._dividend_yield[sym] = a.dividend_yield
            self._beta[sym] = a.beta
            self._volatility[sym] = a.base_volatility
            self._mean_prices[sym] = price
            self._momentum[sym] = 0.0
            self._week52_high[sym] = round(price * (1 + self._rng.uniform(0.05, 0.45)), 4)
            self._week52_low[sym] = round(price * (1 - self._rng.uniform(0.05, 0.40)), 4)
            self._shares_outstanding[sym] = shares

    def _init_crypto(self):
        for sym, name, price, vol in CRYPTO:
            a = Asset(symbol=sym, name=name, asset_type=AssetType.CRYPTO,
                      exchange="Binance/Coinbase", currency="USD",
                      tick_size=0.0001 if price < 1 else 0.01, base_volatility=vol)
            self._assets[sym] = a
            self._prices[sym] = price
            self._prev_close[sym] = round(price * (1 + self._rng.uniform(-0.05, 0.05)), 4)
            self._day_open[sym] = round(self._prev_close[sym] * (1 + self._rng.uniform(-0.01, 0.01)), 4)
            self._day_high[sym] = round(max(price, self._day_open[sym]) * (1 + self._rng.uniform(0, 0.04)), 4)
            self._day_low[sym] = round(min(price, self._day_open[sym]) * (1 - self._rng.uniform(0, 0.04)), 4)
            self._day_volume[sym] = round(self._rng.uniform(100e6, 25e9), 0)
            self._avg_volume[sym] = self._day_volume[sym]
            self._volatility[sym] = vol
            self._mean_prices[sym] = price
            self._momentum[sym] = 0.0
            self._week52_high[sym] = round(price * (1 + self._rng.uniform(0.1, 3.0)), 4)
            self._week52_low[sym] = round(price * (1 - self._rng.uniform(0.1, 0.8)), 4)

    def _init_forex(self):
        for sym, name, price, spread in FOREX:
            a = Asset(symbol=sym, name=name, asset_type=AssetType.FOREX,
                      exchange="FX Market", currency=sym[:3], tick_size=spread * 0.1, base_volatility=0.005)
            self._assets[sym] = a
            self._prices[sym] = price
            self._prev_close[sym] = round(price * (1 + self._rng.uniform(-0.005, 0.005)), 4)
            self._day_open[sym] = round(self._prev_close[sym], 4)
            self._day_high[sym] = round(max(price, self._day_open[sym]) * (1 + self._rng.uniform(0, 0.003)), 4)
            self._day_low[sym] = round(min(price, self._day_open[sym]) * (1 - self._rng.uniform(0, 0.003)), 4)
            self._day_volume[sym] = round(self._rng.uniform(5e9, 50e9), 0)
            self._avg_volume[sym] = self._day_volume[sym]
            self._volatility[sym] = 0.005
            self._mean_prices[sym] = price
            self._momentum[sym] = 0.0
            self._week52_high[sym] = round(price * (1 + self._rng.uniform(0.02, 0.15)), 4)
            self._week52_low[sym] = round(price * (1 - self._rng.uniform(0.02, 0.12)), 4)

    def _init_commodities(self):
        for sym, name, price, vol in COMMODITIES:
            a = Asset(symbol=sym, name=name, asset_type=AssetType.COMMODITY,
                      exchange="CME/NYMEX/ICE", currency="USD",
                      tick_size=0.01 if price < 100 else 0.1, base_volatility=vol)
            self._assets[sym] = a
            self._prices[sym] = price
            self._prev_close[sym] = round(price * (1 + self._rng.uniform(-0.02, 0.02)), 4)
            self._day_open[sym] = round(self._prev_close[sym], 4)
            self._day_high[sym] = round(max(price, self._day_open[sym]) * (1 + self._rng.uniform(0, 0.015)), 4)
            self._day_low[sym] = round(min(price, self._day_open[sym]) * (1 - self._rng.uniform(0, 0.015)), 4)
            self._day_volume[sym] = round(self._rng.uniform(100e3, 2e6), 0)
            self._avg_volume[sym] = self._day_volume[sym]
            self._volatility[sym] = vol
            self._mean_prices[sym] = price
            self._momentum[sym] = 0.0
            self._week52_high[sym] = round(price * (1 + self._rng.uniform(0.05, 0.35)), 4)
            self._week52_low[sym] = round(price * (1 - self._rng.uniform(0.05, 0.30)), 4)

    def _init_indices(self):
        for sym, name, price in INDICES:
            a = Asset(symbol=sym, name=name, asset_type=AssetType.INDEX,
                      exchange="Index", currency="USD", tick_size=0.01, base_volatility=0.12)
            self._assets[sym] = a
            self._prices[sym] = price
            self._prev_close[sym] = round(price * (1 + self._rng.uniform(-0.01, 0.01)), 4)
            self._day_open[sym] = round(self._prev_close[sym], 4)
            self._day_high[sym] = round(max(price, self._day_open[sym]) * (1 + self._rng.uniform(0, 0.008)), 4)
            self._day_low[sym] = round(min(price, self._day_open[sym]) * (1 - self._rng.uniform(0, 0.008)), 4)
            self._day_volume[sym] = 0
            self._avg_volume[sym] = 0
            self._volatility[sym] = 0.12
            self._mean_prices[sym] = price
            self._momentum[sym] = 0.0
            self._week52_high[sym] = round(price * (1 + self._rng.uniform(0.03, 0.20)), 4)
            self._week52_low[sym] = round(price * (1 - self._rng.uniform(0.03, 0.18)), 4)

    def _init_breadth(self):
        self._breadth_adv = self._rng.randint(1800, 2800)
        self._breadth_dec = self._rng.randint(1200, 2200)
        self._breadth_unc = self._rng.randint(150, 400)

    def _init_sectors(self):
        for s in SECTORS:
            self._sector_perf[s] = round(self._rng.uniform(-0.025, 0.035), 4)
    def _init_earnings(self):
        now = datetime.now()
        companies = [
            ("AAPL","Apple Inc.","Technology"),("MSFT","Microsoft Corp.","Technology"),
            ("GOOGL","Alphabet Inc.","Communication Services"),("AMZN","Amazon.com","Consumer Discretionary"),
            ("NVDA","NVIDIA Corp.","Technology"),("META","Meta Platforms","Communication Services"),
            ("TSLA","Tesla Inc.","Consumer Discretionary"),("JPM","JPMorgan Chase","Financials"),
            ("V","Visa Inc.","Financials"),("UNH","UnitedHealth Group","Healthcare"),
            ("JNJ","Johnson & Johnson","Healthcare"),("WMT","Walmart Inc.","Consumer Staples"),
            ("PG","Procter & Gamble","Consumer Staples"),("HD","Home Depot","Consumer Discretionary"),
            ("BAC","Bank of America","Financials"),("XOM","Exxon Mobil","Energy"),
            ("PFE","Pfizer Inc.","Healthcare"),("KO","Coca-Cola","Consumer Staples"),
            ("ABBV","AbbVie Inc.","Healthcare"),("CRM","Salesforce","Technology"),
            ("NFLX","Netflix Inc.","Communication Services"),("AMD","AMD","Technology"),
            ("INTC","Intel Corp.","Technology"),("ORCL","Oracle Corp.","Technology"),
            ("ADBE","Adobe Inc.","Technology"),("COST","Costco","Consumer Staples"),
            ("AVGO","Broadcom Inc.","Technology"),("LLY","Eli Lilly","Healthcare"),
            ("CAT","Caterpillar","Industrials"),("BA","Boeing","Industrials"),
            ("GE","GE Aerospace","Industrials"),("PYPL","PayPal","Technology"),
            ("COIN","Coinbase","Financials"),("UBER","Uber Technologies","Technology"),
            ("NOW","ServiceNow","Technology"),("CRWD","CrowdStrike","Technology"),
            ("PANW","Palo Alto Networks","Technology"),("PLTR","Palantir","Technology"),
        ]
        self._earnings_data = []
        for sym, name, sector in companies:
            d = now + timedelta(days=self._rng.randint(1, 90))
            est_eps = round(self._rng.uniform(-2.5, 8.5), 2)
            self._earnings_data.append({
                "symbol": sym, "company": name, "sector": sector,
                "report_date": d.strftime("%Y-%m-%d"), "estimated_eps": est_eps,
                "previous_eps": round(est_eps * self._rng.uniform(0.8, 1.2), 2),
                "estimated_revenue": round(self._rng.uniform(5e9, 120e9), 2),
                "time": self._rng.choice(["before_market", "after_market"]),
            })
        self._earnings_data.sort(key=lambda x: x["report_date"])

    def _init_econ_calendar(self):
        now = datetime.now()
        events = [
            ("Non-Farm Payrolls","Employment","high","12:30"),("CPI","Inflation","high","12:30"),
            ("Fed Rate Decision","Monetary Policy","high","14:00"),("GDP Growth Rate","GDP","high","12:30"),
            ("PPI","Inflation","medium","12:30"),("Retail Sales","Consumer","medium","12:30"),
            ("Jobless Claims","Employment","medium","12:30"),("Consumer Confidence","Consumer","medium","14:00"),
            ("ISM Manufacturing PMI","Manufacturing","medium","14:00"),("ISM Services PMI","Services","medium","14:00"),
            ("Michigan Sentiment","Consumer","low","14:00"),("Durable Goods Orders","Manufacturing","medium","12:30"),
            ("Housing Starts","Housing","medium","12:30"),("Building Permits","Housing","low","12:30"),
            ("Trade Balance","Trade","low","12:30"),("Crude Oil Inventories","Energy","medium","14:30"),
            ("FOMC Minutes","Monetary Policy","high","14:00"),("Beige Book","Monetary Policy","medium","14:00"),
            ("Existing Home Sales","Housing","medium","14:00"),("Core PCE Price Index","Inflation","high","12:30"),
            ("Eurozone CPI","Inflation","medium","09:00"),("China Manufacturing PMI","Manufacturing","medium","21:00"),
            ("BOJ Policy Rate","Monetary Policy","high","23:00"),("Personal Income","Income","low","12:30"),
            ("Personal Spending","Spending","low","12:30"),
        ]
        self._econ_data = []
        for name, cat, impact, tm in events:
            d = now + timedelta(days=self._rng.randint(0, 30))
            pv = round(self._rng.uniform(-1, 5), 1)
            fc = round(self._rng.uniform(-1, 5), 1)
            self._econ_data.append({
                "event": name, "category": cat, "impact": impact,
                "date": d.strftime("%Y-%m-%d"), "time": tm,
                "previous": pv, "forecast": fc, "actual": None, "currency": "USD",
            })
        self._econ_data.sort(key=lambda x: (x["date"], x["time"]))
    def generate_market_data(self) -> Dict[str, Asset]:
        return {s: a for s, a in self._assets.items() if a.asset_type == AssetType.STOCK}

    def generate_crypto_data(self) -> Dict[str, Asset]:
        return {s: a for s, a in self._assets.items() if a.asset_type == AssetType.CRYPTO}

    def generate_forex_data(self) -> Dict[str, Asset]:
        return {s: a for s, a in self._assets.items() if a.asset_type == AssetType.FOREX}

    def generate_commodity_data(self) -> Dict[str, Asset]:
        return {s: a for s, a in self._assets.items() if a.asset_type == AssetType.COMMODITY}

    def generate_index_data(self) -> Dict[str, Asset]:
        return {s: a for s, a in self._assets.items() if a.asset_type == AssetType.INDEX}

    def get_snapshot(self, symbol: str) -> Optional[MarketSnapshot]:
        if symbol not in self._prices:
            return None
        a = self._assets[symbol]
        p = self._prices[symbol]
        prev = self._prev_close.get(symbol, p)
        opn = self._day_open.get(symbol, p)
        high = self._day_high.get(symbol, p)
        low = self._day_low.get(symbol, p)
        vol = self._day_volume.get(symbol, 0)
        avg_v = self._avg_volume.get(symbol, 1e6)
        mc = self._market_cap.get(symbol, 0)
        pe = self._pe_ratio.get(symbol, 0)
        dy = self._dividend_yield.get(symbol, 0)
        bv = self._beta.get(symbol, 1)
        w52h = self._week52_high.get(symbol, p * 1.2)
        w52l = self._week52_low.get(symbol, p * 0.8)
        so = self._shares_outstanding.get(symbol, 0)
        chg = p - prev
        chg_pct = (chg / prev * 100) if prev != 0 else 0
        hs = a.tick_size * self._rng.uniform(1, 5)
        bid = p - hs
        ask = p + hs
        spread = ask - bid
        vwap = round((opn + high + low + p) / 4, 4)
        eps = round(pe / p * 100, 4) if pe > 0 else 0
        return MarketSnapshot(
            symbol=symbol, asset_type=a.asset_type.value, name=a.name,
            price=p, open=opn, high=high, low=low, close=p, prev_close=prev,
            volume=vol, avg_volume=avg_v, market_cap=mc, pe_ratio=pe,
            change=round(chg, 4), change_pct=round(chg_pct, 4),
            bid=round(bid, 4), ask=round(ask, 4), spread=round(spread, 4),
            vwap=vwap, week52_high=w52h, week52_low=w52l, timestamp=self._now(),
            sector=a.sector, industry=a.industry, dividend_yield=dy,
            beta=bv, eps=eps, shares_outstanding=so)

    def get_historical(self, symbol: str, timeframe: str = "1d", limit: int = 100) -> List[OHLCV]:
        if symbol not in self._prices:
            return []
        base = self._prices[symbol]
        a = self._assets[symbol]
        vol = min(a.base_volatility, 0.03)
        tf_map = {"1m":60,"5m":300,"15m":900,"30m":1800,"1h":3600,"4h":14400,"1d":86400,"1W":604800,"1M":2592000}
        interval = tf_map.get(timeframe, 86400)
        candles: List[OHLCV] = []
        p = base * self._rng.uniform(0.95, 1.05)
        now_ts = self._current_time - (limit * interval)
        floor = base * 0.3
        for i in range(limit):
            ts = now_ts + i * interval
            s_adj = vol * math.sqrt(interval / 86400)
            reversion = 0.001 * math.log(base / p) if p > 0 else 0
            mu_d = reversion * (interval / 86400)
            o = p
            hi = o
            lo = o
            tvp = 0.0
            tv = 0.0
            c = o
            nt = self._rng.randint(20, 80)
            for _ in range(nt):
                c = self._gbm(c, mu_d, s_adj, 1.0 / nt)
                c = max(c, floor)
                hi = max(hi, c)
                lo = min(lo, c)
                tvol = self._rng.uniform(100, 50000)
                tvp += c * tvol
                tv += tvol
            o = self._rnd(o, symbol)
            hi = self._rnd(max(hi, o), symbol)
            lo = self._rnd(min(lo, o), symbol)
            c = self._rnd(c, symbol)
            vw = round(tvp / tv, 4) if tv > 0 else c
            vt = round(tv * self._rng.uniform(0.5, 3.0), 0)
            prev_c = candles[-1].close if candles else base
            chg = c - prev_c
            chg_p = (chg / prev_c * 100) if prev_c != 0 else 0
            candles.append(OHLCV(timestamp=ts, open=o, high=hi, low=lo, close=c,
                                 volume=vt, vwap=vw, change=round(chg, 4), change_pct=round(chg_p, 4)))
            p = c
        return candles

    def get_order_book(self, symbol: str, depth: int = 10) -> Optional[OrderBook]:
        if symbol not in self._prices:
            return None
        p = self._prices[symbol]
        a = self._assets[symbol]
        t = a.tick_size
        ts = self._now()
        bids, asks = [], []
        bq = self._avg_volume.get(symbol, 1e6) * 0.00001
        for i in range(depth):
            bp = self._rnd(max(t / 2, p - t * (i + 1) * self._rng.uniform(0.8, 1.5)), symbol)
            ap = self._rnd(p + t * (i + 1) * self._rng.uniform(0.8, 1.5), symbol)
            d = math.exp(-0.15 * i)
            bqty = round(bq * d * self._rng.uniform(0.5, 2.0), 2)
            aqty = round(bq * d * self._rng.uniform(0.5, 2.0), 2)
            bids.append(OrderBookLevel(price=bp, quantity=bqty, order_count=max(1, int(bqty / self._rng.uniform(5, 50)))))
            asks.append(OrderBookLevel(price=ap, quantity=aqty, order_count=max(1, int(aqty / self._rng.uniform(5, 50)))))
        bb = bids[0].price if bids else p - t
        ba = asks[0].price if asks else p + t
        return OrderBook(symbol=symbol, timestamp=ts, bids=bids, asks=asks,
                         spread=round(ba - bb, 6), mid_price=round((bb + ba) / 2, 6),
                         bid_depth=round(sum(b.quantity for b in bids), 2),
                         ask_depth=round(sum(a.quantity for a in asks), 2))

    def get_spread(self, symbol: str) -> Optional[Dict[str, float]]:
        if symbol not in self._prices:
            return None
        p = self._prices[symbol]
        t = self._assets[symbol].tick_size
        h = t * self._rng.uniform(1, 4)
        bid, ask = p - h, p + h
        return {"bid": round(bid, 6), "ask": round(ask, 6), "spread": round(ask - bid, 6),
                "spread_bps": round((ask - bid) / p * 10000, 2) if p > 0 else 0,
                "mid": round((bid + ask) / 2, 6)}
    def get_sector_performance(self) -> Dict[str, Dict[str, Any]]:
        sd: Dict[str, Dict[str, Any]] = {}
        for sector in SECTORS:
            stocks = [s for s, a in self._assets.items() if a.sector == sector and a.asset_type == AssetType.STOCK]
            if not stocks:
                continue
            tm = sum(self._market_cap.get(s, 0) for s in stocks)
            wp = 0.0
            for s in stocks:
                mc = self._market_cap.get(s, 0)
                pv = self._prev_close.get(s, self._prices.get(s, 1))
                cr = self._prices.get(s, pv)
                wp += ((cr - pv) / pv if pv > 0 else 0) * mc
            ap = wp / tm if tm > 0 else 0
            ts = max(stocks, key=lambda s: self._prices.get(s, 0))
            ws = min(stocks, key=lambda s: self._prices.get(s, 0))
            sd[sector] = {
                "name": sector, "performance": round(ap, 4), "performance_pct": round(ap * 100, 2),
                "num_stocks": len(stocks), "total_market_cap": round(tm, 2),
                "top_stock": ts, "top_stock_perf": round(
                    ((self._prices.get(ts, 0) - self._prev_close.get(ts, 1)) /
                     self._prev_close.get(ts, 1)) * 100, 2),
                "worst_stock": ws, "worst_stock_perf": round(
                    ((self._prices.get(ws, 0) - self._prev_close.get(ws, 1)) /
                     self._prev_close.get(ws, 1)) * 100, 2),
                "avg_volume": round(sum(self._day_volume.get(s, 0) for s in stocks) / len(stocks), 0)}
        return sd

    def get_market_status(self) -> Dict[str, Any]:
        now = datetime.now()
        h, m, wd = now.hour, now.minute, now.weekday()
        if wd >= 5:
            st = MarketState.CLOSED
        elif (h == 9 and m >= 30) or (10 <= h < 16) or (h == 16 and m == 0):
            st = MarketState.REGULAR
        elif 4 <= h < 9 or (h == 9 and m < 30):
            st = MarketState.PRE_MARKET
        else:
            st = MarketState.AFTER_HOURS
        return {"us_equity": st.value, "crypto": "open", "forex": "open",
                "commodities": st.value, "current_time": now.strftime("%Y-%m-%d %H:%M:%S"),
                "pre_market_active": st == MarketState.PRE_MARKET,
                "after_hours_active": st == MarketState.AFTER_HOURS,
                "regular_session": st == MarketState.REGULAR}

    def get_top_gainers(self, limit: int = 10) -> List[Dict[str, Any]]:
        g = []
        for sym in self._prices:
            pv = self._prev_close.get(sym, self._prices[sym])
            cr = self._prices[sym]
            if pv <= 0:
                continue
            cp = (cr - pv) / pv * 100
            g.append({"symbol": sym, "name": self._assets[sym].name,
                       "asset_type": self._assets[sym].asset_type.value,
                       "price": round(cr, 4), "change": round(cr - pv, 4),
                       "change_pct": round(cp, 2),
                       "volume": round(self._day_volume.get(sym, 0), 0),
                       "market_cap": self._market_cap.get(sym, 0)})
        g.sort(key=lambda x: x["change_pct"], reverse=True)
        return g[:limit]

    def get_top_losers(self, limit: int = 10) -> List[Dict[str, Any]]:
        g = self.get_top_gainers(limit=9999)
        g.sort(key=lambda x: x["change_pct"])
        return g[:limit]

    def get_most_active(self, limit: int = 10) -> List[Dict[str, Any]]:
        a = []
        for sym in self._prices:
            v = self._day_volume.get(sym, 0)
            if v <= 0:
                continue
            pv = self._prev_close.get(sym, self._prices[sym])
            cr = self._prices[sym]
            cp = ((cr - pv) / pv * 100) if pv > 0 else 0
            av = self._avg_volume.get(sym, 1e6)
            a.append({"symbol": sym, "name": self._assets[sym].name,
                       "asset_type": self._assets[sym].asset_type.value,
                       "price": round(cr, 4), "change_pct": round(cp, 2),
                       "volume": round(v, 0), "avg_volume": round(av, 0),
                       "relative_volume": round(v / av, 2) if av > 0 else 0,
                       "market_cap": self._market_cap.get(sym, 0)})
        a.sort(key=lambda x: x["volume"], reverse=True)
        return a[:limit]

    def scan_market(self, filters: Optional[Dict[str, Any]] = None) -> List[Dict[str, Any]]:
        r = []
        for sym in self._prices:
            a = self._assets[sym]
            pv = self._prev_close.get(sym, self._prices[sym])
            cr = self._prices[sym]
            if pv <= 0:
                continue
            cp = (cr - pv) / pv * 100
            v = self._day_volume.get(sym, 0)
            av = self._avg_volume.get(sym, 1e6)
            mc = self._market_cap.get(sym, 0)
            pe = self._pe_ratio.get(sym, 0)
            e = {"symbol": sym, "name": a.name, "asset_type": a.asset_type.value,
                 "sector": a.sector, "price": round(cr, 4), "change_pct": round(cp, 2),
                 "volume": round(v, 0), "relative_volume": round(v / av, 2) if av > 0 else 0,
                 "market_cap": round(mc, 0), "pe_ratio": round(pe, 2),
                 "dividend_yield": round(self._dividend_yield.get(sym, 0) * 100, 2),
                 "beta": self._beta.get(sym, 1)}
            if filters is None:
                r.append(e)
                continue
            ok = True
            if "asset_type" in filters and a.asset_type.value != filters["asset_type"]:
                ok = False
            if "sector" in filters and a.sector != filters["sector"]:
                ok = False
            if "min_price" in filters and cr < filters["min_price"]:
                ok = False
            if "max_price" in filters and cr > filters["max_price"]:
                ok = False
            if "min_change_pct" in filters and cp < filters["min_change_pct"]:
                ok = False
            if "max_change_pct" in filters and cp > filters["max_change_pct"]:
                ok = False
            if "min_volume" in filters and v < filters["min_volume"]:
                ok = False
            if "min_market_cap" in filters and mc < filters["min_market_cap"]:
                ok = False
            if "min_pe" in filters and (pe <= 0 or pe < filters["min_pe"]):
                ok = False
            if "max_pe" in filters and (pe <= 0 or pe > filters["max_pe"]):
                ok = False
            if "min_dividend_yield" in filters and self._dividend_yield.get(sym, 0) * 100 < filters["min_dividend_yield"]:
                ok = False
            if ok:
                r.append(e)
        r.sort(key=lambda x: x["change_pct"], reverse=True)
        return r
    def get_market_heatmap(self) -> Dict[str, Dict[str, Any]]:
        hm: Dict[str, Dict[str, Any]] = {}
        for sector in SECTORS:
            stocks = [s for s, a in self._assets.items() if a.sector == sector and a.asset_type == AssetType.STOCK]
            items = []
            tm = 0
            for sym in stocks:
                mc = self._market_cap.get(sym, 0)
                tm += mc
                pv = self._prev_close.get(sym, self._prices.get(sym, 1))
                cr = self._prices.get(sym, pv)
                cp = ((cr - pv) / pv * 100) if pv > 0 else 0
                items.append({"symbol": sym, "name": self._assets[sym].name,
                              "price": round(cr, 4), "change_pct": round(cp, 2),
                              "market_cap": mc, "weight": round(mc / tm, 4) if tm > 0 else 0})
            items.sort(key=lambda x: x["market_cap"], reverse=True)
            tp = sum(it["change_pct"] * it["weight"] for it in items) if items else 0
            hm[sector] = {"sector": sector, "performance_pct": round(tp, 2),
                          "num_stocks": len(items), "total_market_cap": round(tm, 0),
                          "stocks": items[:20]}
        return hm

    def get_correlation_matrix(self, symbols: List[str]) -> Dict[str, Any]:
        valid = [s for s in symbols if s in self._prices]
        if len(valid) < 2:
            return {"symbols": valid, "matrix": {}, "error": "Need at least 2 symbols"}
        rm: Dict[str, List[float]] = {}
        for sym in valid:
            h = self.get_historical(sym, "1d", 60)
            rets = []
            for i in range(1, len(h)):
                if h[i - 1].close > 0:
                    rets.append((h[i].close - h[i - 1].close) / h[i - 1].close)
            rm[sym] = rets
        ml = min(len(v) for v in rm.values()) if rm else 0
        for sym in valid:
            rm[sym] = rm[sym][:ml]
        mat: Dict[str, Dict[str, float]] = {}
        for s1 in valid:
            mat[s1] = {}
            for s2 in valid:
                if s1 == s2:
                    mat[s1][s2] = 1.0
                    continue
                r1, r2 = rm[s1], rm[s2]
                if len(r1) < 2:
                    mat[s1][s2] = 0.0
                    continue
                m1 = sum(r1) / len(r1)
                m2 = sum(r2) / len(r2)
                v1 = sum((r - m1) ** 2 for r in r1) / (len(r1) - 1)
                v2 = sum((r - m2) ** 2 for r in r2) / (len(r2) - 1)
                if v1 == 0 or v2 == 0:
                    mat[s1][s2] = 0.0
                    continue
                cov = sum((r1[i] - m1) * (r2[i] - m2) for i in range(len(r1))) / (len(r1) - 1)
                mat[s1][s2] = round(self._clamp(cov / (math.sqrt(v1) * math.sqrt(v2)), -1.0, 1.0), 4)
        return {"symbols": valid, "matrix": mat, "period": "60d", "sample_size": ml}

    def generate_tick(self, symbol: str) -> Optional[TickData]:
        if symbol not in self._prices:
            return None
        p = self._prices[symbol]
        a = self._assets[symbol]
        t = a.tick_size
        v = a.base_volatility
        dt = self._rng.uniform(0.0001, 0.001)
        np = self._gbm(p, 0.0, v, dt)
        np = self._rnd(np, symbol)
        self._prices[symbol] = np
        hs = t * self._rng.uniform(0.5, 4.0)
        bid, ask = np - hs, np + hs
        vd = self._rng.uniform(10, 10000)
        self._day_volume[symbol] = self._day_volume.get(symbol, 0) + vd
        if np > self._day_high.get(symbol, 0):
            self._day_high[symbol] = np
        if np < self._day_low.get(symbol, float("inf")):
            self._day_low[symbol] = np
        return TickData(symbol=symbol, timestamp=self._now(), price=np,
                        bid=round(bid, 6), ask=round(ask, 6), spread=round(ask - bid, 6),
                        volume=round(vd, 0), bid_size=round(self._rng.uniform(100, 50000), 0),
                        ask_size=round(self._rng.uniform(100, 50000), 0),
                        trade_size=round(self._rng.uniform(1, 5000), 0),
                        trade_side="buy" if np >= p else "sell",
                        tick_type=self._rng.choice(["trade", "bid_update", "ask_update", "trade", "trade"]))

    def simulate_market_move(self) -> Dict[str, Any]:
        mkt_ret = self._rng.gauss(0.0001, 0.003)
        sr = {s: self._rng.gauss(0.0, 0.005) for s in SECTORS}
        moved = 0
        tam = 0.0
        for sym in self._prices:
            a = self._assets[sym]
            bv = self._volatility.get(sym, 0.2)
            sret = sr.get(a.sector, 0)
            b = self._beta.get(sym, 1.0) if a.asset_type == AssetType.STOCK else 1.0
            mom = self._momentum.get(sym, 0)
            mp = self._mean_prices.get(sym, self._prices[sym])
            p = self._prices[sym]
            mr = -0.05 * (p - mp) / mp if mp > 0 else 0
            mc = mkt_ret * (0.1 if a.asset_type == AssetType.FOREX else 0.5 if a.asset_type == AssetType.CRYPTO else b)
            iv = bv * self._rng.uniform(0.005, 0.025)
            dm = mc + sret * 0.3 + mr + mom * 0.1 + iv * self._rng.gauss(0, 1)
            if a.asset_type == AssetType.FOREX:
                dm = self._clamp(dm, -0.015, 0.015)
            elif a.asset_type == AssetType.CRYPTO:
                dm = self._clamp(dm, -0.08, 0.08)
            elif a.asset_type == AssetType.COMMODITY:
                dm = self._clamp(dm, -0.04, 0.04)
            else:
                dm = self._clamp(dm, -0.06, 0.06)
            np = self._rnd(p * (1 + dm), sym)
            self._prices[sym] = np
            self._momentum[sym] = mom * 0.85 + dm * 0.15
            if np > self._day_high.get(sym, 0):
                self._day_high[sym] = np
            if np < self._day_low.get(sym, float("inf")):
                self._day_low[sym] = np
            self._day_volume[sym] = self._day_volume.get(sym, 0) + self._avg_volume.get(sym, 1e6) * self._rng.uniform(0.0001, 0.002)
            if np > self._week52_high.get(sym, 0):
                self._week52_high[sym] = np
            if np < self._week52_low.get(sym, float("inf")):
                self._week52_low[sym] = np
            moved += 1
            tam += abs(dm)
        self._vix_level = self._clamp(
            self._vix_level * (1 + self._rng.gauss(0, 0.01)) + tam / max(moved, 1) * 100, 8.0, 80.0)
        self._fear_greed = self._clamp(
            self._fear_greed + int(self._rng.gauss(0, 3) - mkt_ret * 500), 0, 100)
        self._breadth_adv = self._rng.randint(1500, 3000)
        self._breadth_dec = self._rng.randint(1200, 2500)
        self._breadth_unc = self._rng.randint(100, 400)
        for s in SECTORS:
            st = [sy for sy, a in self._assets.items() if a.sector == s]
            if st:
                self._sector_perf[s] = round(self._rng.uniform(-0.02, 0.02), 4)
        return {"market_return": round(mkt_ret, 6), "symbols_moved": moved,
                "avg_abs_move": round(tam / max(moved, 1), 6),
                "vix": round(self._vix_level, 2), "fear_greed": self._fear_greed,
                "timestamp": self._now()}
    def get_fear_greed_index(self) -> Dict[str, Any]:
        labels = {(0,25):"Extreme Fear",(25,45):"Fear",(45,55):"Neutral",(55,75):"Greed",(75,101):"Extreme Greed"}
        lbl = "Neutral"
        for (lo, hi), lb in labels.items():
            if lo <= self._fear_greed < hi:
                lbl = lb
                break
        ms = self._clamp(self._fear_greed + self._rng.randint(-10, 10), 0, 100)
        sh = self._clamp(100 - self._fear_greed + self._rng.randint(-10, 10), 0, 100)
        vs = self._clamp(100 - int(self._vix_level * 4), 0, 100)
        br = self._clamp(int(self._breadth_adv / max(self._breadth_adv + self._breadth_dec, 1) * 100), 0, 100)
        pc = self._clamp(self._fear_greed + self._rng.randint(-15, 15), 0, 100)
        return {"value": self._fear_greed, "label": lbl, "timestamp": datetime.now().isoformat(),
                "components": {"momentum": round(ms, 1), "market_volume": round(br, 1),
                               "put_call_options": round(pc, 1), "market_breadth": round(br, 1),
                               "vix_level": round(vs, 1), "safe_haven_demand": round(sh, 1)}}

    def get_market_breadth(self) -> Dict[str, Any]:
        adv, dec, unc = self._breadth_adv, self._breadth_dec, self._breadth_unc
        total = adv + dec + unc
        ratio = adv / dec if dec > 0 else 1.0
        nh = self._rng.randint(20, 120)
        nl = self._rng.randint(10, 80)
        uv = sum(self._day_volume.get(s, 0) for s in self._prices
                 if self._prices[s] > self._prev_close.get(s, self._prices[s]))
        dv = sum(self._day_volume.get(s, 0) for s in self._prices
                 if self._prices[s] < self._prev_close.get(s, self._prices[s]))
        return {"advancing": adv, "declining": dec, "unchanged": unc, "total": total,
                "advance_decline_ratio": round(ratio, 2), "advance_decline_line": adv - dec,
                "new_highs": nh, "new_lows": nl,
                "up_volume": round(uv, 0), "down_volume": round(dv, 0),
                "up_down_volume_ratio": round(uv / dv, 2) if dv > 0 else 1.0,
                "percent_advancing": round(adv / total * 100, 1) if total > 0 else 0,
                "percent_declining": round(dec / total * 100, 1) if total > 0 else 0,
                "mcclellan_oscillator": round(self._rng.uniform(-80, 80), 2),
                "mcclellan_summation_index": round(self._rng.uniform(-500, 500), 2)}

    def get_vix(self) -> Dict[str, Any]:
        v = self._vix_level
        v9 = round(v * self._rng.uniform(0.85, 1.05), 2)
        v3m = round(v * self._rng.uniform(0.95, 1.10), 2)
        v6m = round(v * self._rng.uniform(1.0, 1.15), 2)
        pctl = round((v / 80) * 100, 1)
        reg = "Low Volatility" if v < 15 else ("Moderate" if v < 25 else ("High" if v < 35 else "Extreme"))
        return {"vix": round(v, 2), "vix_9d": v9, "vix_3m": v3m, "vix_6m": v6m,
                "historical_average": 19.5, "percentile": pctl, "regime": reg,
                "skew_index": round(self._rng.uniform(115, 155), 2),
                "put_call_ratio": round(self._rng.uniform(0.6, 1.4), 2),
                "vvix": round(v * self._rng.uniform(1.8, 2.5), 2),
                "term_structure": "contango" if v3m > v else "backwardation",
                "timestamp": datetime.now().isoformat()}

    def get_earnings_calendar(self, days_ahead: int = 30) -> List[Dict[str, Any]]:
        now = datetime.now()
        cut = now + timedelta(days=days_ahead)
        res = []
        for e in self._earnings_data:
            try:
                rd = datetime.strptime(e["report_date"], "%Y-%m-%d")
            except (ValueError, TypeError):
                continue
            if now <= rd <= cut:
                ec = dict(e)
                if ec["symbol"] in self._prices:
                    ec["current_price"] = round(self._prices[ec["symbol"]], 4)
                    pv = self._prev_close.get(ec["symbol"], ec["current_price"])
                    ec["price_change_pct"] = round((ec["current_price"] - pv) / pv * 100, 2) if pv > 0 else 0
                res.append(ec)
        return res

    def get_economic_calendar(self, days_ahead: int = 30) -> List[Dict[str, Any]]:
        now = datetime.now()
        cut = now + timedelta(days=days_ahead)
        res = []
        for e in self._econ_data:
            try:
                ed = datetime.strptime(e["date"], "%Y-%m-%d")
            except (ValueError, TypeError):
                continue
            if now <= ed <= cut:
                ec = dict(e)
                ec["days_until"] = (ed - now).days
                ec["surprise"] = None
                if ec["previous"] is not None and ec["forecast"] is not None:
                    ec["expected_market_impact"] = round(abs(ec["forecast"] - ec["previous"]) * 0.01 * 100, 3)
                res.append(ec)
        return res
    def get_insider_trades(self, symbol: str) -> List[Dict[str, Any]]:
        if symbol not in self._prices:
            return []
        p = self._prices[symbol]
        names = ["John Smith CEO","Jane Doe CFO","Michael Chen COO","Sarah Williams CTO",
                 "Robert Johnson VP","Emily Davis Director","David Wilson SVP",
                 "Lisa Anderson EVP","James Brown Director","Patricia Taylor CFO",
                 "Thomas Moore General Counsel","Jennifer White VP","Mark Lee Director",
                 "Susan Harris CEO","Kevin Clark President"]
        titles = ["CEO","CFO","COO","CTO","Director","VP","SVP","EVP","General Counsel","President"]
        trades = []
        now = datetime.now()
        for _ in range(self._rng.randint(3, 12)):
            da = self._rng.randint(1, 90)
            td = (now - timedelta(days=da)).strftime("%Y-%m-%d")
            sh = self._rng.randint(100, 25000)
            pv = p * (1 + self._rng.uniform(-0.05, 0.05))
            ib = self._rng.random() > 0.4
            trades.append({"date": td, "insider": self._rng.choice(names),
                           "title": self._rng.choice(titles),
                           "transaction_type": "Purchase" if ib else "Sale",
                           "shares": sh, "price": round(pv, 2),
                           "total_value": round(sh * pv, 2),
                           "shares_owned_after": self._rng.randint(5000, 500000),
                           "filing_date": (now - timedelta(days=max(0, da - 2))).strftime("%Y-%m-%d")})
        trades.sort(key=lambda x: x["date"], reverse=True)
        return trades

    def get_institutional_holdings(self, symbol: str) -> Dict[str, Any]:
        if symbol not in self._prices:
            return {}
        p = self._prices[symbol]
        so = self._shares_outstanding.get(symbol, 1e9)
        insts = ["Vanguard Group","BlackRock Inc.","State Street Corp.","Fidelity Investments",
                 "Capital Research","Berkshire Hathaway","JP Morgan Asset Management",
                 "Wellington Management","Invesco Ltd.","Geode Capital","T. Rowe Price",
                 "Northern Trust","Millennium Management","Citadel Advisors","Two Sigma",
                 "Bridgewater Associates","D.E. Shaw","Point72 Asset Management",
                 "AQR Capital","Coatue Management","ARK Invest","Tiger Global",
                 "Sequoia Capital","Dodge & Cox","Franklin Templeton"]
        holdings = []
        rem = so * self._rng.uniform(0.55, 0.72)
        for inst in insts:
            if rem <= 0:
                break
            pct = self._rng.uniform(0.02, 0.15)
            sh = min(int(rem * pct), int(rem))
            if sh < 1000:
                break
            rem -= sh
            cs = int(sh * self._rng.uniform(-0.10, 0.15))
            holdings.append({"institution": inst, "shares": sh,
                             "market_value": round(sh * p, 2),
                             "percent_of_portfolio": round(self._rng.uniform(0.1, 8.0), 2),
                             "percent_of_float": round(sh / so * 100, 2) if so > 0 else 0,
                             "change_shares": cs, "change_percent": round(cs / sh * 100, 2) if sh > 0 else 0,
                             "change_direction": "increased" if cs > 0 else "decreased",
                             "reporting_quarter": self._rng.choice(["Q1 2026","Q4 2025","Q3 2025","Q2 2025"]),
                             "position_type": "long"})
        holdings.sort(key=lambda x: x["shares"], reverse=True)
        th = sum(h["shares"] for h in holdings)
        return {"symbol": symbol, "total_institutional_shares": th,
                "percent_institutionally_held": round(th / so * 100, 2) if so > 0 else 0,
                "num_institutions": len(holdings), "holdings": holdings}

    def get_short_interest(self, symbol: str) -> Dict[str, Any]:
        if symbol not in self._prices:
            return {}
        p = self._prices[symbol]
        av = self._avg_volume.get(symbol, 1e6)
        so = self._shares_outstanding.get(symbol, 1e9)
        si = int(so * self._rng.uniform(0.02, 0.25))
        fs = so * self._rng.uniform(0.7, 0.95)
        scp = round(self._rng.uniform(-0.20, 0.25), 4)
        return {"symbol": symbol, "short_interest_shares": si,
                "short_interest_ratio": round(si / so * 100, 2) if so > 0 else 0,
                "float_shares": round(fs, 0),
                "short_percent_of_float": round(si / fs * 100, 2) if fs > 0 else 0,
                "days_to_cover": round(av / (si / self._rng.uniform(5, 25)) if av > 0 else 0, 1),
                "short_interest_change_pct": round(scp * 100, 2),
                "previous_short_interest": int(si / (1 + scp)),
                "report_date": (datetime.now() - timedelta(days=self._rng.randint(5, 20))).strftime("%Y-%m-%d"),
                "settlement_date": (datetime.now() + timedelta(days=self._rng.randint(1, 5))).strftime("%Y-%m-%d"),
                "cost_to_borrow": round(self._rng.uniform(0.3, 15.0), 2),
                "utilization": round(self._rng.uniform(40, 99), 1),
                "shares_lent": round(si * self._rng.uniform(0.8, 1.0), 0),
                "days_until_next_report": self._rng.randint(5, 30)}

    def get_analyst_ratings(self, symbol: str) -> Dict[str, Any]:
        if symbol not in self._prices:
            return {}
        p = self._prices[symbol]
        ta = self._rng.randint(15, 45)
        sb = self._rng.randint(2, int(ta * 0.35))
        buy = self._rng.randint(2, int(ta * 0.30))
        sl = max(1, self._rng.randint(1, max(1, int(ta * 0.1))))
        hold = max(1, ta - sb - buy - sl)
        sc = (sb * 5 + buy * 4 + hold * 3 + sl * 2) / ta
        cm = {(4.2,5.1):"Strong Buy",(3.5,4.2):"Buy",(2.8,3.5):"Hold",(2.0,2.8):"Sell",(1.0,2.0):"Strong Sell"}
        cons = "Hold"
        for (lo, hi), lb in cm.items():
            if lo <= sc < hi:
                cons = lb
                break
        firms = ["Goldman Sachs","J.P. Morgan","Morgan Stanley","Bank of America","Citigroup",
                 "Barclays","Deutsche Bank","UBS","Wells Fargo","Bernstein","Jefferies",
                 "Cantor Fitzgerald","Raymond James","Stifel","Needham","Wedbush",
                 "Oppenheimer","Piper Sandler","Benchmark","D.A. Davidson"]
        ratings = []
        for inst in firms[:ta]:
            act = self._rng.choice(["Maintains Buy","Maintains Hold","Maintains Sell",
                                    "Upgrades to Buy","Downgrades to Hold",
                                    "Initiates with Buy","Initiates with Hold",
                                    "Reiterates Buy","Reiterates Hold"])
            tgt = round(p * self._rng.uniform(0.80, 1.40), 2)
            dt = (datetime.now() - timedelta(days=self._rng.randint(1, 90))).strftime("%Y-%m-%d")
            ratings.append({"firm": inst, "rating": act, "price_target": tgt, "date": dt,
                            "analyst": f"{self._rng.choice(['Michael','Sarah','David','Lisa','James'])} "
                                      f"{self._rng.choice(['Smith','Chen','Williams','Brown','Davis'])}",
                            "confidence": round(self._rng.uniform(0.6, 0.95), 2)})
        at = sum(r["price_target"] for r in ratings) / len(ratings) if ratings else p
        ht = max((r["price_target"] for r in ratings), default=p)
        lt = min((r["price_target"] for r in ratings), default=p)
        return {"symbol": symbol, "consensus": cons, "total_analysts": ta,
                "strong_buy": sb, "buy": buy, "hold": hold, "sell": sl, "strong_sell": 0,
                "average_rating": round(sc, 2), "average_price_target": round(at, 2),
                "high_price_target": round(ht, 2), "low_price_target": round(lt, 2),
                "price_target_upside": round((at - p) / p * 100, 2) if p > 0 else 0,
                "recent_ratings": ratings[:15]}
    def get_dividend_history(self, symbol: str) -> List[Dict[str, Any]]:
        if symbol not in self._prices:
            return []
        p = self._prices[symbol]
        dy = self._dividend_yield.get(symbol, 0)
        if dy <= 0:
            return []
        ad = p * dy
        freq = self._rng.choice(["quarterly", "monthly"])
        dpp = ad / 4 if freq == "quarterly" else ad / 12
        hist = []
        now = datetime.now()
        pays = 16 if freq == "quarterly" else 36
        for i in range(pays):
            ps = now - timedelta(days=int(i * (90 if freq == "quarterly" else 30)))
            ed = ps - timedelta(days=self._rng.randint(10, 25))
            pd2 = ps + timedelta(days=self._rng.randint(5, 20))
            g = 1 + self._rng.uniform(0.005, 0.03)
            av = dpp * (g ** i)
            hist.append({"ex_date": ed.strftime("%Y-%m-%d"), "pay_date": pd2.strftime("%Y-%m-%d"),
                         "dividend_per_share": round(av, 4), "dividend_yield": round(av / p * 100, 4) if p > 0 else 0,
                         "frequency": freq, "annual_rate": round(ad, 4), "type": "regular",
                         "currency": self._assets[symbol].currency, "is_special": False,
                         "record_date": (ed - timedelta(days=2)).strftime("%Y-%m-%d"),
                         "declaration_date": (ed - timedelta(days=self._rng.randint(14, 45))).strftime("%Y-%m-%d")})
        return hist

    def get_splits_history(self, symbol: str) -> List[Dict[str, Any]]:
        if symbol not in self._prices:
            return []
        splits = []
        now = datetime.now()
        ns = self._rng.choices([0, 1, 2, 3], weights=[50, 30, 15, 5])[0]
        ratios = [(2,1),(3,1),(3,2),(4,1),(5,1),(10,1),(20,1),(5,2)]
        for _ in range(ns):
            r = self._rng.choice(ratios)
            da = self._rng.randint(180, 3650)
            sd = (now - timedelta(days=da)).strftime("%Y-%m-%d")
            pb = self._prices[symbol] * (r[0] / r[1]) * self._rng.uniform(0.8, 1.5)
            splits.append({"date": sd, "ratio": f"{r[0]}:{r[1]}",
                           "ratio_from": r[0], "ratio_to": r[1],
                           "price_before_split": round(pb, 2),
                           "price_after_split": round(pb * r[1] / r[0], 2),
                           "type": "forward" if r[0] > r[1] else "reverse",
                           "factor": round(r[1] / r[0], 4)})
        splits.sort(key=lambda x: x["date"], reverse=True)
        return splits

    def get_options_chain(self, symbol: str) -> Dict[str, Any]:
        if symbol not in self._prices:
            return {}
        p = self._prices[symbol]
        vol = self._volatility.get(symbol, 0.25)
        r = 0.05
        now = datetime.now()
        exps = [(now + timedelta(days=d)).strftime("%Y-%m-%d") for d in [7,14,30,45,60,90,120,180,270,365]]
        chain = {"underlying": symbol, "underlying_price": round(p, 4),
                 "total_implied_volatility": round(vol * 100, 2),
                 "max_call_oi": 0, "max_put_oi": 0, "put_call_ratio": 0,
                 "total_call_volume": 0, "total_put_volume": 0, "expiries": {}}
        tcv, tpv, tco, tpo = 0, 0, 0, 0
        for es in exps:
            ed = datetime.strptime(es, "%Y-%m-%d")
            t = max((ed - now).days / 365.0, 1 / 365)
            eiv = vol * (1 + self._rng.uniform(-0.1, 0.3))
            ns = self._rng.randint(10, 20)
            sr = p * 0.30
            step = (sr * 2) / ns
            strikes = [round(p - sr + step * j, 2) for j in range(ns + 1)]
            calls, puts = [], []
            for k in strikes:
                cg = self._bs_greeks(p, k, t, r, eiv, "call")
                pg = self._bs_greeks(p, k, t, r, eiv, "put")
                coi = max(0, int(self._rng.gauss(5000, 3000) * math.exp(-0.5 * (k - p) ** 2 / (p * 0.1) ** 2)))
                poi = max(0, int(self._rng.gauss(5000, 3000) * math.exp(-0.5 * (k - p) ** 2 / (p * 0.1) ** 2)))
                cv = max(0, int(coi * self._rng.uniform(0.05, 0.3)))
                pv2 = max(0, int(poi * self._rng.uniform(0.05, 0.3)))
                tcv += cv; tpv += pv2; tco += coi; tpo += poi
                cs = cg["price"] * self._rng.uniform(0.01, 0.05)
                ps2 = pg["price"] * self._rng.uniform(0.01, 0.05)
                ci = max(p - k, 0)
                pi2 = max(k - p, 0)
                calls.append({"symbol": f"{symbol}_{es}_C_{k:.2f}", "strike": k, "expiry": es,
                              "bid": round(max(cg["price"] - cs, 0.01), 4), "ask": round(cg["price"] + cs, 4),
                              "mid": round(cg["price"], 4),
                              "last": round(cg["price"] * (1 + self._rng.uniform(-0.05, 0.05)), 4),
                              "volume": cv, "open_interest": coi, "implied_volatility": round(eiv, 4),
                              "delta": round(cg["delta"], 4), "gamma": round(cg["gamma"], 6),
                              "theta": round(cg["theta"], 4), "vega": round(cg["vega"], 4),
                              "rho": round(cg["rho"], 4), "intrinsic_value": round(ci, 4),
                              "time_value": round(max(cg["price"] - ci, 0), 4),
                              "moneyness": round(p / k, 4)})
                puts.append({"symbol": f"{symbol}_{es}_P_{k:.2f}", "strike": k, "expiry": es,
                             "bid": round(max(pg["price"] - ps2, 0.01), 4), "ask": round(pg["price"] + ps2, 4),
                             "mid": round(pg["price"], 4),
                             "last": round(pg["price"] * (1 + self._rng.uniform(-0.05, 0.05)), 4),
                             "volume": pv2, "open_interest": poi, "implied_volatility": round(eiv, 4),
                             "delta": round(pg["delta"], 4), "gamma": round(pg["gamma"], 6),
                             "theta": round(pg["theta"], 4), "vega": round(pg["vega"], 4),
                             "rho": round(pg["rho"], 4), "intrinsic_value": round(pi2, 4),
                             "time_value": round(max(pg["price"] - pi2, 0), 4),
                             "moneyness": round(k / p, 4)})
            chain["expiries"][es] = {"calls": calls, "puts": puts,
                                     "implied_volatility": round(eiv, 4),
                                     "days_to_expiry": (ed - now).days,
                                     "total_call_volume": sum(c["volume"] for c in calls),
                                     "total_put_volume": sum(put["volume"] for put in puts),
                                     "put_call_oi_ratio": round(
                                         sum(put["open_interest"] for put in puts) / max(sum(c["open_interest"] for c in calls), 1), 2),
                                     "max_pain": round(p * (1 + self._rng.uniform(-0.02, 0.02)), 2)}
        chain["total_call_volume"] = tcv
        chain["total_put_volume"] = tpv
        chain["max_call_oi"] = tco
        chain["max_put_oi"] = tpo
        chain["put_call_ratio"] = round(tpv / max(tcv, 1), 2)
        return chain

    def get_crypto_funding_rate(self, symbol: str) -> Dict[str, Any]:
        if symbol not in self._prices:
            return {}
        a = self._assets.get(symbol)
        if not a or a.asset_type != AssetType.CRYPTO:
            return {"error": "Not a crypto asset"}
        fr = round(self._rng.uniform(-0.001, 0.003), 6)
        price = self._prices[symbol]
        oi = round(self._rng.uniform(1e8, 5e10), 0)
        return {"symbol": symbol, "funding_rate": fr, "funding_rate_pct": round(fr * 100, 4),
                "next_funding_time": (datetime.now() + timedelta(hours=self._rng.randint(1, 8))).strftime("%Y-%m-%d %H:%M:%S"),
                "mark_price": round(price * (1 + self._rng.uniform(-0.002, 0.002)), 4),
                "index_price": round(price, 4),
                "open_interest": oi,
                "predicted_rate": round(fr * self._rng.uniform(0.8, 1.5), 6),
                "annualized_rate": round(fr * 3 * 365 * 100, 2),
                "method": "PCA_8H" if self._rng.random() > 0.5 else "Triangular"}

    def get_forex_swap_rates(self, pair: str) -> Dict[str, Any]:
        if pair not in self._prices:
            return {}
        base = round(self._rng.uniform(-0.5, 5.5), 4)
        quote = round(self._rng.uniform(-0.5, 5.5), 4)
        spread = round(self._rng.uniform(0.1, 2.0), 4)
        return {"pair": pair, "base_currency_swap_rate": base, "quote_currency_swap_rate": quote,
                "swap_long": round(base - spread, 4), "swap_short": round(quote - spread, 4),
                "swap_spread": round(spread, 4), "rollover_time": "00:00 UTC",
                "triple_swap_day": self._rng.choice(["Wednesday", "Friday"]),
                "margin_requirement": round(self._rng.uniform(1, 10), 2),
                "carry_trade_yield": round(max(base, 0) - max(quote, 0), 4),
                "forward_points": round(self._rng.uniform(-50, 50) / 10000, 6)}

    def get_commodity_futures_curve(self, commodity: str) -> Dict[str, Any]:
        if commodity not in self._prices:
            return {}
        spot = self._prices[commodity]
        a = self._assets[commodity]
        months = ["Front Month", "M+1", "M+2", "M+3", "M+6", "M+9", "M+12", "M+18", "M+24"]
        is_contango = self._rng.random() > 0.4
        curve = []
        for i, m in enumerate(months):
            offset = (i * self._rng.uniform(0.001, 0.005)) * (1 if is_contango else -1)
            fp = round(spot * (1 + offset), 4)
            oi = round(self._rng.uniform(50000, 2000000), 0)
            vol = round(self._rng.uniform(1000, 500000), 0)
            curve.append({"contract": m, "month_offset": i, "price": fp,
                          "change_pct": round(offset * 100, 4),
                          "open_interest": oi, "volume": vol,
                          "basis": round(fp - spot, 4),
                          "basis_pct": round((fp - spot) / spot * 100, 4) if spot > 0 else 0,
                          "roll_yield": round(-offset * 100, 4)})
        return {"commodity": commodity, "commodity_name": a.name,
                "spot_price": round(spot, 4),
                "curve_type": "contango" if is_contango else "backwardation",
                "front_month_basis": round(curve[0]["basis"], 4) if curve else 0,
                "annualized_basis": round(
                    (curve[-1]["price"] / spot - 1) * 100, 4) if curve and spot > 0 else 0,
                "term_structure": curve,
                "timestamp": datetime.now().isoformat()}
