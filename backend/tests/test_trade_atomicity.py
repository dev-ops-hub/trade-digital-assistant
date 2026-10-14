"""TC-3.20-3.22, 3.28, 3.33: atomicity and isolation."""
import sqlite3
import threading
import time
from pathlib import Path

import pytest

import trading.service as service
from db.connection import get_connection
from tests.conftest import counts
from trading.service import execute_trade
from trading.validation import TradeRejectedError


def _boom(*a, **k):
    raise sqlite3.OperationalError("simulated write failure")


def test_tc_3_20_route_rolls_back_and_returns_500(client, monkeypatch):
    monkeypatch.setattr(service, "_insert_trade", _boom)
    r = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 10, "side": "buy"})
    assert r.status_code == 500
    assert set(r.json()) == {"error"}
    assert counts() == {"positions": 0, "trades": 0, "snapshots": 0, "cash": 10000.0}


def test_tc_3_33_unexpected_error_propagates_unwrapped(db_file, provider, monkeypatch):
    monkeypatch.setattr(service, "_insert_trade", _boom)
    conn = get_connection(db_file)
    try:
        with pytest.raises(sqlite3.OperationalError) as ei:
            execute_trade("AAPL", "buy", 10.0, provider=provider, connection=conn)
        assert not isinstance(ei.value, TradeRejectedError)
        assert counts() == {"positions": 0, "trades": 0, "snapshots": 0, "cash": 10000.0}
        assert conn.in_transaction is False
        probe = sqlite3.connect(db_file, timeout=0)
        try:
            probe.execute("BEGIN IMMEDIATE")
            probe.rollback()
        finally:
            probe.close()
    finally:
        conn.close()


def test_tc_3_21_concurrent_trades_serialize(client):
    results = []

    def go():
        results.append(
            client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 5, "side": "buy"}).status_code
        )

    threads = [threading.Thread(target=go) for _ in range(2)]
    [t.start() for t in threads]
    [t.join() for t in threads]
    assert results == [200, 200]
    c = counts()
    assert c["cash"] == 8100.0 and c["trades"] == 2 and c["snapshots"] == 2
    conn = get_connection()
    assert conn.execute("SELECT quantity FROM positions").fetchone()[0] == 10.0
    conn.close()


def test_tc_3_22_readers_never_see_partial_state(client, db_file):
    writer = sqlite3.connect(db_file)
    writer.execute("BEGIN IMMEDIATE")
    writer.execute("UPDATE users_profile SET cash_balance = 1.0 WHERE id='default'")
    seen = {}

    def read():
        seen["r"] = client.get("/api/portfolio").json()

    t = threading.Thread(target=read)
    t.start()
    t.join(timeout=5)
    assert seen["r"]["cash_balance"] == 10000.0  # uncommitted write invisible
    writer.commit()
    writer.close()
    assert client.get("/api/portfolio").json()["cash_balance"] == 1.0


def test_tc_3_28_no_restart_tests_this_sprint():
    here = Path(__file__).parent
    names = [
        "test_trading_validation.py", "test_shared_validation.py", "test_trade_execution.py",
        "test_average_cost.py", "test_portfolio_api.py", "test_portfolio_snapshots.py",
    ]
    banned = ["subprocess", "docker", "scripts/start", "restart"]
    for n in names:
        text = (here / n).read_text().lower()
        for b in banned:
            assert b not in text, f"{b} in {n}"
