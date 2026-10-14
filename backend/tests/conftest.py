"""Shared Sprint 3 fixtures: temp DB, fake price provider, TestClient."""
from __future__ import annotations

import os
import tempfile

import pytest
from fastapi.testclient import TestClient

from app.main import app
from db import init_db
from db.connection import get_connection
from market_data import PriceQuote


class FakeProvider:
    """Static-price stand-in for MarketDataProvider.get_price."""

    def __init__(self, prices: dict[str, float] | None = None) -> None:
        self.prices = dict(prices or {})

    def set(self, ticker: str, price: float) -> None:
        self.prices[ticker] = price

    def get_price(self, ticker: str):
        if ticker not in self.prices:
            return None
        p = self.prices[ticker]
        return PriceQuote(ticker, p, p, "2026-10-14T00:00:00.000Z", "flat")


@pytest.fixture
def db_file(monkeypatch):
    path = os.path.join(tempfile.mkdtemp(), "test.db")
    monkeypatch.setenv("DB_PATH", path)
    import db.connection as connection_module

    monkeypatch.setattr(connection_module, "DB_PATH", path)
    init_db(path)
    return path


@pytest.fixture
def provider():
    return FakeProvider({"AAPL": 190.0, "TSLA": 250.0, "V": 200.0})


@pytest.fixture
def client(db_file, provider):
    app.state.market_data_provider = provider
    c = TestClient(app)
    yield c
    from portfolio.snapshots import stop_snapshot_task

    stop_snapshot_task()


def db_rows(sql: str, params: tuple = ()):
    conn = get_connection()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def counts() -> dict:
    return {
        "positions": db_rows("SELECT COUNT(*) c FROM positions")[0]["c"],
        "trades": db_rows("SELECT COUNT(*) c FROM trades")[0]["c"],
        "snapshots": db_rows("SELECT COUNT(*) c FROM portfolio_snapshots")[0]["c"],
        "cash": db_rows("SELECT cash_balance c FROM users_profile WHERE id='default'")[0]["c"],
    }
