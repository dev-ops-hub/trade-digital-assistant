"""Massive provider startup wiring: InvalidApiKey through the app lifespan, and
factory seeding of the initial tracked tickers from the DB."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app import main as app_main
from db.connection import get_connection
from market_data.cache import PriceCache
from market_data.factory import get_market_data_provider
from market_data.massive.client import InvalidApiKey, MassiveMarketDataProvider
from watchlist.conftest import FakeHttp


def test_invalid_api_key_fails_app_startup(db_file, monkeypatch):
    http = FakeHttp()
    http.responder = lambda u, p: (401, None)
    PriceCache._reset()
    provider = MassiveMarketDataProvider(api_key="bad", tier="free", cache=PriceCache(), http_get=http)
    monkeypatch.setattr(app_main, "get_market_data_provider", lambda cache: provider)
    with pytest.raises(InvalidApiKey):
        with TestClient(app_main.app):
            pass
    assert provider._task is None
    PriceCache._reset()


def test_factory_seeds_tracked_from_watchlist_and_positions(db_file, monkeypatch):
    conn = get_connection()
    with conn:
        conn.execute(
            "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) VALUES (?,?,?,?,?,?)",
            ("p-ZZPOS", "default", "ZZPOS", 1.0, 1.0, "2026-10-14T00:00:00Z"),
        )
    seeded_watchlist = {r["ticker"] for r in conn.execute("SELECT ticker FROM watchlist").fetchall()}
    conn.close()
    assert seeded_watchlist  # default seed present
    monkeypatch.setenv("MASSIVE_API_KEY", "x")
    PriceCache._reset()
    provider = get_market_data_provider(PriceCache())
    assert isinstance(provider, MassiveMarketDataProvider)
    assert provider.tracked_tickers() == seeded_watchlist | {"ZZPOS"}
    PriceCache._reset()
