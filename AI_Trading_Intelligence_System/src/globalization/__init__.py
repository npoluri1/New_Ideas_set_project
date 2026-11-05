"""Globalisation data package — 196-country regime registry for the FastAPI app.

Contains the TradeWorld 196-country regime dataset (generated `countries_data` module).
Provides country lookup, flag emoji, locale/metadata helpers, and jurisdiction-gating
helpers (sanctions risk, EU status, crypto allowance, education-only default) used by
the advisory and compliance layers.
"""
# AUTO-DOCUMENTATION: logical comments: src/globalization/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from src.globalization.countries_data import (
    COUNTRIES,
    DISCLAIMER,
    SUPPORTED_APP_LOCALES,
    TOTAL_COUNTRIES,
)
from src.globalization.registry import GlobalRegistry

registry = GlobalRegistry(COUNTRIES)

__all__ = [
    "COUNTRIES",
    "DISCLAIMER",
    "SUPPORTED_APP_LOCALES",
    "TOTAL_COUNTRIES",
    "registry",
    "GlobalRegistry",
    "find_country",
    "flag_emoji",
    "launch_countries",
]


# Purpose: Define the function `find_country` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def find_country(iso2: str) -> dict:
    return registry.get(iso2)


# Purpose: Define the function `flag_emoji` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def flag_emoji(iso2: str) -> str:
    return registry.flag(iso2)


# Purpose: Define the function `launch_countries` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def launch_countries() -> list:
    return registry.launch()