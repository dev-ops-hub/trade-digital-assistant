"""Sprint 4 fixtures: temp DB, price cache, simulator/Massive providers, TestClient."""
from __future__ import annotations

import os
import tempfile
from datetime import datetime, timezone

import pytest
from fastapi.testclient import TestClient

from app.main import app
from db import init_db
from db.connection import get_connection
from market_data.cache import PriceCache
from market_data.massive.client import MassiveMarketDataProvider
from market_data.simulator.provider import SimulatorMarketDataProvider
from watchlist import service


@pytest.fixture
def db_file(monkeypatch):
    return _make_db(monkeypatch, clear_watchlist=True)


def _make_db(monkeypatch, clear_watchlist):
    path = os.path.join(tempfile.mkdtemp(), "test.db")
    monkeypatch.setenv("DB_PATH", path)
    import db.connection as connection_module

    monkeypatch.setattr(connection_module, "DB_PATH", path)
    init_db(path)
    if clear_watchlist:
        conn = get_connection()
        with conn:
            conn.execute("DELETE FROM watchlist")
        conn.close()
    return path


@pytest.fixture
def cache():
    PriceCache._reset()
    c = PriceCache()
    yield c
    PriceCache._reset()


@pytest.fixture
def sim(cache, monkeypatch):
    p = SimulatorMarketDataProvider(cache=cache, tickers=set())
    service.set_provider(p)
    monkeypatch.setattr(app.state, "market_data_provider", p, raising=False)
    return p


class FakeHttp:
    """Scripted Massive HTTP: maps a tickers-or-path key to (status, body)."""

    def __init__(self):
        self.calls: list[tuple[str, dict]] = []
        self.responder = lambda url, params: (200, {"status": "OK", "tickers": []})

    async def __call__(self, url, params):
        self.calls.append((url, dict(params)))
        return self.responder(url, params)


@pytest.fixture
def http():
    return FakeHttp()


@pytest.fixture
def massive(cache, http, monkeypatch):
    p = MassiveMarketDataProvider(api_key="x", tier="free", cache=cache, http_get=http)
    service.set_provider(p)
    monkeypatch.setattr(app.state, "market_data_provider", p, raising=False)
    return p


def snapshot_item(ticker, price, prev=None):
    return {"ticker": ticker, "lastTrade": {"p": price}, "prevDay": {"c": prev or price}}


def add_row(ticker, added_at=None, table="watchlist"):
    conn = get_connection()
    with conn:
        if table == "watchlist":
            conn.execute(
                "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?,?,?,?)",
                (f"id-{ticker}", "default", ticker, added_at or datetime.now(timezone.utc).isoformat()),
            )
        else:
            conn.execute(
                "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) VALUES (?,?,?,?,?,?)",
                (f"p-{ticker}", "default", ticker, 10.0, 100.0, "2026-10-14T00:00:00Z"),
            )
    conn.close()


def rows(sql, params=()):
    conn = get_connection()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


@pytest.fixture
def make_client(db_file, cache):
    def _make(provider):
        app.state.market_data_provider = provider
        app.state.price_cache = cache
        return TestClient(app)

    yield _make
    from portfolio.snapshots import stop_snapshot_task

    stop_snapshot_task()
