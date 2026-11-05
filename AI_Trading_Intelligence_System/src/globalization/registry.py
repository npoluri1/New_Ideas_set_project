"""Global regime registry — read-only helpers over the 196-country dataset.

Encapsulates lookup, filtering, flag emoji rendering, and jurisdiction gating so
API handlers stay thin and policy lives in one place. All methods are pure and
never touch PII or user state (multi-country users are handled by src/trading/user_context.py).
"""
# AUTO-DOCUMENTATION: logical comments: src/globalization/registry.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

from typing import Any, Dict, List

from src.globalization.countries_data import COUNTRIES, TOTAL_COUNTRIES


# Purpose: Define the class `GlobalRegistry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GlobalRegistry:
    """Index over the 196-country regime table with lookup and filter helpers."""

    def __init__(self, rows: List[Dict[str, Any]]):
        self._by_iso2: Dict[str, Dict[str, Any]] = {}
        self._by_iso3: Dict[str, Dict[str, Any]] = {}
        for row in rows:
            iso2 = (row.get("iso2") or "").upper()
            iso3 = (row.get("iso3") or "").upper()
            if iso2:
                self._by_iso2[iso2] = row
            if iso3:
                self._by_iso3[iso3] = row

    def get(self, iso2_or_iso3: str) -> Dict[str, Any]:
        key = iso2_or_iso3.strip().upper()
        row = self._by_iso2.get(key) or self._by_iso3.get(key)
        if row is None:
            raise KeyError(f"Unknown country code: {iso2_or_iso3}")
        return dict(row)

    def all(self) -> List[Dict[str, Any]]:
        return [dict(r) for r in self._by_iso2.values()]

    def launch(self) -> List[Dict[str, Any]]:
        return [dict(r) for r in self._by_iso2.values() if r.get("launch")]

    @staticmethod
    def flag(iso2: str) -> str:
        letters = iso2.strip().upper()
        if len(letters) != 2 or not letters.isalpha():
            return ""
        # Regional indicator symbols render as a flag on modern OSes/browsers.
        return "".join(chr(0x1F1E6 + (ord(ch) - ord("A"))) for ch in letters)

    def regions(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for row in self._by_iso2.values():
            region = row.get("region") or "unknown"
            counts[region] = counts.get(region, 0) + 1
        return counts

    def stats(self) -> Dict[str, Any]:
        by_risk: Dict[str, int] = {}
        for row in self._by_iso2.values():
            risk = row.get("sanctionsRisk") or "low"
            by_risk[risk] = by_risk.get(risk, 0) + 1
        return {
            "total_countries": TOTAL_COUNTRIES,
            "indexed": len(self._by_iso2),
            "regions": self.regions(),
            "eu_members": sum(1 for r in self._by_iso2.values() if r.get("eu")),
            "crypto_allowed": sum(1 for r in self._by_iso2.values() if r.get("cryptoAllowed")),
            "education_only": sum(1 for r in self._by_iso2.values() if r.get("educationOnly")),
            "launch": len(self.launch()),
            "sanctions_risk": by_risk,
        }

    def gated_for(self, iso2: str) -> Dict[str, Any]:
        """Return the execution gating summary for a jurisdiction."""
        row = self.get(iso2)
        reasons: List[str] = []
        if row.get("educationOnly"):
            reasons.append("education-only regime: real execution via licensed broker partner required")
        if (row.get("sanctionsRisk") or "low") in ("elevated", "high"):
            reasons.append(f"sanctions risk '{row.get('sanctionsRisk')}': restricted by policy")
        if not row.get("cryptoAllowed", True):
            reasons.append("crypto trading not allowed in this jurisdiction")
        return {
            "iso2": iso2,
            "education_only": bool(row.get("educationOnly")),
            "crypto_allowed": bool(row.get("cryptoAllowed", True)),
            "sanctions_risk": row.get("sanctionsRisk", "low"),
            "gated": len(reasons) > 0,
            "reasons": reasons,
        }