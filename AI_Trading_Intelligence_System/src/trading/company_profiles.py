"""Company fundamental knowledge base — powers the 10-year growth analysis.

Holds a curated set of illustrative long-run fundamentals (revenue/EPS ~10 years
back, margins, returns, balance sheet, dividend policy) plus sector-aware default
profiles for the rest of the universe. Values are approximations used for
EDUCATIONAL modelling only — they are labelled with a data-quality tag
(company_filing / analyst_estimate / estimated) so downstream advisor cards can
say which inputs are "unverified". This module never writes data; it only feeds
the read-only advisory layer (src/trading/advisor.py).
"""
# AUTO-DOCUMENTATION: logical comments: src/trading/company_profiles.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List


# Purpose: Define the class `CompanyProfile` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class CompanyProfile:
    """Fundamental profile used to model a company's 10-year past and future."""

    symbol: str
    name: str
    sector: str = "Technology"
    industry: str = ""
    region: str = "US"
    description: str = ""
    currency: str = "USD"

    # Historical (T-10y) anchors — the "last 10 years" side of the model.
    revenue_10y_ago: float = 0.0  # approximate annual revenue ~10 years back
    eps_10y_ago: float = 0.0      # approximate diluted EPS ~10 years back
    hist_revenue_cagr: float = 0.0
    hist_eps_cagr: float = 0.0
    hist_cagr_source: str = "estimated"  # company_filing | analyst_estimate | derived | estimated

    # Forward (T+10y) assumptions — the "next 10 years" side of the model.
    forward_growth_pct: float = 0.0   # near-term earnings growth expectation
    long_run_growth_pct: float = 0.0  # growth the model decays toward (terminal)

    # Quality & balance sheet.
    gross_margin_pct: float = 0.0
    net_margin_pct: float = 0.0
    roe_pct: float = 0.0
    debt_to_equity: float = 0.0
    dividend_yield_pct: float = 0.0
    payout_ratio_pct: float = 0.0

    # Narrative material used by the advisor thesis generation.
    growth_drivers: List[str] = field(default_factory=list)
    key_risks: List[str] = field(default_factory=list)
    moat: str = ""
    fair_value_note: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol, "name": self.name, "sector": self.sector,
            "industry": self.industry, "region": self.region, "description": self.description,
            "currency": self.currency, "revenue_10y_ago": round(self.revenue_10y_ago, 2),
            "eps_10y_ago": round(self.eps_10y_ago, 4),
            "hist_revenue_cagr": round(self.hist_revenue_cagr, 4),
            "hist_eps_cagr": round(self.hist_eps_cagr, 4),
            "hist_cagr_source": self.hist_cagr_source,
            "forward_growth_pct": round(self.forward_growth_pct, 4),
            "long_run_growth_pct": round(self.long_run_growth_pct, 4),
            "gross_margin_pct": round(self.gross_margin_pct, 4),
            "net_margin_pct": round(self.net_margin_pct, 4),
            "roe_pct": round(self.roe_pct, 4),
            "debt_to_equity": round(self.debt_to_equity, 4),
            "dividend_yield_pct": round(self.dividend_yield_pct, 4),
            "payout_ratio_pct": round(self.payout_ratio_pct, 4),
            "growth_drivers": list(self.growth_drivers),
            "key_risks": list(self.key_risks),
            "moat": self.moat,
            "fair_value_note": self.fair_value_note,
        }


# Sector base economics used to synthesise defaults for non-curated tickers.
# Each value is a fraction / decimal (0.12 == 12%). Terminal ("long-run") growth
# floors toward nominal GDP + sector premium so forecasts converge sanely.
SECTOR_BASE = {
    "Technology": {"forward": 0.13, "long_run": 0.045, "gross": 0.62, "net": 0.18, "roe": 0.22, "de": 0.50, "div": 0.008, "payout": 0.15},
    "Healthcare": {"forward": 0.07, "long_run": 0.035, "gross": 0.65, "net": 0.16, "roe": 0.20, "de": 0.55, "div": 0.015, "payout": 0.35},
    "Financials": {"forward": 0.06, "long_run": 0.030, "gross": 0.85, "net": 0.22, "roe": 0.12, "de": 3.20, "div": 0.022, "payout": 0.30},
    "Consumer Discretionary": {"forward": 0.09, "long_run": 0.035, "gross": 0.38, "net": 0.07, "roe": 0.20, "de": 1.20, "div": 0.012, "payout": 0.25},
    "Consumer Staples": {"forward": 0.05, "long_run": 0.028, "gross": 0.42, "net": 0.10, "roe": 0.28, "de": 0.80, "div": 0.024, "payout": 0.55},
    "Communication Services": {"forward": 0.10, "long_run": 0.040, "gross": 0.55, "net": 0.15, "roe": 0.20, "de": 0.90, "div": 0.014, "payout": 0.30},
    "Industrials": {"forward": 0.06, "long_run": 0.032, "gross": 0.32, "net": 0.09, "roe": 0.20, "de": 1.10, "div": 0.018, "payout": 0.35},
    "Energy": {"forward": 0.04, "long_run": 0.025, "gross": 0.42, "net": 0.10, "roe": 0.15, "de": 0.90, "div": 0.035, "payout": 0.40},
    "Utilities": {"forward": 0.04, "long_run": 0.020, "gross": 0.35, "net": 0.12, "roe": 0.09, "de": 1.60, "div": 0.032, "payout": 0.60},
    "Real Estate": {"forward": 0.05, "long_run": 0.020, "gross": 0.65, "net": 0.22, "roe": 0.08, "de": 2.50, "div": 0.035, "payout": 0.70},
    "Materials": {"forward": 0.05, "long_run": 0.025, "gross": 0.28, "net": 0.09, "roe": 0.13, "de": 0.90, "div": 0.022, "payout": 0.35},
}

# Default moat / driver narratives per sector (fallback for non-curated tickers).
SECTOR_NARRATIVE = {
    "Technology": ("Scale platform + network effects", ["Fast-growing TAM", "High gross margins", "Recurring software revenue"], ["Interest-rate sensitivity", "Valuation compression", "Concentration risk"]),
    "Healthcare": ("Patents & regulatory barriers", ["Demographic demand tailwind", "World-class pipeline", "Pricing power"], ["Patent cliffs", "Regulatory pressure", "R&D execution risk"]),
    "Financials": ("Regulatory moat & deposit base", ["Rising interest income", "Credit scale", "Capital return program"], ["Credit cycle risk", "Rate cuts compress margins", "Regulatory capital rules"]),
    "Consumer Discretionary": ("Brand & distribution", ["Consumer spending recovery", "Global expansion", "Membership/cross-sell"], ["Cyclical demand", "Rising input costs", "Competition"]),
    "Consumer Staples": ("Brand loyalty & FMCG scale", ["Defensive demand", "Pricing power on staples", "Emerging-market growth"], ["Volume stagnation", "Input-cost inflation", "Retailer pressure"]),
    "Communication Services": ("Content & platform scale", ["Adtech / subscription mix", "Global audiences", "Cash flow strength"], ["Ad spend cyclicality", "Regulation", "Streaming competition"]),
    "Industrials": ("Engineering leadership", ["Infrastructure supercycle", "Aftermarket services", "Pricing discipline"], ["Macro slowdown", "Supply-chain shocks", "Commodity input costs"]),
    "Energy": ("Resource base & refining", ["Sticky demand", "Capex discipline", "Shareholder returns"], ["Oil price volatility", "Energy transition risk", "OPEC policy"]),
    "Utilities": ("Regulated returns", ["Stable contracted cash flows", "Grid electrification", "Renewables build-out"], ["Rate-case risk", "Rising interest rates", "Weather disruption"]),
    "Real Estate": ("Property portfolio quality", ["Rent growth", "Occupancy resilience", "Capital recycling"], ["Rate sensitivity", "Liquidity risk", "Vacancy spikes"]),
    "Materials": ("Resource assets", ["Infrastructure demand", "Supply tightness", "Cost-curve position"], ["Commodity cyclicality", "Environmental regulation", "Global trade shocks"]),
}


# Purpose: Define the function `_default_long_run_growth` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _default_long_run_growth(sector: str) -> float:
    return SECTOR_BASE.get(sector, SECTOR_BASE["Technology"])["long_run"]


# Curated profiles for well-known tickers. Values are approximate long-run
# fundamentals used for educational modelling and are labelled "analyst_estimate"
# (a blend of public filings and analyst consensus framing) where curated.
_CURATED: Dict[str, Dict[str, Any]] = {
    "AAPL": dict(revenue_10y_ago=215.6e9, eps_10y_ago=2.28, forward=0.07, long_run=0.04, gross=0.46, net=0.24, roe=1.20, de=1.70, div=0.005, payout=0.15,
                 drivers=["Services mix rising", "Huge installed base", "Shareholder returns"], risks=["China exposure", "Hardware cycle", "Valuation"], moat="Ecosystem lock-in & premium brand"),
    "MSFT": dict(revenue_10y_ago=85.3e9, eps_10y_ago=2.10, forward=0.13, long_run=0.045, gross=0.69, net=0.33, roe=0.34, de=0.45, div=0.007, payout=0.25,
                 drivers=["Azure cloud", "Copilot/AI monetisation", "Recurring enterprise contracts"], risks=["Cloud capex cycle", "AI competition", "Antitrust scrutiny"], moat="Enterprise distribution + platform bundle"),
    "NVDA": dict(revenue_10y_ago=5.0e9, eps_10y_ago=0.46, forward=0.30, long_run=0.05, gross=0.73, net=0.48, roe=0.80, de=0.40, div=0.0005, payout=0.05,
                 drivers=["AI accelerator demand", "CUDA ecosystem", "Data-centre build-out"], risks=["Chip export rules", "Customer concentration", "Cyclical overbuild"], moat="CUDA lock-in + silicon design leadership"),
    "GOOGL": dict(revenue_10y_ago=78.9e9, eps_10y_ago=16.01, forward=0.11, long_run=0.04, gross=0.58, net=0.26, roe=0.28, de=0.15, div=0.004, payout=0.10,
                  drivers=["Search + ads", "Cloud growth", "AI/DeepMind optionality"], risks=["Search disruption", "Regulation", "Capex intensity"], moat="Distribution mono-config in search"),
    "AMZN": dict(revenue_10y_ago=107.0e9, eps_10y_ago=0.28, forward=0.12, long_run=0.05, gross=0.47, net=0.06, roe=0.12, de=0.60, div=0.0, payout=0.0,
                 drivers=["AWS profitability", "Retail margin recovery", "Ads + logistics"], risks=["Retail competition", "Regulatory", "Capex"], moat="Fulfillment + cloud scale"),
    "META": dict(revenue_10y_ago=18.0e9, eps_10y_ago=3.62, forward=0.12, long_run=0.04, gross=0.81, net=0.29, roe=0.26, de=0.20, div=0.004, payout=0.20,
                 drivers=["AI-driven ad relevance", "Reels/engagement", "Reality Labs optionality"], risks=["Ad cyclicality", "Regulation", "AI capex"], moat="Social graph + ad-targeting data"),
    "TSLA": dict(revenue_10y_ago=7.0e9, eps_10y_ago=-0.25, forward=0.20, long_run=0.06, gross=0.18, net=0.10, roe=0.16, de=0.45, div=0.0, payout=0.0,
                 drivers=["EV + energy storage", "Full self-driving", "Robotaxi ambitions"], risks=["Auto price war", "Margin volatility", "Execution risk"], moat="EV + software-integration lead"),
    "AVGO": dict(revenue_10y_ago=13.2e9, eps_10y_ago=2.11, forward=0.18, long_run=0.045, gross=0.65, net=0.20, roe=0.30, de=0.70, div=0.010, payout=0.30,
                 drivers=["AI networking/silicon", "Broad software mix", "Repositioning strategy"], risks=["Customer concentration", "Integration risk", "Semiconductor cycle"], moat="Design breadth + sticky software"),
    "JPM": dict(revenue_10y_ago=95.0e9, eps_10y_ago=4.58, forward=0.05, long_run=0.03, gross=0.0, net=0.30, roe=0.15, de=3.00, div=0.020, payout=0.25,
                drivers=["Net interest income", "Capital markets leadership", "Scale advantage"], risks=["Credit cycle", "Rate path", "Regulatory capital"], moat="Banking scale + fortress balance sheet"),
    "V": dict(revenue_10y_ago=12.1e9, eps_10y_ago=2.05, forward=0.10, long_run=0.04, gross=0.82, net=0.51, roe=0.40, de=0.50, div=0.007, payout=0.20,
              drivers=["Payment rails growth", "Cross-border recovery", "Value-added services"], risks=["Interchange regulation", "Fintech competition", "Consumer spending"], moat="Global network effects"),
    "MA": dict(revenue_10y_ago=9.4e9, eps_10y_ago=2.49, forward=0.11, long_run=0.04, gross=0.80, net=0.48, roe=0.60, de=0.55, div=0.004, payout=0.15,
               drivers=["Cash-to-card migration", "Network volume growth", "Services attach"], risks=["Interchange regulation", "Fintech competition", "Consumer spending"], moat="Global network effects"),
    "WMT": dict(revenue_10y_ago=482.1e9, eps_10y_ago=4.42, forward=0.05, long_run=0.028, gross=0.25, net=0.024, roe=0.15, de=0.80, div=0.014, payout=0.35,
                drivers=["E-commerce + pickup", "Membership + ads", "Supply chain scale"], risks=["Margin pressure", "Labor costs", "Competition"], moat="Retail price leadership"),
    "PG": dict(revenue_10y_ago=65.3e9, eps_10y_ago=3.30, forward=0.04, long_run=0.028, gross=0.48, net=0.17, roe=0.30, de=0.70, div=0.024, payout=0.60,
               drivers=["Premiumisation", "Emerging markets", "Productivity program"], risks=["Volume softness", "Input costs", "FX"], moat="Household brand portfolio"),
    "JNJ": dict(revenue_10y_ago=71.9e9, eps_10y_ago=4.29, forward=0.04, long_run=0.03, gross=0.60, net=0.20, roe=0.22, de=0.60, div=0.030, payout=0.55,
                drivers=["Pharma pipeline", "Medtech innovation", "Defensive demand"], risks=["Patent cliffs", "Litigation", "Pricing pressure"], moat="Diversified healthcare franchise"),
    "UNH": dict(revenue_10y_ago=157.0e9, eps_10y_ago=4.92, forward=0.12, long_run=0.04, gross=0.0, net=0.06, roe=0.25, de=0.80, div=0.015, payout=0.30,
                drivers=["Managed-care membership", "Optum growth", "Aging demographics"], risks=["Reimbursement policy", "Medical-cost ratio", "Regulation"], moat="Vertical integration (Optum)"),
    "XOM": dict(revenue_10y_ago=205.0e9, eps_10y_ago=0.90, forward=0.03, long_run=0.025, gross=0.42, net=0.10, roe=0.15, de=0.55, div=0.035, payout=0.40,
                drivers=["Upstream volumes", "Cost discipline", "Buybacks"], risks=["Oil price", "Energy transition", "Capex discipline"], moat="Resource scale + integrated chain"),
    "CVX": dict(revenue_10y_ago=150.0e9, eps_10y_ago=0.60, forward=0.03, long_run=0.025, gross=0.40, net=0.09, roe=0.14, de=0.50, div=0.040, payout=0.45,
                drivers=["Upstream growth", "Refining/marketing", "Capital returns"], risks=["Oil price", "Energy transition", "Cost inflation"], moat="Resource scale + integrated chain"),
    "KO": dict(revenue_10y_ago=41.0e9, eps_10y_ago=1.77, forward=0.04, long_run=0.028, gross=0.60, net=0.18, roe=0.40, de=1.30, div=0.030, payout=0.75,
               drivers=["Global brand portfolio", "Pricing power", "Digital/innovation"], risks=["Soda volume decline", "FX", "Sugar regulation"], moat="Beverage brand scale"),
    "HD": dict(revenue_10y_ago=88.5e9, eps_10y_ago=4.36, forward=0.04, long_run=0.028, gross=0.33, net=0.09, roe=0.60, de=2.00, div=0.025, payout=0.40,
               drivers=["Home improvement demand", "Pro customer base", "Connected retail"], risks=["Housing slowdown", "Rate sensitivity", "DIY weakness"], moat="Do-It-Yourself retail scale"),
    "MCD": dict(revenue_10y_ago=24.6e9, eps_10y_ago=4.62, forward=0.06, long_run=0.03, gross=0.55, net=0.30, roe=0.0, de=2.50, div=0.022, payout=0.55,
                drivers=["Franchise model resilience", "Menu innovation", "Digital + delivery"], risks=["Consumer softness", "Labor costs", "Franchisee economics"], moat="Global QSR franchise scale"),
    "DIS": dict(revenue_10y_ago=55.6e9, eps_10y_ago=5.33, forward=0.06, long_run=0.035, gross=0.40, net=0.10, roe=0.08, de=1.00, div=0.008, payout=0.20,
                drivers=["Streaming profitability", "Parks recovery", "IP portfolio"], risks=["Streaming churn", "Linear decline", "Theme-park cyclicality"], moat="Global entertainment IP"),
    "NFLX": dict(revenue_10y_ago=6.2e9, eps_10y_ago=0.87, forward=0.11, long_run=0.04, gross=0.42, net=0.15, roe=0.25, de=0.60, div=0.0, payout=0.0,
                 drivers=["Global subscriber scale", "Ad-supported tier", "Content flywheel"], risks=["Content costs", "Competition", "Password-sharing clampdowns"], moat="Streaming scale + original content"),
    "ADBE": dict(revenue_10y_ago=4.9e9, eps_10y_ago=1.63, forward=0.09, long_run=0.04, gross=0.88, net=0.28, roe=0.32, de=0.40, div=0.0, payout=0.0,
                 drivers=["Creative Cloud subscription", "Document cloud", "AI co-pilots"], risks=["AI disruption of creative tools", "SaaS competition", "FX"], moat="Creative software standard"),
    "CRM": dict(revenue_10y_ago=5.7e9, eps_10y_ago=-0.24, forward=0.10, long_run=0.04, gross=0.75, net=0.11, roe=0.05, de=0.80, div=0.0, payout=0.0,
                drivers=["CRM category leadership", "Data Cloud", "Agentforce AI"], risks=["Slowing growth", "Integration fatigue", "Competition"], moat="Cloud CRM + ecosystem"),
    "LLY": dict(revenue_10y_ago=21.0e9, eps_10y_ago=2.49, forward=0.22, long_run=0.05, gross=0.80, net=0.20, roe=0.60, de=1.00, div=0.007, payout=0.20,
                drivers=["GLP-1 (weight/diabetes)", "Pipeline breadth", "Pricing power"], risks=["Competition", "Reimbursement", "Production capacity"], moat="Pharma pipeline leadership"),
    "MRK": dict(revenue_10y_ago=39.8e9, eps_10y_ago=2.85, forward=0.07, long_run=0.03, gross=0.72, net=0.22, roe=0.60, de=1.20, div=0.030, payout=0.45,
                drivers=["Keytruda breadth", "Oncology franchise", "Animal health"], risks=["Keytruda LOE", "R&D risk", "Pricing"], moat="Immuno-oncology leadership"),
    "PFE": dict(revenue_10y_ago=52.8e9, eps_10y_ago=2.00, forward=0.05, long_run=0.03, gross=0.65, net=0.20, roe=0.10, de=0.60, div=0.060, payout=0.90,
                drivers=["Pipeline resets", "Oncology/immunology", "M&A optionality"], risks=["COVID-era fade", "Patent cliffs", "Pipeline risk"], moat="Pharma scale + manufacturing"),
    "ABBV": dict(revenue_10y_ago=16.0e9, eps_10y_ago=1.91, forward=0.06, long_run=0.03, gross=0.75, net=0.20, roe=0.35, de=2.10, div=0.036, payout=0.55,
                drivers=["Humira resilience", "Rinvoq/Skyrizi", "Neurology pipeline"], risks=["Drug LOEs", "Biosimilar competition", "Leverage"], moat="Specialty-pharma franchises"),
    "AMD": dict(revenue_10y_ago=4.0e9, eps_10y_ago=-0.68, forward=0.22, long_run=0.05, gross=0.50, net=0.10, roe=0.08, de=0.30, div=0.0, payout=0.0,
                drivers=["Data-centre GPUs", "Instinct AI accelerators", "Server share gains"], risks=["Competition from NVIDIA", "Cyclicality", "Execution"], moat="x86 + accelerator portfolio"),
    "QCOM": dict(revenue_10y_ago=23.6e9, eps_10y_ago=3.55, forward=0.10, long_run=0.035, gross=0.56, net=0.25, roe=0.55, de=0.70, div=0.022, payout=0.40,
                drivers=["Smartphone SoC", "Edge AI", "Licensing royalties"], risks=["Handset cycle", "Licensing disputes", "Competition"], moat="Cellular IP + modem leadership"),
    "COST": dict(revenue_10y_ago=116.2e9, eps_10y_ago=5.29, forward=0.09, long_run=0.035, gross=0.13, net=0.027, roe=0.28, de=0.15, div=0.008, payout=0.25,
                drivers=["Membership moat", "Volume growth", "Expansion"], risks=["Inflation-moderated traffic", "Wage pressure", "E-commerce"], moat="Membership club economics"),
    "NKE": dict(revenue_10y_ago=32.4e9, eps_10y_ago=2.16, forward=0.05, long_run=0.03, gross=0.44, net=0.10, roe=0.30, de=0.70, div=0.015, payout=0.30,
                drivers=["Brand strength", "DTC / direct", "China recovery"], risks=["Category inventory", "China geopolitics", "Competition"], moat="Global athletic brand"),
    "ACN": dict(revenue_10y_ago=32.5e9, eps_10y_ago=4.29, forward=0.07, long_run=0.035, gross=0.32, net=0.11, roe=0.30, de=0.20, div=0.015, payout=0.35,
                drivers=["Digital transformation", "GenAI consulting", "Recurring managed services"], risks=["Consulting cyclicality", "Attrition", "Utilization"], moat="Enterprise consulting scale"),
    "CAT": dict(revenue_10y_ago=38.5e9, eps_10y_ago=3.56, forward=0.06, long_run=0.03, gross=0.35, net=0.12, roe=0.30, de=1.10, div=0.017, payout=0.30,
                drivers=["Infrastructure capex", "Energy & transportation", "Services"], risks=["Cyclicality", "China slowdown", "Commodity inputs"], moat="Heavy-equipment brand + dealer network"),
    "GS": dict(revenue_10y_ago=33.5e9, eps_10y_ago=16.30, forward=0.06, long_run=0.03, gross=0.0, net=0.25, roe=0.12, de=3.50, div=0.020, payout=0.20,
              drivers=["IB/wealth franchise", "Equity markets", "Asset mgmt"], risks=["Markets volatility", "Regulation", "Compensation"], moat="Capital-markets franchise"),
    "MS": dict(revenue_10y_ago=36.0e9, eps_10y_ago=2.90, forward=0.06, long_run=0.03, gross=0.0, net=0.22, roe=0.14, de=3.00, div=0.030, payout=0.40,
              drivers=["Wealth mgmt", "Markets", "Investment banking"], risks=["Market downturns", "Regulation", "Rate path"], moat="Wealth + institutional franchise"),
    "BAC": dict(revenue_10y_ago=83.7e9, eps_10y_ago=0.71, forward=0.05, long_run=0.03, gross=0.0, net=0.24, roe=0.10, de=3.20, div=0.028, payout=0.30,
                drivers=["NII leverage", "Consumer deposits", "Markets"], risks=["Credit cycle", "Rate path", "Legacy litigation"], moat="US banking scale"),
    "T": dict(revenue_10y_ago=163.8e9, eps_10y_ago=2.20, forward=0.02, long_run=0.02, gross=0.55, net=0.10, roe=0.08, de=2.50, div=0.060, payout=0.60,
              drivers=["Wireless scale", "Fiber build", "Cost synergies"], risks=["Elevated leverage", "Competitive pricing", "Capex"], moat="US network scale"),
    "VZ": dict(revenue_10y_ago=126.0e9, eps_10y_ago=2.85, forward=0.02, long_run=0.02, gross=0.58, net=0.12, roe=0.12, de=2.20, div=0.065, payout=0.55,
               drivers=["Wireless subscriber base", "Fios/fiber", "SMB growth"], risks=["Competitive wireless", "Capex intensity", "Debt"], moat="US network scale"),
    "UBER": dict(revenue_10y_ago=3.8e9, eps_10y_ago=-3.90, forward=0.15, long_run=0.05, gross=0.40, net=0.08, roe=0.10, de=0.90, div=0.0, payout=0.0,
                 drivers=["Mobility + delivery flywheel", "Advertising", "Autonomous optionality"], risks=["Regulation", "Driver supply", "Auto disruption"], moat="Two-sided marketplace liquidity"),
    "PLTR": dict(revenue_10y_ago=0.7e9, eps_10y_ago=-0.15, forward=0.25, long_run=0.06, gross=0.80, net=0.10, roe=0.10, de=0.20, div=0.0, payout=0.0,
                 drivers=["AIP platform", "Commercial expansion", "Gov traction"], risks=["Customer concentration", "High valuation", "Near-cyclicality"], moat="Gov/enterprise data platform"),
    "SHOP": dict(revenue_10y_ago=0.4e9, eps_10y_ago=-0.35, forward=0.18, long_run=0.05, gross=0.70, net=0.12, roe=0.12, de=0.30, div=0.0, payout=0.0,
                 drivers=["Commerce OS", "Payments/margin", "AI tools"], risks=["SMB churn", "Competition", "Consumer spending"], moat="Merchant ecosystem"),
    "SNOW": dict(revenue_10y_ago=0.2e9, eps_10y_ago=-1.10, forward=0.22, long_run=0.05, gross=0.67, net=-0.30, roe=-0.5, de=0.10, div=0.0, payout=0.0,
                drivers=["Data-cloud consumption", "AI/ML workloads", "International"], risks=["Consumption volatility", "Losses", "Capex"], moat="Analytics platform switching costs"),
    "PYPL": dict(revenue_10y_ago=5.2e9, eps_10y_ago=1.25, forward=0.06, long_run=0.035, gross=0.45, net=0.13, roe=0.15, de=0.40, div=0.0, payout=0.0,
                 drivers=["Branded checkout", "Braintree/omnichannel", "Venmo monetisation"], risks=["Margins", "Competition/BNPL", "Slowing volumes"], moat="Digital-payments brand"),
    "NOW": dict(revenue_10y_ago=0.7e9, eps_10y_ago=-0.65, forward=0.20, long_run=0.05, gross=0.80, net=0.08, roe=0.05, de=0.40, div=0.0, payout=0.0,
                drivers=["ITSM leadership", "AI agents/workflow", "Large-deal growth"], risks=["Premium valuation", "Competition", "Macro IT budgets"], moat="Enterprise workflow platform"),
}

# Long-run growth for curated names defaults to the sector floor unless overridden.
for _sym, _p in _CURATED.items():
    _p.setdefault("long_run", _default_long_run_growth(_p.get("_sector", "Technology")))


# Purpose: Define the class `CompanyProfileData` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CompanyProfileStore:
    """Read-only catalogue that resolves a symbol to a CompanyProfile.

    Curated tickers return analyst-labelled values; everything else is
    synthesised from sector base economics and clearly tagged "estimated".
    """

    def __init__(self) -> None:
        self._cache: Dict[str, CompanyProfile] = {}

    def get(self, symbol: str, name: str = "", sector: str = "Technology", industry: str = "") -> CompanyProfile:
        key = symbol.upper()
        if key in self._cache:
            return self._cache[key]
        profile = self._build(key, name, sector, industry)
        self._cache[key] = profile
        return profile

    def _build(self, symbol: str, name: str, sector: str, industry: str) -> CompanyProfile:
        curated = _CURATED.get(symbol)
        if curated is not None:
            base = SECTOR_BASE.get(sector, SECTOR_BASE["Technology"])
            moat, drivers, risks = SECTOR_NARRATIVE.get(sector, SECTOR_NARRATIVE["Technology"])
            return CompanyProfile(
                symbol=symbol, name=name or symbol, sector=sector, industry=industry,
                revenue_10y_ago=curated["revenue_10y_ago"],
                eps_10y_ago=curated["eps_10y_ago"],
                hist_revenue_cagr=curated.get("hist_rev_cagr", 0.0),
                hist_eps_cagr=curated.get("hist_eps_cagr", 0.0),
                hist_cagr_source="analyst_estimate",
                forward_growth_pct=curated["forward"],
                long_run_growth_pct=curated["long_run"],
                gross_margin_pct=curated["gross"], net_margin_pct=curated["net"],
                roe_pct=curated["roe"], debt_to_equity=curated["de"],
                dividend_yield_pct=curated["div"], payout_ratio_pct=curated["payout"],
                growth_drivers=curated.get("drivers", drivers),
                key_risks=curated.get("risks", risks),
                moat=curated.get("moat", moat),
            )
        base = SECTOR_BASE.get(sector, SECTOR_BASE["Technology"])
        moat, drivers, risks = SECTOR_NARRATIVE.get(sector, SECTOR_NARRATIVE["Technology"])
        return CompanyProfile(
            symbol=symbol, name=name or symbol, sector=sector, industry=industry,
            hist_cagr_source="estimated",
            forward_growth_pct=_sector_forward_growth(sector),
            long_run_growth_pct=_default_long_run_growth(sector),
            gross_margin_pct=base["gross"], net_margin_pct=base["net"],
            roe_pct=base["roe"], debt_to_equity=base["de"],
            dividend_yield_pct=base["div"], payout_ratio_pct=base["payout"],
            growth_drivers=drivers, key_risks=risks, moat=moat,
        )


# Purpose: Define the function `_sector_forward_growth` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _sector_forward_growth(sector: str) -> float:
    return SECTOR_BASE.get(sector, SECTOR_BASE["Technology"])["forward"]


# Lazy singleton so every analyser shares the same catalogue and caches.
_profile_store: CompanyProfileStore = None  # type: ignore[assignment]


# Purpose: Define the function `get_company_profile` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def get_company_profile(symbol: str, name: str = "", sector: str = "Technology", industry: str = "") -> CompanyProfile:
    global _profile_store
    if _profile_store is None:
        _profile_store = CompanyProfileStore()
    return _profile_store.get(symbol, name=name, sector=sector, industry=industry)