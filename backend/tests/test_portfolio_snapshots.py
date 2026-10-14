"""TC-3.23-3.26: snapshots, loop cadence, history."""
import asyncio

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
    assert 3 <= n <= 6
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
