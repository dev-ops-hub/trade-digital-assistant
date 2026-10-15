"""Sprint 9 (D9): the periodic snapshot loop starts and stops with the app lifespan.

TC-9.38 .. TC-9.45, TC-9.47. TC-9.46 is retired (merged into TC-9.39), so it has no body.

Short interval mechanism (spec section 3): `ensure_snapshot_task` always passes
`interval_seconds` explicitly, and `app.main` imports it by name, so we patch
`app.main.ensure_snapshot_task` with a wrapper calling the real function with 0.05 s.
"""
from __future__ import annotations

import gc
import asyncio
import logging
import math
import threading
import time
import warnings

import pytest
from fastapi.testclient import TestClient

from app.main import app
from db.connection import get_connection
from market_data.cache import PriceCache
from portfolio import snapshots
from portfolio.snapshots import (
    compute_total_value,
    insert_snapshot,
    read_state,
    stop_snapshot_task,
    write_snapshot_now,
)

REAL_ENSURE = snapshots.ensure_snapshot_task
INTERVAL = 0.05


@pytest.fixture(autouse=True)
def _no_leftover_snapshot_task():
    stop_snapshot_task()
    assert snapshots._task is None
    yield
    stop_snapshot_task()


@pytest.fixture
def fresh(db_file, monkeypatch):
    """Temp DB, mock LLM, simulator provider, clean PriceCache before and after."""
    monkeypatch.setenv("LLM_MOCK", "true")
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)
    PriceCache._reset()
    yield db_file
    PriceCache._reset()


@pytest.fixture
def fast_interval(monkeypatch):
    calls = []

    def wrapper(get_price, *args, **kwargs):
        calls.append(get_price)
        REAL_ENSURE(get_price, interval_seconds=INTERVAL)

    monkeypatch.setattr("app.main.ensure_snapshot_task", wrapper)
    return calls


def _rows(sql, params=()):
    conn = get_connection()
    try:
        return conn.execute(sql, params).fetchall()
    finally:
        conn.close()


def _snapshot_count() -> int:
    return _rows("SELECT COUNT(*) c FROM portfolio_snapshots")[0]["c"]


def _loop_tasks():
    """Every not-done run_snapshot_loop task still alive in any event loop."""
    gc.collect()
    out = []
    for obj in gc.get_objects():
        if isinstance(obj, asyncio.Task) and not obj.done():
            coro = obj.get_coro()
            if getattr(coro, "__name__", "") == "run_snapshot_loop":
                out.append(obj)
    return out


def test_tc_9_38_loop_running_after_startup_without_requests(fresh):
    with TestClient(app):
        t = snapshots._task
        assert t is not None
        assert not t.done()
        assert t.get_coro().__name__ == "run_snapshot_loop"


def test_tc_9_39_loop_writes_snapshots_with_no_trade(fresh, fast_interval, caplog):
    caplog.set_level(logging.DEBUG)
    with TestClient(app):
        time.sleep(0.3)
        rows = _rows("SELECT user_id, total_value FROM portfolio_snapshots")
    assert len(rows) >= 2
    assert all(r["total_value"] == 10000.0 for r in rows)
    assert all(r["user_id"] == "default" for r in rows)
    assert _rows("SELECT COUNT(*) c FROM trades")[0]["c"] == 0
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR]


def test_tc_9_40_shutdown_cancels_and_finishes_task(fresh, caplog, capfd):
    caplog.set_level(logging.DEBUG)
    with warnings.catch_warnings():
        warnings.simplefilter("error", RuntimeWarning)
        with TestClient(app):
            t = snapshots._task
            assert t is not None and not t.done()
    assert snapshots._task is None
    if not t.done():
        # spec section 3: a provider stop() that does not yield leaves the cancel unprocessed;
        # drive the task's loop once, then report the non-yielding stop() instead of passing silently
        loop = t.get_loop()
        if not loop.is_closed():
            loop.run_until_complete(asyncio.gather(t, return_exceptions=True))
        assert t.done(), "snapshot task not done after lifespan exit"
        pytest.fail("snapshot task only finished after driving its loop: provider.stop() does not yield")
    gc.collect()
    assert "Task was destroyed but it is pending" not in caplog.text
    assert "Task was destroyed but it is pending" not in capfd.readouterr().err
    assert _loop_tasks() == []


def test_tc_9_41_startup_and_routes_share_one_task(fresh):
    with TestClient(app) as client:
        task = snapshots._task
        assert task is not None
        task_id = id(task)
        r = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "side": "buy", "quantity": 1})
        assert r.status_code == 200, r.text
        assert id(snapshots._task) == task_id
        assert client.get("/api/portfolio").status_code == 200
        assert id(snapshots._task) == task_id
        assert client.get("/api/portfolio/history").status_code == 200
        assert id(snapshots._task) == task_id
        assert len(_loop_tasks()) == 1
    for _ in range(2):
        PriceCache._reset()
        with TestClient(app):
            assert snapshots._task is not None
            assert len(_loop_tasks()) == 1
    assert snapshots._task is None


def test_tc_9_42_chat_and_watchlist_only_session_still_snapshots(fresh, fast_interval):
    start = time.monotonic()
    with TestClient(app) as client:
        assert client.post("/api/chat", json={"message": "hello"}).status_code == 200
        assert client.post("/api/chat", json={"message": "how is my portfolio"}).status_code == 200
        assert client.get("/api/watchlist").status_code == 200
        time.sleep(0.3)
        n = _snapshot_count()
        elapsed = time.monotonic() - start
    assert n >= 2
    assert n <= math.ceil(elapsed / INTERVAL) + 1  # a doubled rate would be about twice this
    assert _rows("SELECT COUNT(*) c FROM trades")[0]["c"] == 0


def _assert_latest_snapshot_consistent(client):
    cash = _rows("SELECT cash_balance c FROM users_profile WHERE id='default'")[0]["c"]
    positions = _rows("SELECT ticker, quantity FROM positions")
    total = _rows("SELECT total_value t FROM portfolio_snapshots ORDER BY recorded_at DESC, rowid DESC LIMIT 1")[0]["t"]
    provider = app.state.market_data_provider
    expected = cash + sum(p["quantity"] * provider.get_price(p["ticker"]).price for p in positions)
    # the simulator may move the price a hair between commit and this read
    assert total == pytest.approx(expected, rel=0.02)


def test_tc_9_43_trades_snapshot_immediately_and_loop_keeps_running(fresh):
    # default 30 s interval: no tick can fire during the test, so every new row is the per-trade snapshot
    with TestClient(app) as client:
        before = _snapshot_count()
        r = client.post("/api/portfolio/trade", json={"ticker": "AAPL", "side": "buy", "quantity": 1})
        assert r.status_code == 200, r.text
        assert _snapshot_count() == before + 1
        _assert_latest_snapshot_consistent(client)

        r = client.post("/api/chat", json={"message": "please buy AAPL"})
        assert r.status_code == 200, r.text
        assert len(r.json()["trades_executed"]) == 1
        assert _snapshot_count() == before + 2
        _assert_latest_snapshot_consistent(client)

        assert snapshots._task is not None and not snapshots._task.done()


def test_tc_9_44_init_db_failure_blocks_loop_and_tick_failure_is_survivable(fresh, fast_interval, monkeypatch, caplog):
    def boom():
        raise RuntimeError("init_db failed")

    with monkeypatch.context() as m:
        m.setattr("app.main.init_db", boom)
        with pytest.raises(RuntimeError, match="init_db failed"):
            with TestClient(app):
                pass
    assert fast_interval == []  # ensure_snapshot_task never reached
    assert snapshots._task is None

    real_write = write_snapshot_now
    state = {"calls": 0}

    def flaky(get_price):
        state["calls"] += 1
        if state["calls"] == 1:
            raise RuntimeError("tick failed once")
        return real_write(get_price)

    monkeypatch.setattr("portfolio.snapshots.write_snapshot_now", flaky)
    caplog.set_level(logging.DEBUG)
    with TestClient(app) as client:
        time.sleep(0.4)
        assert snapshots._task is not None and not snapshots._task.done()
        assert client.get("/api/health").status_code == 200
        n = _snapshot_count()
    failures = [r for r in caplog.records if r.levelno == logging.ERROR and r.exc_info]
    assert len(failures) == 1
    assert n >= 1


def test_tc_9_45_shutdown_during_tick_leaves_no_partial_row(fresh, fast_interval, monkeypatch, caplog):
    in_txn = threading.Event()
    committed = threading.Event()
    seen_before = []
    workers = []

    def slow_tick(get_price):
        workers.append(threading.current_thread())
        conn = get_connection()
        try:
            if not in_txn.is_set():
                seen_before.append(conn.execute("SELECT COUNT(*) c FROM portfolio_snapshots").fetchone()["c"])
            conn.execute("BEGIN IMMEDIATE")
            try:
                in_txn.set()
                time.sleep(0.2)
                cash, positions = read_state(conn)
                insert_snapshot(conn, compute_total_value(cash, positions, get_price))
                conn.commit()
                committed.set()
            except Exception:
                conn.rollback()
                raise
        finally:
            conn.close()

    monkeypatch.setattr("portfolio.snapshots.write_snapshot_now", slow_tick)
    caplog.set_level(logging.DEBUG)
    with TestClient(app):
        assert in_txn.wait(5), "tick never started"
    # shutdown completed (no hang, no exception)
    assert snapshots._task is None
    # the in-flight tick must finish its commit before we count; join so the worker cannot outlive the temp DB
    assert committed.wait(5), "tick never committed"
    for w in workers:
        w.join(5)
        assert not w.is_alive(), "tick worker thread still running"
    n = seen_before[0]
    rows = _rows("SELECT total_value FROM portfolio_snapshots")
    assert len(rows) == n + 1
    assert all(r["total_value"] is not None for r in rows)
    assert _rows("PRAGMA integrity_check")[0][0] == "ok"
    gc.collect()
    assert "Task was destroyed but it is pending" not in caplog.text


def test_tc_9_47_missing_price_contributes_zero(db_file):
    conn = get_connection()
    with conn:
        conn.execute(
            "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) VALUES (?,?,?,?,?,?)",
            ("p-ZZZZ", "default", "ZZZZ", 1.0, 5.0, "2026-10-15T00:00:00Z"),
        )
    conn.close()
    write_snapshot_now(lambda ticker: None)
    rows = _rows("SELECT total_value FROM portfolio_snapshots")
    assert len(rows) == 1
    assert rows[0]["total_value"] == 10000.0
