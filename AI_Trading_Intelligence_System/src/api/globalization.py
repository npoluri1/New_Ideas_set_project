"""Globalisation & country regime API — 196-country registry served over REST.

Bridges the shared TradeWorld regime data (src/globalization/countries_data.py) into
the FastAPI platform under /api/v1/global/* so every service can gate by
jurisdiction (sanctions risk, EU, crypto allowance, education-only default).

All responses are public, deterministic, and PII-free.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/global.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query

from src.globalization import registry as reg

router = APIRouter(prefix="/global", tags=["global"])


# Purpose: Define the async function `list_countries` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/countries")
async def list_countries(
    region: Optional[str] = Query(None, description="Filter by region (apac|emea|africa|mena|americas)"),
    sanctions_risk: Optional[str] = Query(None, description="Filter by sanctions risk (low|elevated|high)"),
    eu: Optional[bool] = Query(None, description="Filter by EU membership"),
    launch: Optional[bool] = Query(None, description="Filter to launch markets only"),
    crypto_allowed: Optional[bool] = Query(None, description="Filter by crypto allowance"),
    q: Optional[str] = Query(None, description="Free-text search on name / iso2 / iso3"),
):
    rows = reg.all()
    if region:
        rows = [r for r in rows if r.get("region") == region]
    if sanctions_risk:
        rows = [r for r in rows if r.get("sanctionsRisk") == sanctions_risk]
    if eu is not None:
        rows = [r for r in rows if bool(r.get("eu")) == eu]
    if launch is not None:
        rows = [r for r in rows if bool(r.get("launch")) == launch]
    if crypto_allowed is not None:
        rows = [r for r in rows if bool(r.get("cryptoAllowed", True)) == crypto_allowed]
    if q:
        needle = q.strip().lower()
        rows = [
            r for r in rows
            if needle in (r.get("name") or "").lower()
            or needle in (r.get("iso2") or "").lower()
            or needle in (r.get("iso3") or "").lower()
        ]
    rows.sort(key=lambda r: r.get("name") or "")
    return {"count": len(rows), "countries": rows}


# Purpose: Define the async function `get_country` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/countries/{iso2_or_iso3}")
async def get_country(iso2_or_iso3: str):
    try:
        row = reg.get(iso2_or_iso3)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown country code: {iso2_or_iso3}")
    return {"country": row, "gating": reg.gated_for(row["iso2"])}


# Purpose: Define the async function `list_regions` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/regions")
async def list_regions():
    return {"regions": reg.regions()}


# Purpose: Define the async function `get_locales` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/locales")
async def get_locales():
    from src.globalization.countries_data import SUPPORTED_APP_LOCALES
    return {"app_locales": SUPPORTED_APP_LOCALES, "rtl": ["ar", "he", "ur", "fa"]}


# Purpose: Define the async function `get_disclaimer` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/disclaimer")
async def get_disclaimer():
    from src.globalization.countries_data import DISCLAIMER
    return {"disclaimer": DISCLAIMER}


# Purpose: Define the async function `get_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/stats")
async def get_stats():
    return reg.stats()