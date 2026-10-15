"""Harness H for the chat tests: temp DB, stub market data, patched `litellm.acompletion`."""
from __future__ import annotations

import os
import tempfile
import uuid
from types import SimpleNamespace

import litellm
import pytest
from fastapi.testclient import TestClient

from app.main import app
from db import init_db
from db.connection import get_connection
from market_data import PriceQuote

PRICES = {"AAPL": 190.0, "GOOGL": 175.0, "MSFT": 400.0, "TSLA": 250.0}
SEEDED = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"]


class StubProvider:
    """Fixed quotes; seeded tickers not listed quote 100.0. `track`/`untrack` are no-ops."""

    def __init__(self) -> None:
        self.prices = {t: PRICES.get(t, 100.0) for t in SEEDED}

    def get_price(self, ticker):
        if ticker not in self.prices:
            return None
        p = self.prices[ticker]
        return PriceQuote(ticker, p, p, "2026-10-14T00:00:00.000Z", "flat")

    def track(self, ticker):
        pass

    def untrack(self, ticker):
        pass

    def tracked_tickers(self):
        return set(self.prices)


class SeedingStub(StubProvider):
    """A ticker has no quote until `track()` is called for it (simulator behaviour)."""

    def track(self, ticker):
        self.prices.setdefault(ticker, 100.0)


class FakeLiteLLM:
    def __init__(self) -> None:
        self.calls: list[dict] = []
        self.content: object = '{"message": "ok"}'
        self.exc: BaseException | None = None
        self.fail_if_called = False

    async def __call__(self, **kwargs):
        self.calls.append(kwargs)
        if self.fail_if_called:
            raise AssertionError("litellm.acompletion must not be called")
        if self.exc is not None:
            raise self.exc
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=self.content))])

    def reply(self, text: str) -> None:
        self.content = text


@pytest.fixture
def fake_litellm(monkeypatch) -> FakeLiteLLM:
    fake = FakeLiteLLM()
    monkeypatch.setattr(litellm, "acompletion", fake)
    monkeypatch.delenv("LLM_MOCK", raising=False)
    return fake


@pytest.fixture
def db_file(monkeypatch):
    path = os.path.join(tempfile.mkdtemp(), "test.db")
    monkeypatch.setenv("DB_PATH", path)
    import db.connection as connection_module

    monkeypatch.setattr(connection_module, "DB_PATH", path)
    init_db(path)
    return path


@pytest.fixture
def provider(monkeypatch):
    p = StubProvider()
    monkeypatch.setattr(app.state, "market_data_provider", p, raising=False)
    return p


@pytest.fixture
def client(db_file, provider, fake_litellm):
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


def count(table: str) -> int:
    return db_rows(f"SELECT COUNT(*) c FROM {table}")[0]["c"]


def cash() -> float:
    return db_rows("SELECT cash_balance c FROM users_profile WHERE id='default'")[0]["c"]


def insert_chat_row(role: str, content: str, created_at: str, actions: str | None = None) -> None:
    conn = get_connection()
    with conn:
        conn.execute(
            "INSERT INTO chat_messages (id, user_id, role, content, actions, created_at) VALUES (?,?,?,?,?,?)",
            (str(uuid.uuid4()), "default", role, content, actions, created_at),
        )
    conn.close()


class Spy:
    """Records calls to wrapped service functions in one shared ordered log."""

    def __init__(self) -> None:
        self.log: list[tuple] = []


@pytest.fixture
def spy(monkeypatch) -> Spy:
    from trading import service as trading_service
    from watchlist import service as watchlist_service

    s = Spy()
    real_trade, real_add, real_remove = (
        trading_service.execute_trade,
        watchlist_service.add_ticker,
        watchlist_service.remove_ticker,
    )

    def trade(*args, **kwargs):
        s.log.append(("execute_trade", args, kwargs))
        return real_trade(*args, **kwargs)

    async def add(*args, **kwargs):
        s.log.append(("add_ticker", args, kwargs))
        return await real_add(*args, **kwargs)

    async def remove(*args, **kwargs):
        s.log.append(("remove_ticker", args, kwargs))
        return await real_remove(*args, **kwargs)

    monkeypatch.setattr(trading_service, "execute_trade", trade)
    monkeypatch.setattr(watchlist_service, "add_ticker", add)
    monkeypatch.setattr(watchlist_service, "remove_ticker", remove)
    return s
