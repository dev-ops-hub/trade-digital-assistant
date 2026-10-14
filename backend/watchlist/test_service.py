"""TC-4.5, 4.6, 4.8, 4.10-4.15: watchlist service."""
from __future__ import annotations

import asyncio

import pytest

from market_data.massive.client import QuoteResult
from watchlist import service
from watchlist.conftest import add_row, rows, snapshot_item
from watchlist.service import (
    NOT_FOUND_MESSAGE,
    WatchlistError,
    WatchlistNotFoundError,
    WatchlistResult,
    add_ticker,
    remove_ticker,
)


@pytest.mark.asyncio
async def test_tc_4_5_simulator_add_seeds_price(db_file, sim, cache):
    assert await add_ticker("default", "PYPL") == WatchlistResult("added", "PYPL")
    assert len(rows("SELECT 1 FROM watchlist WHERE ticker='PYPL'")) == 1
    assert 50 <= cache.get("PYPL").price <= 300


@pytest.mark.asyncio
async def test_tc_4_6_massive_unresolved_raises(db_file, massive, http):
    http.responder = lambda u, p: (404, None)
    with pytest.raises(WatchlistError):
        await add_ticker("default", "ZZZZZNOTREAL")
    assert rows("SELECT 1 FROM watchlist") == []
    assert "ZZZZZNOTREAL" not in massive.tracked_tickers()


@pytest.mark.asyncio
async def test_massive_resolved_add_tracks(db_file, massive, http):
    http.responder = lambda u, p: (200, {"ticker": snapshot_item("PYPL", 60.0)})
    assert (await add_ticker("default", "pypl")).status == "added"
    assert "PYPL" in massive.tracked_tickers()


@pytest.mark.asyncio
async def test_tc_4_8_duplicate_skips_lookup(db_file, massive, monkeypatch):
    add_row("AAPL")
    calls = []

    async def spy(t):
        calls.append(t)
        return QuoteResult(resolved=True)

    monkeypatch.setattr(massive, "_lookup", spy)
    assert await add_ticker("default", "AAPL") == WatchlistResult("already_present", "AAPL")
    assert calls == []
    assert len(rows("SELECT 1 FROM watchlist")) == 1


def test_tc_4_10_remove_keeps_position(db_file, sim, make_client):
    add_row("AAPL")
    add_row("AAPL", table="positions")
    sim.track("AAPL")
    client = make_client(sim)
    positions_before = [dict(r) for r in rows("SELECT * FROM positions WHERE ticker='AAPL'")]
    total_before = client.get("/api/portfolio").json()["total_value"]
    assert asyncio.run(remove_ticker("default", "AAPL")).status == "removed"
    assert rows("SELECT 1 FROM watchlist WHERE ticker='AAPL'") == []
    positions_after = [dict(r) for r in rows("SELECT * FROM positions WHERE ticker='AAPL'")]
    assert positions_after == positions_before
    assert (positions_after[0]["quantity"], positions_after[0]["avg_cost"]) == (10.0, 100.0)
    assert client.get("/api/portfolio").json()["total_value"] == total_before


@pytest.mark.asyncio
async def test_tc_4_11_position_only_ticker_stays_tracked(db_file, sim):
    # positions has AAPL; watchlist has no AAPL row (a prior remove_ticker skipped untrack).
    add_row("AAPL", table="positions")
    sim.track("AAPL")
    assert rows("SELECT 1 FROM watchlist WHERE ticker='AAPL'") == []
    assert "AAPL" in sim.tracked_tickers()


@pytest.mark.asyncio
async def test_remove_untracks_when_no_position(db_file, sim):
    add_row("AAPL")
    sim.track("AAPL")
    await remove_ticker("default", "AAPL")
    assert "AAPL" not in sim.tracked_tickers()


@pytest.mark.asyncio
async def test_remove_unknown_raises_not_found(db_file, sim):
    with pytest.raises(WatchlistNotFoundError) as ei:
        await remove_ticker("default", "NOTONLIST")
    assert ei.value.message == NOT_FOUND_MESSAGE.format(ticker="NOTONLIST")


@pytest.mark.asyncio
@pytest.mark.parametrize("bad", ["", "   "])
async def test_tc_4_12_empty_ticker_rejected(db_file, sim, bad):
    with pytest.raises(WatchlistError):
        await add_ticker("default", bad)
    assert rows("SELECT 1 FROM watchlist") == []


@pytest.mark.asyncio
async def test_tc_4_13_uppercases(db_file, sim):
    await add_ticker("default", " aapl ")
    assert rows("SELECT ticker FROM watchlist")[0]["ticker"] == "AAPL"


@pytest.mark.asyncio
async def test_tc_4_14_concurrent_adds_one_row(db_file, sim):
    results = await asyncio.gather(add_ticker("default", "NEWCO"), add_ticker("default", "NEWCO"))
    assert len(rows("SELECT 1 FROM watchlist WHERE ticker='NEWCO'")) == 1
    assert {r.status for r in results} <= {"added", "already_present"}


@pytest.mark.asyncio
async def test_tc_4_15_callable_without_http(db_file, sim):
    assert isinstance(await service.add_ticker("default", "PYPL"), WatchlistResult)
    assert isinstance(await service.remove_ticker("default", "PYPL"), WatchlistResult)


@pytest.mark.asyncio
async def test_tc_4_11_remove_ticker_with_position_does_not_untrack(db_file, sim):
    """The behavior TC-4.11 describes, through remove_ticker itself."""
    add_row("AAPL")
    add_row("AAPL", table="positions")
    sim.track("AAPL")
    await remove_ticker("default", "AAPL")
    assert "AAPL" in sim.tracked_tickers()


@pytest.mark.asyncio
async def test_tc_4_14_integrity_error_branch(db_file, sim, monkeypatch):
    """Force both calls past the duplicate pre-check so the UNIQUE constraint decides."""
    monkeypatch.setattr(service, "_exists_sync", lambda u, t: False)
    results = await asyncio.gather(add_ticker("default", "NEWCO"), add_ticker("default", "NEWCO"))
    assert len(rows("SELECT 1 FROM watchlist WHERE ticker='NEWCO'")) == 1
    assert sorted(r.status for r in results) == ["added", "already_present"]


@pytest.mark.asyncio
async def test_add_remove_race_leaves_no_orphan_tracked_ticker(db_file, sim):
    """A remove committed between the insert and track() must not leave NEWCO tracked."""
    from db.connection import get_connection

    real_track = sim.track

    def track_after_concurrent_remove(ticker):
        conn = get_connection()
        with conn:
            conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker,))
        conn.close()
        real_track(ticker)

    sim.track = track_after_concurrent_remove
    await add_ticker("default", "NEWCO")
    assert "NEWCO" not in sim.tracked_tickers()


@pytest.mark.asyncio
async def test_add_remove_race_keeps_ticker_with_position(db_file, sim):
    from db.connection import get_connection

    add_row("NEWCO", table="positions")
    real_track = sim.track

    def track_after_concurrent_remove(ticker):
        conn = get_connection()
        with conn:
            conn.execute("DELETE FROM watchlist WHERE ticker = ?", (ticker,))
        conn.close()
        real_track(ticker)

    sim.track = track_after_concurrent_remove
    await add_ticker("default", "NEWCO")
    assert "NEWCO" in sim.tracked_tickers()


@pytest.mark.asyncio
async def test_untrack_failure_after_commit_does_not_raise(db_file, sim):
    add_row("AAPL")
    sim.track("AAPL")

    def boom(_t):
        raise RuntimeError("untrack failed")

    sim.untrack = boom
    assert (await remove_ticker("default", "AAPL")).status == "removed"
    assert rows("SELECT 1 FROM watchlist") == []


@pytest.mark.asyncio
async def test_resolve_provider_prefers_app_state_over_stale_global(db_file, cache, monkeypatch):
    from app.main import app
    from market_data.simulator.provider import SimulatorMarketDataProvider

    stale = SimulatorMarketDataProvider(cache=cache, tickers=set())
    live = SimulatorMarketDataProvider(cache=cache, tickers=set())
    service.set_provider(stale)
    monkeypatch.setattr(app.state, "market_data_provider", live, raising=False)
    await add_ticker("default", "PYPL")
    assert "PYPL" in live.tracked_tickers()
    assert "PYPL" not in stale.tracked_tickers()
    explicit = SimulatorMarketDataProvider(cache=cache, tickers=set())
    await add_ticker("default", "MSFT", explicit)
    assert "MSFT" in explicit.tracked_tickers()
