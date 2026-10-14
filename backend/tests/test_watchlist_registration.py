"""TC-4.22: watchlist router is registered on app.main.app (exactly once)."""
import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from db import init_db
from market_data.cache import PriceCache
from market_data.simulator.provider import SimulatorMarketDataProvider


def test_tc_4_22_routes_registered(monkeypatch):
    path = os.path.join(tempfile.mkdtemp(), "t.db")
    monkeypatch.setenv("DB_PATH", path)
    import db.connection as c

    monkeypatch.setattr(c, "DB_PATH", path)
    init_db(path)
    PriceCache._reset()
    cache = PriceCache()
    provider = SimulatorMarketDataProvider(cache=cache, tickers={"AAPL"})
    app.state.market_data_provider = provider
    app.state.price_cache = cache
    client = TestClient(app)
    try:
        assert client.get("/api/watchlist").status_code == 200
        assert client.post("/api/watchlist", json={"ticker": "AAPL"}).json()["status"] in {"added", "already_present"}
        r = client.delete("/api/watchlist/NOTONLIST")
        assert r.status_code == 404
        assert r.json() == {"error": "Ticker 'NOTONLIST' not found on watchlist"}
    finally:
        PriceCache._reset()
    src = (Path(__file__).resolve().parents[1] / "app" / "main.py").read_text()
    assert src.count("include_router(watchlist_router)") == 1
