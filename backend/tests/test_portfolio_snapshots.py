"""TC-3.23-3.26: snapshots, loop cadence, history."""
import asyncio
import logging
import sqlite3

from db.connection import get_connection
from portfolio.snapshots import run_snapshot_loop
from tests.conftest import counts, db_rows


def test_tc_3_23_post_trade_snapshot_matches_portfolio(client):
    client.post("/api/portfolio/trade", json={"ticker": "AAPL", "quantity": 10, "side": "buy"})
    rows = db_rows("SELECT total_value, recorded_at FROM portfolio_snapshots")
    assert len(rows) == 1
    assert rows[0]["total_value"] == client.get("/api/portfolio").json()["total_value"] == 10000.0
    assert rows[0]["recorded_at"].endswith("Z")


def _run_loop(provider, interval, seconds):
    async def go():
        task = asyncio.create_task(run_snapshot_loop(interval, get_price=provider.get_price))
        await asyncio.sleep(seconds)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        return task

    return asyncio.run(go())


def test_tc_3_24_loop_appends_and_stops(db_file, provider):
    task = _run_loop(provider, 0.1, 0.55)
    assert task.cancelled()
    n = counts()["snapshots"]
    assert 4 <= n <= 6  # spec pins 4-6 for 0.1s ticks over 0.55s
    assert all(r["total_value"] == 10000.0 for r in db_rows("SELECT total_value FROM portfolio_snapshots"))
    _ = n


def test_tc_3_25_history_ordered_and_empty(client):
    assert client.get("/api/portfolio/history").json() == []
    conn = get_connection()
    for i, v in [(3, 30.0), (1, 10.0), (2, 20.0)]:
        conn.execute(
            "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) VALUES (?,?,?,?)",
            (f"s{i}", "default", v, f"2026-10-14T00:00:0{i}.000Z"),
        )
    conn.commit()
    conn.close()
    r = client.get("/api/portfolio/history")
    assert r.status_code == 200
    assert r.json() == [
        {"total_value": 10.0, "recorded_at": "2026-10-14T00:00:01.000Z"},
        {"total_value": 20.0, "recorded_at": "2026-10-14T00:00:02.000Z"},
        {"total_value": 30.0, "recorded_at": "2026-10-14T00:00:03.000Z"},
    ]


def test_tc_3_26_no_pruning(db_file, provider):
    _run_loop(provider, 0.05, 0.62)
    n = counts()["snapshots"]
    assert n >= 8
    _run_loop(provider, 0.05, 0.2)
    assert counts()["snapshots"] > n  # only ever grows


def test_tc_3_22_loop_vs_mid_trade_transaction(db_file, provider, monkeypatch, caplog):
    """EC-3.11: a snapshot tick during an open trade transaction never sees uncommitted
    state, is logged (not swallowed), and the loop recovers once the trade commits."""
    import portfolio.snapshots as snaps

    def short_timeout_connection():
        c = sqlite3.connect(db_file, timeout=0.05)
        c.row_factory = sqlite3.Row
        return c

    monkeypatch.setattr(snaps, "get_connection", short_timeout_connection)
    trade_conn = short_timeout_connection()
    trade_conn.isolation_level = None
    trade_conn.execute("BEGIN IMMEDIATE")
    trade_conn.execute("UPDATE users_profile SET cash_balance = 9000.0 WHERE id = 'default'")

    async def go():
        task = asyncio.create_task(run_snapshot_loop(0.05, get_price=provider.get_price))
        await asyncio.sleep(0.4)
        mid = len(db_rows("SELECT id FROM portfolio_snapshots"))
        alive = not task.done()
        trade_conn.execute("COMMIT")
        await asyncio.sleep(0.4)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        return mid, alive

    with caplog.at_level(logging.ERROR, logger="portfolio.snapshots"):
        mid, alive = asyncio.run(go())
    trade_conn.close()
    assert mid == 0 and alive
    assert any("snapshot tick failed" in r.getMessage() for r in caplog.records)
    values = [r["total_value"] for r in db_rows("SELECT total_value FROM portfolio_snapshots")]
    assert values and all(v == 9000.0 for v in values)  # only the committed state, never a half-trade
