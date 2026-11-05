"""Universe — 300+ tracked symbols across US equities, crypto, FX, ETFs/indices, and commodities.

Pure metadata (no live data fetch here). Lookups are case-insensitive.

Sectors follow GICS for equities and a custom taxonomy for crypto/FX/commodities.
"""
# AUTO-DOCUMENTATION: logical comments: src/universe/symbols.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional, Iterable


ASSET_CLASSES = ("equity", "crypto", "fx", "etf", "commodity", "index")


# Purpose: Define the class `Sector` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Sector:
    TECHNOLOGY = "Technology"
    FINANCIALS = "Financials"
    HEALTHCARE = "Health Care"
    ENERGY = "Energy"
    CONSUMER_DISC = "Consumer Discretionary"
    CONSUMER_STAPLES = "Consumer Staples"
    INDUSTRIALS = "Industrials"
    MATERIALS = "Materials"
    UTILITIES = "Utilities"
    REAL_ESTATE = "Real Estate"
    COMMUNICATION = "Communication Services"
    CRYPTO = "Cryptocurrency"
    FX_MAJOR = "FX — Major"
    FX_MINOR = "FX — Minor"
    COMMODITY_METAL = "Commodity — Metals"
    COMMODITY_ENERGY = "Commodity — Energy"
    COMMODITY_AGRI = "Commodity — Agriculture"
    ETF_BOND = "ETF — Bond"
    ETF_EQUITY = "ETF — Equity"
    ETF_COMMODITY = "ETF — Commodity"
    ETF_INTL = "ETF — International"
    INDEX = "Index"


# Purpose: Define the class `SymbolMeta` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass(frozen=True)
class SymbolMeta:
    symbol: str
    name: str
    asset_class: str
    sector: str
    exchange: str = ""
    tags: tuple = ()


# Catalog of 300+ symbols — each tuple is (symbol, name, sector, exchange, *tags)
_RAW: List[tuple] = [
    # ─── US EQUITIES (S&P 100 core + sector reps = 110) ─────────────────────
    ("AAPL", "Apple Inc.",                Sector.TECHNOLOGY,    "NASDAQ", "mega_cap"),
    ("MSFT", "Microsoft Corp.",           Sector.TECHNOLOGY,    "NASDAQ", "mega_cap"),
    ("GOOGL","Alphabet Inc. Class A",     Sector.COMMUNICATION, "NASDAQ", "mega_cap"),
    ("AMZN", "Amazon.com Inc.",           Sector.CONSUMER_DISC, "NASDAQ", "mega_cap"),
    ("NVDA", "NVIDIA Corp.",              Sector.TECHNOLOGY,    "NASDAQ", "mega_cap", "ai"),
    ("META", "Meta Platforms Inc.",       Sector.COMMUNICATION, "NASDAQ", "mega_cap"),
    ("TSLA", "Tesla Inc.",                Sector.CONSUMER_DISC, "NASDAQ", "ev"),
    ("AVGO", "Broadcom Inc.",             Sector.TECHNOLOGY,    "NASDAQ", "ai"),
    ("BRK.B","Berkshire Hathaway B",      Sector.FINANCIALS,    "NYSE",   "mega_cap"),
    ("JPM",  "JPMorgan Chase & Co.",      Sector.FINANCIALS,    "NYSE",   "bank"),
    ("V",    "Visa Inc.",                 Sector.FINANCIALS,    "NYSE",   "payments"),
    ("MA",   "Mastercard Inc.",           Sector.FINANCIALS,    "NYSE",   "payments"),
    ("XOM",  "Exxon Mobil Corp.",         Sector.ENERGY,        "NYSE",   "oil"),
    ("CVX",  "Chevron Corp.",             Sector.ENERGY,        "NYSE",   "oil"),
    ("WMT",  "Walmart Inc.",              Sector.CONSUMER_STAPLES,"NYSE", "retail"),
    ("PG",   "Procter & Gamble Co.",      Sector.CONSUMER_STAPLES,"NYSE", "consumer"),
    ("JNJ",  "Johnson & Johnson",         Sector.HEALTHCARE,    "NYSE",   "pharma"),
    ("UNH",  "UnitedHealth Group Inc.",   Sector.HEALTHCARE,    "NYSE",   "insurance"),
    ("LLY",  "Eli Lilly & Co.",           Sector.HEALTHCARE,    "NYSE",   "pharma"),
    ("HD",   "Home Depot Inc.",           Sector.CONSUMER_DISC, "NYSE",   "retail"),
    ("KO",   "Coca-Cola Co.",             Sector.CONSUMER_STAPLES,"NYSE", "beverages"),
    ("PEP",  "PepsiCo Inc.",              Sector.CONSUMER_STAPLES,"NASDAQ", "beverages"),
    ("MCD",  "McDonald's Corp.",          Sector.CONSUMER_DISC, "NYSE",   "restaurants"),
    ("ABBV", "AbbVie Inc.",               Sector.HEALTHCARE,    "NYSE",   "pharma"),
    ("BAC",  "Bank of America Corp.",     Sector.FINANCIALS,    "NYSE",   "bank"),
    ("PFE",  "Pfizer Inc.",               Sector.HEALTHCARE,    "NYSE",   "pharma"),
    ("TMO",  "Thermo Fisher Scientific",  Sector.HEALTHCARE,    "NYSE",   "biotech"),
    ("ORCL", "Oracle Corp.",              Sector.TECHNOLOGY,    "NYSE",   "database"),
    ("CSCO", "Cisco Systems Inc.",        Sector.TECHNOLOGY,    "NASDAQ", "networking"),
    ("ADBE", "Adobe Inc.",                Sector.TECHNOLOGY,    "NASDAQ", "software"),
    ("CRM",  "Salesforce Inc.",           Sector.TECHNOLOGY,    "NYSE",   "software"),
    ("NFLX", "Netflix Inc.",              Sector.COMMUNICATION, "NASDAQ", "streaming"),
    ("DIS",  "Walt Disney Co.",           Sector.COMMUNICATION, "NYSE",   "media"),
    ("NKE",  "Nike Inc.",                 Sector.CONSUMER_DISC, "NYSE",   "apparel"),
    ("MRK",  "Merck & Co. Inc.",          Sector.HEALTHCARE,    "NYSE",   "pharma"),
    ("ABT",  "Abbott Laboratories",       Sector.HEALTHCARE,    "NYSE",   "devices"),
    ("DHR",  "Danaher Corp.",             Sector.HEALTHCARE,    "NYSE",   "biotech"),
    ("VZ",   "Verizon Communications",    Sector.COMMUNICATION, "NYSE",   "telecom"),
    ("T",    "AT&T Inc.",                 Sector.COMMUNICATION, "NYSE",   "telecom"),
    ("CMCSA","Comcast Corp.",             Sector.COMMUNICATION, "NASDAQ", "media"),
    ("INTC", "Intel Corp.",               Sector.TECHNOLOGY,    "NASDAQ", "chips"),
    ("AMD",  "Advanced Micro Devices",    Sector.TECHNOLOGY,    "NASDAQ", "chips", "ai"),
    ("QCOM", "QUALCOMM Inc.",             Sector.TECHNOLOGY,    "NASDAQ", "chips"),
    ("TXN",  "Texas Instruments Inc.",    Sector.TECHNOLOGY,    "NASDAQ", "chips"),
    ("IBM",  "International Bus. Machines",Sector.TECHNOLOGY,   "NYSE",   "software"),
    ("GE",   "General Electric Co.",      Sector.INDUSTRIALS,   "NYSE",   "industrial"),
    ("BA",   "Boeing Co.",                Sector.INDUSTRIALS,   "NYSE",   "aerospace"),
    ("CAT",  "Caterpillar Inc.",          Sector.INDUSTRIALS,   "NYSE",   "machinery"),
    ("MMM",  "3M Co.",                    Sector.INDUSTRIALS,   "NYSE",   "conglomerate"),
    ("F",    "Ford Motor Co.",            Sector.CONSUMER_DISC, "NYSE",   "ev"),
    ("GM",   "General Motors Co.",        Sector.CONSUMER_DISC, "NYSE",   "ev"),
    ("RIVN", "Rivian Automotive Inc.",    Sector.CONSUMER_DISC, "NASDAQ", "ev"),
    ("LCID", "Lucid Group Inc.",          Sector.CONSUMER_DISC, "NASDAQ", "ev"),
    ("COIN", "Coinbase Global Inc.",      Sector.FINANCIALS,    "NASDAQ", "crypto_exchange"),
    ("PYPL", "PayPal Holdings Inc.",      Sector.FINANCIALS,    "NASDAQ", "payments"),
    ("SQ",   "Block Inc.",                Sector.FINANCIALS,    "NYSE",   "fintech"),
    ("GS",   "Goldman Sachs Group Inc.",  Sector.FINANCIALS,    "NYSE",   "bank"),
    ("MS",   "Morgan Stanley",            Sector.FINANCIALS,    "NYSE",   "bank"),
    ("WFC",  "Wells Fargo & Co.",         Sector.FINANCIALS,    "NYSE",   "bank"),
    ("C",    "Citigroup Inc.",            Sector.FINANCIALS,    "NYSE",   "bank"),
    ("BLK",  "BlackRock Inc.",            Sector.FINANCIALS,    "NYSE",   "asset_mgr"),
    ("AXP",  "American Express Co.",      Sector.FINANCIALS,    "NYSE",   "payments"),
    ("SPGI", "S&P Global Inc.",           Sector.FINANCIALS,    "NYSE",   "data"),
    ("BX",   "Blackstone Inc.",           Sector.FINANCIALS,    "NYSE",   "pe"),
    ("TGT",  "Target Corp.",              Sector.CONSUMER_STAPLES,"NYSE", "retail"),
    ("COST", "Costco Wholesale Corp.",    Sector.CONSUMER_STAPLES,"NASDAQ", "retail"),
    ("LOW",  "Lowe's Companies Inc.",     Sector.CONSUMER_DISC, "NYSE",   "retail"),
    ("TJX",  "TJX Companies Inc.",        Sector.CONSUMER_DISC, "NYSE",   "retail"),
    ("BKNG", "Booking Holdings Inc.",     Sector.CONSUMER_DISC, "NASDAQ", "travel"),
    ("MAR",  "Marriott International",    Sector.CONSUMER_DISC, "NASDAQ", "travel"),
    ("CMG",  "Chipotle Mexican Grill",    Sector.CONSUMER_DISC, "NYSE",   "restaurants"),
    ("SBUX", "Starbucks Corp.",           Sector.CONSUMER_DISC, "NASDAQ", "restaurants"),
    ("YUM",  "Yum! Brands Inc.",          Sector.CONSUMER_DISC, "NYSE",   "restaurants"),
    ("DPZ",  "Domino's Pizza Inc.",       Sector.CONSUMER_DISC, "NYSE",   "restaurants"),
    ("MO",   "Altria Group Inc.",         Sector.CONSUMER_STAPLES,"NYSE", "tobacco"),
    ("PM",   "Philip Morris International",Sector.CONSUMER_STAPLES,"NYSE","tobacco"),
    ("MDLZ", "Mondelez International",    Sector.CONSUMER_STAPLES,"NASDAQ","food"),
    ("GIS",  "General Mills Inc.",        Sector.CONSUMER_STAPLES,"NYSE", "food"),
    ("K",    "Kellanova",                 Sector.CONSUMER_STAPLES,"NYSE", "food"),
    ("OXY",  "Occidental Petroleum",      Sector.ENERGY,        "NYSE",   "oil"),
    ("SLB",  "Schlumberger Ltd.",         Sector.ENERGY,        "NYSE",   "oilfield"),
    ("EOG",  "EOG Resources Inc.",        Sector.ENERGY,        "NYSE",   "oil"),
    ("PSX",  "Phillips 66",               Sector.ENERGY,        "NYSE",   "oil"),
    ("MPC",  "Marathon Petroleum Corp.",  Sector.ENERGY,        "NYSE",   "oil"),
    ("NEE",  "NextEra Energy Inc.",       Sector.UTILITIES,      "NYSE",   "renewable"),
    ("DUK",  "Duke Energy Corp.",         Sector.UTILITIES,      "NYSE",   "utility"),
    ("SO",   "Southern Co.",              Sector.UTILITIES,      "NYSE",   "utility"),
    ("AEP",  "American Electric Power",   Sector.UTILITIES,      "NASDAQ", "utility"),
    ("LIN",  "Linde plc",                 Sector.MATERIALS,      "NYSE",   "chemicals"),
    ("FCX",  "Freeport-McMoRan Inc.",     Sector.MATERIALS,      "NYSE",   "metals"),
    ("NEM",  "Newmont Corp.",             Sector.MATERIALS,      "NYSE",   "metals"),
    ("APD",  "Air Products and Chemicals",Sector.MATERIALS,      "NYSE",   "chemicals"),
    ("ECL",  "Ecolab Inc.",               Sector.MATERIALS,      "NYSE",   "chemicals"),
    ("PLD",  "Prologis Inc.",             Sector.REAL_ESTATE,    "NYSE",   "reit"),
    ("AMT",  "American Tower Corp.",      Sector.REAL_ESTATE,    "NYSE",   "reit"),
    ("EQIX", "Equinix Inc.",              Sector.REAL_ESTATE,    "NASDAQ", "reit"),
    ("O",    "Realty Income Corp.",       Sector.REAL_ESTATE,    "NYSE",   "reit"),
    ("SPG",  "Simon Property Group",      Sector.REAL_ESTATE,    "NYSE",   "reit"),
    ("SHW",  "Sherwin-Williams Co.",      Sector.MATERIALS,      "NYSE",   "paints"),
    ("DE",   "Deere & Co.",               Sector.INDUSTRIALS,    "NYSE",   "machinery"),
    ("UPS",  "United Parcel Service",     Sector.INDUSTRIALS,    "NYSE",   "logistics"),
    ("FDX",  "FedEx Corp.",               Sector.INDUSTRIALS,    "NYSE",   "logistics"),
    ("RTX",  "RTX Corp.",                 Sector.INDUSTRIALS,    "NYSE",   "aerospace"),
    ("LMT",  "Lockheed Martin Corp.",     Sector.INDUSTRIALS,    "NYSE",   "aerospace"),
    ("NOC",  "Northrop Grumman Corp.",    Sector.INDUSTRIALS,    "NYSE",   "aerospace"),
    ("GD",   "General Dynamics Corp.",    Sector.INDUSTRIALS,    "NYSE",   "aerospace"),
    ("HON",  "Honeywell International",   Sector.INDUSTRIALS,    "NASDAQ", "conglomerate"),

    # ─── CRYPTO (CoinGecko-supported majors, 50) ────────────────────────────
    ("BTC",  "Bitcoin",                   Sector.CRYPTO,        "",       "l1", "store_of_value"),
    ("ETH",  "Ethereum",                  Sector.CRYPTO,        "",       "l1", "smart_contracts"),
    ("SOL",  "Solana",                    Sector.CRYPTO,        "",       "l1", "fast"),
    ("BNB",  "BNB",                       Sector.CRYPTO,        "",       "l1", "exchange"),
    ("XRP",  "XRP",                       Sector.CRYPTO,        "",       "l1", "payments"),
    ("ADA",  "Cardano",                   Sector.CRYPTO,        "",       "l1"),
    ("DOGE", "Dogecoin",                  Sector.CRYPTO,        "",       "meme"),
    ("AVAX", "Avalanche",                 Sector.CRYPTO,        "",       "l1"),
    ("TRX",  "TRON",                      Sector.CRYPTO,        "",       "l1"),
    ("DOT",  "Polkadot",                  Sector.CRYPTO,        "",       "l1"),
    ("MATIC","Polygon",                   Sector.CRYPTO,        "",       "l2"),
    ("LINK", "Chainlink",                 Sector.CRYPTO,        "",       "oracle"),
    ("UNI",  "Uniswap",                   Sector.CRYPTO,        "",       "dex"),
    ("ATOM", "Cosmos",                    Sector.CRYPTO,        "",       "l1", "interoperability"),
    ("LTC",  "Litecoin",                  Sector.CRYPTO,        "",       "l1"),
    ("BCH",  "Bitcoin Cash",              Sector.CRYPTO,        "",       "l1"),
    ("NEAR", "NEAR Protocol",             Sector.CRYPTO,        "",       "l1"),
    ("APT",  "Aptos",                     Sector.CRYPTO,        "",       "l1"),
    ("SUI",  "Sui",                       Sector.CRYPTO,        "",       "l1"),
    ("ARB",  "Arbitrum",                  Sector.CRYPTO,        "",       "l2"),
    ("OP",   "Optimism",                  Sector.CRYPTO,        "",       "l2"),
    ("AAVE", "Aave",                      Sector.CRYPTO,        "",       "defi"),
    ("MKR",  "Maker",                     Sector.CRYPTO,        "",       "defi"),
    ("CRV",  "Curve DAO",                 Sector.CRYPTO,        "",       "defi"),
    ("SNX",  "Synthetix",                 Sector.CRYPTO,        "",       "defi"),
    ("COMP", "Compound",                  Sector.CRYPTO,        "",       "defi"),
    ("LDO",  "Lido DAO",                  Sector.CRYPTO,        "",       "defi", "liquid_staking"),
    ("RPL",  "Rocket Pool",               Sector.CRYPTO,        "",       "defi", "liquid_staking"),
    ("FIL",  "Filecoin",                  Sector.CRYPTO,        "",       "storage"),
    ("ICP",  "Internet Computer",         Sector.CRYPTO,        "",       "l1"),
    ("HBAR", "Hedera",                    Sector.CRYPTO,        "",       "l1"),
    ("VET",  "VeChain",                   Sector.CRYPTO,        "",       "l1", "supply_chain"),
    ("ALGO", "Algorand",                  Sector.CRYPTO,        "",       "l1"),
    ("XTZ",  "Tezos",                     Sector.CRYPTO,        "",       "l1"),
    ("EGLD", "MultiversX",                Sector.CRYPTO,        "",       "l1"),
    ("FLOW", "Flow",                      Sector.CRYPTO,        "",       "l1"),
    ("MANA", "Decentraland",              Sector.CRYPTO,        "",       "metaverse"),
    ("SAND", "The Sandbox",               Sector.CRYPTO,        "",       "metaverse"),
    ("AXS",  "Axie Infinity",             Sector.CRYPTO,        "",       "gaming"),
    ("GALA", "Gala Games",                Sector.CRYPTO,        "",       "gaming"),
    ("ENJ",  "Enjin Coin",                Sector.CRYPTO,        "",       "gaming"),
    ("CHZ",  "Chiliz",                    Sector.CRYPTO,        "",       "sports"),
    ("PEPE", "Pepe",                      Sector.CRYPTO,        "",       "meme"),
    ("SHIB", "Shiba Inu",                 Sector.CRYPTO,        "",       "meme"),
    ("WIF",  "Dogwifhat",                 Sector.CRYPTO,        "",       "meme"),
    ("FLOKI","Floki",                     Sector.CRYPTO,        "",       "meme"),
    ("BONK", "Bonk",                      Sector.CRYPTO,        "",       "meme"),
    ("RNDR", "Render",                    Sector.CRYPTO,        "",       "ai", "depin"),
    ("FET",  "Fetch.ai",                  Sector.CRYPTO,        "",       "ai"),
    ("AGIX", "SingularityNET",            Sector.CRYPTO,        "",       "ai"),

    # ─── FX (50 majors + minors + exotics, all vs USD) ───────────────────────
    ("EUR/USD","Euro / US Dollar",        Sector.FX_MAJOR,      "",       "major"),
    ("JPY/USD","Japanese Yen / USD",      Sector.FX_MAJOR,      "",       "major"),
    ("GBP/USD","British Pound / USD",     Sector.FX_MAJOR,      "",       "major"),
    ("AUD/USD","Australian Dollar / USD", Sector.FX_MAJOR,      "",       "major"),
    ("NZD/USD","New Zealand Dollar / USD",Sector.FX_MAJOR,      "",       "major"),
    ("USD/CAD","US Dollar / Canadian Dollar",Sector.FX_MAJOR,   "",       "major"),
    ("USD/CHF","US Dollar / Swiss Franc", Sector.FX_MAJOR,      "",       "major"),
    ("USD/CNH","US Dollar / Chinese Yuan",Sector.FX_MAJOR,      "",       "major"),
    ("USD/HKD","US Dollar / Hong Kong Dollar",Sector.FX_MAJOR,  "",       "major"),
    ("USD/SGD","US Dollar / Singapore Dollar",Sector.FX_MAJOR,  "",       "major"),
    ("USD/SEK","US Dollar / Swedish Krona", Sector.FX_MINOR,    "",       "minor"),
    ("USD/NOK","US Dollar / Norwegian Krone",Sector.FX_MINOR,   "",       "minor"),
    ("USD/DKK","US Dollar / Danish Krone", Sector.FX_MINOR,     "",       "minor"),
    ("USD/PLN","US Dollar / Polish Zloty", Sector.FX_MINOR,     "",       "minor"),
    ("USD/CZK","US Dollar / Czech Koruna", Sector.FX_MINOR,     "",       "minor"),
    ("USD/HUF","US Dollar / Hungarian Forint",Sector.FX_MINOR,  "",       "minor"),
    ("USD/TRY","US Dollar / Turkish Lira", Sector.FX_MINOR,     "",       "em"),
    ("USD/ZAR","US Dollar / South African Rand",Sector.FX_MINOR,"",      "em"),
    ("USD/MXN","US Dollar / Mexican Peso", Sector.FX_MINOR,     "",       "em"),
    ("USD/BRL","US Dollar / Brazilian Real",Sector.FX_MINOR,    "",       "em"),
    ("USD/ARS","US Dollar / Argentine Peso",Sector.FX_MINOR,    "",       "em"),
    ("USD/INR","US Dollar / Indian Rupee", Sector.FX_MINOR,     "",       "em"),
    ("USD/KRW","US Dollar / South Korean Won",Sector.FX_MINOR,  "",       "em"),
    ("USD/TWD","US Dollar / Taiwan Dollar",Sector.FX_MINOR,     "",       "em"),
    ("USD/THB","US Dollar / Thai Baht",    Sector.FX_MINOR,     "",       "em"),
    ("USD/PHP","US Dollar / Philippine Peso",Sector.FX_MINOR,  "",       "em"),
    ("USD/IDR","US Dollar / Indonesian Rupiah",Sector.FX_MINOR,"",       "em"),
    ("USD/MYR","US Dollar / Malaysian Ringgit",Sector.FX_MINOR, "",       "em"),
    ("USD/CLP","US Dollar / Chilean Peso", Sector.FX_MINOR,     "",       "em"),
    ("USD/COP","US Dollar / Colombian Peso",Sector.FX_MINOR,    "",       "em"),
    ("USD/PEN","US Dollar / Peruvian Sol", Sector.FX_MINOR,     "",       "em"),
    ("GBP/JPY","British Pound / Japanese Yen",Sector.FX_MINOR, "",       "cross"),
    ("GBP/CHF","British Pound / Swiss Franc",Sector.FX_MINOR,   "",       "cross"),
    ("GBP/CAD","British Pound / Canadian Dollar",Sector.FX_MINOR,"",      "cross"),
    ("EUR/GBP","Euro / British Pound",    Sector.FX_MINOR,      "",       "cross"),
    ("EUR/JPY","Euro / Japanese Yen",     Sector.FX_MINOR,      "",       "cross"),
    ("EUR/CHF","Euro / Swiss Franc",      Sector.FX_MINOR,      "",       "cross"),
    ("EUR/AUD","Euro / Australian Dollar",Sector.FX_MINOR,      "",       "cross"),
    ("AUD/JPY","Australian Dollar / Japanese Yen",Sector.FX_MINOR,"",     "cross"),
    ("CAD/JPY","Canadian Dollar / Japanese Yen",Sector.FX_MINOR,"",      "cross"),
    ("NZD/JPY","New Zealand Dollar / Japanese Yen",Sector.FX_MINOR,"",   "cross"),
    ("CHF/JPY","Swiss Franc / Japanese Yen",Sector.FX_MINOR,    "",       "cross"),
    ("AUD/NZD","Australian Dollar / New Zealand Dollar",Sector.FX_MINOR,"","cross"),
    ("EUR/SEK","Euro / Swedish Krona",    Sector.FX_MINOR,      "",       "cross"),
    ("EUR/PLN","Euro / Polish Zloty",     Sector.FX_MINOR,      "",       "cross"),
    ("USD/XAU","USD per Ounce of Gold",   Sector.COMMODITY_METAL,"",      "metal"),
    ("USD/XAG","USD per Ounce of Silver", Sector.COMMODITY_METAL,"",      "metal"),
    ("USD/XPT","USD per Ounce of Platinum", Sector.COMMODITY_METAL,"",    "metal"),
    ("USD/XPD","USD per Ounce of Palladium",Sector.COMMODITY_METAL,"",    "metal"),
    ("BTC/USD","Bitcoin / USD",            Sector.CRYPTO,       "",       "crypto_fx"),
    ("ETH/USD","Ethereum / USD",           Sector.CRYPTO,       "",       "crypto_fx"),

    # ─── ETFs / Indices (50) ────────────────────────────────────────────────
    ("SPY",  "SPDR S&P 500 ETF",          Sector.ETF_EQUITY,    "NYSEARCA", "broad_market"),
    ("QQQ",  "Invesco QQQ Trust",         Sector.ETF_EQUITY,    "NASDAQ", "nasdaq100"),
    ("IWM",  "iShares Russell 2000 ETF",  Sector.ETF_EQUITY,    "NYSEARCA", "small_cap"),
    ("DIA",  "SPDR Dow Jones Industrial Average ETF", Sector.ETF_EQUITY, "NYSEARCA", "dow30"),
    ("VTI",  "Vanguard Total Stock Market ETF", Sector.ETF_EQUITY, "NYSEARCA", "broad_market"),
    ("VOO",  "Vanguard S&P 500 ETF",      Sector.ETF_EQUITY,    "NYSEARCA", "broad_market"),
    ("VEA",  "Vanguard FTSE Developed Markets ETF", Sector.ETF_INTL, "NYSEARCA", "intl_developed"),
    ("VWO",  "Vanguard FTSE Emerging Markets ETF", Sector.ETF_INTL, "NYSEARCA", "intl_emerging"),
    ("EFA",  "iShares MSCI EAFE ETF",     Sector.ETF_INTL,      "NYSEARCA", "intl_developed"),
    ("EEM",  "iShares MSCI Emerging Markets ETF", Sector.ETF_INTL, "NYSEARCA", "intl_emerging"),
    ("IEFA", "iShares Core MSCI EAFE ETF",Sector.ETF_INTL,      "NASDAQ",  "intl_developed"),
    ("AGG",  "iShares Core US Aggregate Bond ETF", Sector.ETF_BOND, "NYSEARCA", "total_bond"),
    ("BND",  "Vanguard Total Bond Market ETF", Sector.ETF_BOND, "NASDAQ", "total_bond"),
    ("TLT",  "iShares 20+ Year Treasury Bond ETF", Sector.ETF_BOND, "NASDAQ", "long_duration"),
    ("IEF",  "iShares 7-10 Year Treasury Bond ETF", Sector.ETF_BOND, "NASDAQ", "intermediate"),
    ("SHY",  "iShares 1-3 Year Treasury Bond ETF", Sector.ETF_BOND, "NASDAQ", "short_duration"),
    ("LQD",  "iShares iBoxx $ Investment Grade Corporate Bond ETF", Sector.ETF_BOND, "NYSEARCA", "credit_ig"),
    ("HYG",  "iShares iBoxx $ High Yield Corporate Bond ETF", Sector.ETF_BOND, "NYSEARCA", "credit_hy"),
    ("JNK",  "SPDR Bloomberg High Yield Bond ETF", Sector.ETF_BOND, "NYSEARCA", "credit_hy"),
    ("GLD",  "SPDR Gold Shares",          Sector.ETF_COMMODITY, "NYSEARCA", "gold"),
    ("SLV",  "iShares Silver Trust",      Sector.ETF_COMMODITY, "NYSEARCA", "silver"),
    ("USO",  "United States Oil Fund",    Sector.ETF_COMMODITY, "NYSEARCA", "oil"),
    ("UNG",  "United States Natural Gas Fund", Sector.ETF_COMMODITY, "NYSEARCA", "gas"),
    ("DBA",  "Invesco DB Agriculture Fund", Sector.ETF_COMMODITY, "NYSEARCA", "agriculture"),
    ("DBC",  "Invesco DB Commodity Index Tracking Fund", Sector.ETF_COMMODITY, "NYSEARCA", "broad_commodity"),
    ("XLE",  "Energy Select Sector SPDR Fund", Sector.ETF_EQUITY, "NYSEARCA", "sector_energy"),
    ("XLF",  "Financial Select Sector SPDR Fund",  Sector.ETF_EQUITY, "NYSEARCA", "sector_financials"),
    ("XLK",  "Technology Select Sector SPDR Fund",Sector.ETF_EQUITY,"NYSEARCA","sector_tech"),
    ("XLV",  "Health Care Select Sector SPDR Fund",Sector.ETF_EQUITY,"NYSEARCA","sector_healthcare"),
    ("XLY",  "Consumer Discretionary Select Sector SPDR Fund",Sector.ETF_EQUITY,"NYSEARCA","sector_consumer_disc"),
    ("XLP",  "Consumer Staples Select Sector SPDR Fund",Sector.ETF_EQUITY,"NYSEARCA","sector_consumer_staples"),
    ("XLI",  "Industrial Select Sector SPDR Fund",Sector.ETF_EQUITY,"NYSEARCA","sector_industrials"),
    ("XLB",  "Materials Select Sector SPDR Fund",Sector.ETF_EQUITY,"NYSEARCA","sector_materials"),
    ("XLU",  "Utilities Select Sector SPDR Fund",Sector.ETF_EQUITY,"NYSEARCA","sector_utilities"),
    ("XLRE", "Real Estate Select Sector SPDR Fund",Sector.ETF_EQUITY,"NYSEARCA","sector_real_estate"),
    ("XLC",  "Communication Services Select Sector SPDR Fund",Sector.ETF_EQUITY,"NYSEARCA","sector_communication"),
    ("ARKK", "ARK Innovation ETF",        Sector.ETF_EQUITY,    "NYSEARCA", "innovation"),
    ("ARKW", "ARK Next Generation Internet ETF",Sector.ETF_EQUITY,"NYSEARCA", "internet"),
    ("SOXS", "Direxion Daily Semiconductor Bear 3X Shares", Sector.ETF_EQUITY, "NYSEARCA", "leveraged"),
    ("SOXL", "Direxion Daily Semiconductor Bull 3X Shares", Sector.ETF_EQUITY, "NYSEARCA", "leveraged"),
    ("TQQQ", "ProShares UltraPro QQQ",    Sector.ETF_EQUITY,    "NASDAQ",  "leveraged"),
    ("SQQQ", "ProShares UltraPro Short QQQ",Sector.ETF_EQUITY,   "NASDAQ",  "leveraged"),
    ("VIX",  "iPath Series B S&P 500 VIX Short-Term Futures ETN",Sector.ETF_EQUITY,"NYSEARCA","volatility"),
    ("UVXY", "ProShares Ultra VIX Short-Term Futures ETF", Sector.ETF_EQUITY, "NYSEARCA", "leveraged_volatility"),
    ("BITO", "ProShares Bitcoin Strategy ETF", Sector.ETF_EQUITY, "NYSEARCA", "crypto"),
    ("IBIT", "iShares Bitcoin Trust",     Sector.ETF_EQUITY,    "NASDAQ",  "crypto"),
    ("ETHE", "Grayscale Ethereum Trust",  Sector.ETF_EQUITY,    "OTC",     "crypto"),

    # ─── COMMODITIES (proxy symbols — Yahoo futures) ────────────────────────
    ("GC=F", "Gold Futures",               Sector.COMMODITY_METAL,   "COMEX",   "precious"),
    ("SI=F", "Silver Futures",             Sector.COMMODITY_METAL,   "COMEX",   "precious"),
    ("PL=F", "Platinum Futures",           Sector.COMMODITY_METAL,   "NYMEX",   "precious"),
    ("PA=F", "Palladium Futures",          Sector.COMMODITY_METAL,   "NYMEX",   "precious"),
    ("HG=F", "Copper Futures",             Sector.COMMODITY_METAL,   "COMEX",   "industrial_metal"),
    ("CL=F", "Crude Oil WTI Futures",      Sector.COMMODITY_ENERGY,  "NYMEX",   "energy"),
    ("BZ=F", "Brent Crude Oil Futures",    Sector.COMMODITY_ENERGY,  "ICE",     "energy"),
    ("NG=F", "Natural Gas Futures",        Sector.COMMODITY_ENERGY,  "NYMEX",   "energy"),
    ("HO=F", "Heating Oil Futures",        Sector.COMMODITY_ENERGY,  "NYMEX",   "energy"),
    ("RB=F", "RBOB Gasoline Futures",      Sector.COMMODITY_ENERGY,  "NYMEX",   "energy"),
    ("ZC=F", "Corn Futures",               Sector.COMMODITY_AGRI,    "CBOT",    "grain"),
    ("ZW=F", "Wheat Futures",              Sector.COMMODITY_AGRI,    "CBOT",    "grain"),
    ("ZS=F", "Soybean Futures",            Sector.COMMODITY_AGRI,    "CBOT",    "grain"),
    ("ZM=F", "Soybean Meal Futures",       Sector.COMMODITY_AGRI,    "CBOT",    "grain"),
    ("ZL=F", "Soybean Oil Futures",       Sector.COMMODITY_AGRI,    "CBOT",    "grain"),
    ("ZR=F", "Rough Rice Futures",         Sector.COMMODITY_AGRI,    "CBOT",    "grain"),
    ("ZO=F", "Oat Futures",               Sector.COMMODITY_AGRI,    "CBOT",    "grain"),
    ("KC=F", "Coffee Futures",            Sector.COMMODITY_AGRI,    "ICE",     "soft"),
    ("SB=F", "Sugar Futures",             Sector.COMMODITY_AGRI,    "ICE",     "soft"),
    ("CC=F", "Cocoa Futures",             Sector.COMMODITY_AGRI,    "ICE",     "soft"),
    ("CT=F", "Cotton Futures",            Sector.COMMODITY_AGRI,    "ICE",     "soft"),
    ("OJ=F", "Orange Juice Futures",      Sector.COMMODITY_AGRI,    "ICE",     "soft"),
    ("LE=F", "Live Cattle Futures",       Sector.COMMODITY_AGRI,    "CME",     "livestock"),
    ("GF=F", "Feeder Cattle Futures",     Sector.COMMODITY_AGRI,    "CME",     "livestock"),
    ("HE=F", "Lean Hogs Futures",         Sector.COMMODITY_AGRI,    "CME",     "livestock"),
    ("LUMBER","Lumber Futures",           Sector.COMMODITY_AGRI,    "CME",     "materials"),

    # ─── INDICES (benchmark indices) ────────────────────────────────────────
    ("^GSPC","S&P 500",                   Sector.INDEX,         "CBOE",   "large_cap"),
    ("^DJI", "Dow Jones Industrial Average",Sector.INDEX,        "CBOE",   "dow"),
    ("^IXIC","NASDAQ Composite",           Sector.INDEX,         "NASDAQ", "tech_heavy"),
    ("^RUT", "Russell 2000",              Sector.INDEX,         "CBOE",   "small_cap"),
    ("^VIX", "CBOE Volatility Index",     Sector.INDEX,         "CBOE",   "volatility"),
    ("^FTSE","FTSE 100",                  Sector.INDEX,         "LSE",    "uk"),
    ("^GDAXI","DAX Performance Index",    Sector.INDEX,         "XETRA",  "germany"),
    ("^FCHI","CAC 40",                    Sector.INDEX,         "EURONEXT","france"),
    ("^N225","Nikkei 225",                Sector.INDEX,         "TSE",    "japan"),
    ("^HSI", "Hang Seng Index",           Sector.INDEX,         "HKEX",   "hong_kong"),
    ("^STOXX","STOXX Europe 600",         Sector.INDEX,         "STOXX",  "europe"),
    ("IMOEX","MOEX Russia Index",         Sector.INDEX,         "MOEX",   "russia"),
    ("BVSP", "Bovespa",                   Sector.INDEX,         "B3",     "brazil"),
]


# Purpose: Define the function `_build_catalog` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _build_catalog() -> Dict[str, SymbolMeta]:
    catalog: Dict[str, SymbolMeta] = {}
    for raw in _RAW:
        symbol, name, sector, exch = raw[0], raw[1], raw[2], raw[3]
        tags = tuple(t for t in raw[4:])
        asset_class = _classify(symbol, sector)
        meta = SymbolMeta(
            symbol=symbol, name=name, asset_class=asset_class,
            sector=sector, exchange=exch, tags=tags,
        )
        catalog[symbol.upper()] = meta
    return catalog


# Purpose: Define the function `_classify` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _classify(symbol: str, sector: str) -> str:
    s = sector.lower()
    if s.startswith("crypto"):
        return "crypto"
    if s.startswith("fx"):
        return "fx"
    if s.startswith("etf"):
        return "etf"
    if s.startswith("commodity"):
        return "commodity"
    if s == "index":
        return "index"
    return "equity"


SYMBOLS: Dict[str, SymbolMeta] = _build_catalog()


# Purpose: Define the function `get` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get(symbol: str) -> Optional[SymbolMeta]:
    return SYMBOLS.get(symbol.upper())


# Purpose: Define the function `find_by_sector` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def find_by_sector(sector: str) -> List[SymbolMeta]:
    return [m for m in SYMBOLS.values() if m.sector == sector]


# Purpose: Define the function `find_by_asset_class` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def find_by_asset_class(asset_class: str) -> List[SymbolMeta]:
    return [m for m in SYMBOLS.values() if m.asset_class == asset_class]


# Purpose: Define the function `search` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def search(query: str, limit: int = 25) -> List[SymbolMeta]:
    """Case-insensitive substring search across symbol + name."""
    q = query.strip().upper()
    if not q:
        return []
    q_lower = query.strip().lower()
    out: List[SymbolMeta] = []
    for m in SYMBOLS.values():
        if q in m.symbol.upper() or q_lower in m.name.lower():
            out.append(m)
    out.sort(key=lambda m: (m.symbol != q, m.asset_class, m.symbol))
    return out[:limit]


# Purpose: Define the function `universe_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def universe_stats() -> Dict[str, int]:
    counts = {k: 0 for k in ASSET_CLASSES}
    for m in SYMBOLS.values():
        counts[m.asset_class] = counts.get(m.asset_class, 0) + 1
    counts["total"] = len(SYMBOLS)
    sector_counts: Dict[str, int] = {}
    for m in SYMBOLS.values():
        sector_counts[m.sector] = sector_counts.get(m.sector, 0) + 1
    counts["sectors"] = len(sector_counts)
    return counts


# Purpose: Define the function `get_many` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_many(symbols: Iterable[str]) -> List[SymbolMeta]:
    out: List[SymbolMeta] = []
    for s in symbols:
        m = get(s)
        if m:
            out.append(m)
    return out
