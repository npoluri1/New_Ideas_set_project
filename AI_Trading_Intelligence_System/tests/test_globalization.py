"""Tests — Globalisation API (src/api/globalization.py + src/globalization/).

Drives the 196-country regime surface in-process via Starlette TestClient.
Covers:
- /global/countries (count, regional/EU/launch/search filters)
- /global/countries/{iso2} (regulator, gating, flag)
- /global/regions, /global/locales, /global/disclaimer, /global/stats
- registry helpers: flag emoji, gated_for education-only/sanctions gating
"""
# AUTO-DOCUMENTATION: logical comments: tests/test_globalization.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.globalization import router
from src.globalization.countries_data import COUNTRIES, TOTAL_COUNTRIES
from src.globalization import registry


# Purpose: Define the function `app` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@pytest.fixture
def app():
    api = FastAPI(title="test-globalisation")
    api.include_router(router)
    return api


# Purpose: Define the function `client` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@pytest.fixture
def client(app):
    return TestClient(app)


# Purpose: Define the class `TestCountriesList` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestCountriesList:
    def test_returns_all_196(self, client):
        r = client.get("/global/countries")
        assert r.status_code == 200
        data = r.json()
        assert data["count"] == TOTAL_COUNTRIES == 196

    def test_region_filter(self, client):
        r = client.get("/global/countries", params={"region": "apac"})
        assert r.status_code == 200
        assert all(c["region"] == "apac" for c in r.json()["countries"])
        assert r.json()["count"] < 196

    def test_search(self, client):
        r = client.get("/global/countries", params={"q": "Singapore"})
        assert r.status_code == 200
        bodies = r.json()["countries"]
        assert any(c["iso2"] == "SG" for c in bodies)

    def test_unknown_region_returns_empty(self, client):
        r = client.get("/global/countries", params={"region": "atlantis"})
        assert r.status_code == 200
        assert r.json()["count"] == 0


# Purpose: Define the class `TestCountryLookup` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestCountryLookup:
    def test_singapore_regime(self, client):
        r = client.get("/global/countries/SG")
        assert r.status_code == 200
        body = r.json()
        assert body["country"]["regulator"] == "MAS"
        assert "paynow" in body["country"]["rails"]
        assert len(body["country"]["flag"]) == 2

    def test_lookup_by_iso3(self, client):
        r = client.get("/global/countries/IN")
        assert r.status_code == 200
        assert r.json()["country"]["iso3"] == "IND"

    def test_unknown_country_404(self, client):
        r = client.get("/global/countries/ZZ")
        assert r.status_code == 404

    def test_crypto_gate_flag(self, client):
        cn = client.get("/global/countries/CN").json()
        assert cn["gating"]["crypto_allowed"] is False
        assert any("crypto" in reason for reason in cn["gating"]["reasons"])


# Purpose: Define the class `TestSummaryEndpoints` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestSummaryEndpoints:
    def test_stats(self, client):
        r = client.get("/global/stats")
        assert r.status_code == 200
        s = r.json()
        assert s["total_countries"] == 196
        assert sum(s["regions"].values()) == 196
        assert set(s["regions"]) == {"apac", "emea", "africa", "mena", "americas"}

    def test_locales(self, client):
        r = client.get("/global/locales")
        assert r.status_code == 200
        assert "en" in r.json()["app_locales"]
        assert "ar" in r.json()["rtl"]

    def test_disclaimer_present(self, client):
        r = client.get("/global/disclaimer")
        assert r.status_code == 200
        assert "NOT FINANCIAL ADVICE" in r.json()["disclaimer"]

    def test_regions(self, client):
        r = client.get("/global/regions")
        assert r.status_code == 200
        assert len(r.json()["regions"]) == 5


# Purpose: Define the class `TestRegistryHelpers` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestRegistryHelpers:
    def test_flag_emoji(self):
        assert registry.flag("SG") == "\U0001F1F8\U0001F1EC"
        assert registry.flag("x") == ""

    def test_education_only_default(self):
        assert registry.gated_for("US")["education_only"] is True
        assert registry.gated_for("US")["gated"] is True

    def test_launch_markets(self):
        launches = registry.launch()
        assert len(launches) > 0
        assert any(c["iso2"] == "SG" for c in launches)

    def test_dataset_shape_is_uniform(self):
        keys = {"iso2", "iso3", "name", "region", "languages", "currency",
                "rails", "eu", "cryptoAllowed", "educationOnly", "sanctionsRisk"}
        for row in COUNTRIES:
            assert keys <= set(row.keys())
            assert len(row["iso2"]) == 2
            assert isinstance(row["languages"], list)