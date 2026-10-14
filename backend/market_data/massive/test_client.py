"""TC-4.1-4.4, TC-4.16, TC-4.18-4.20: MassiveMarketDataProvider."""
from __future__ import annotations

import asyncio
import dataclasses

import pytest

from market_data import PriceQuote
from market_data.cache import PriceCache
from market_data.factory import get_market_data_provider
from market_data.massive.client import (
    InvalidApiKey,
    MassiveMarketDataProvider,
    RateLimited,
    poll_interval_for_tier,
)
from watchlist.conftest import FakeHttp, snapshot_item


@pytest.fixture
def cache():
    PriceCache._reset()
    yield PriceCache()
    PriceCache._reset()


def make(cache, http=None, tier="free"):
    return MassiveMarketDataProvider(api_key="x", tier=tier, cache=cache, http_get=http or FakeHttp())


def test_tc_4_1_factory_selects_massive(cache, monkeypatch):
    monkeypatch.setenv("MASSIVE_API_KEY", "x")
    assert isinstance(get_market_data_provider(cache), MassiveMarketDataProvider)


@pytest.mark.asyncio
async def test_tc_4_2_polls_union_of_tickers(cache):
    http = FakeHttp()
    p = make(cache, http)
    for t in ("AAPL", "GOOGL", "MSFT", "TSLA"):
        p.track(t)
    await p._poll_once()
    assert len(http.calls) == 1
    assert set(http.calls[0][1]["tickers"].split(",")) == {"AAPL", "GOOGL", "MSFT", "TSLA"}


@pytest.mark.asyncio
async def test_tc_4_3_rate_limited_poll_skips_silently(cache):
    http = FakeHttp()
    http.responder = lambda u, p: (429, None)
    p = make(cache, http)
    p.track("AAPL")
    cache.set("AAPL", PriceQuote("AAPL", 1.0, 1.0, "t", "flat"))
    before = cache.get_all()
    await p._poll_once()
    assert cache.get_all() == before


@pytest.mark.asyncio
async def test_tc_4_4_writes_quote_shape(cache):
    http = FakeHttp()
    http.responder = lambda u, p: (200, {"tickers": [snapshot_item("AAPL", 191.20, 189.0)]})
    p = make(cache, http)
    p.track("AAPL")
    cache.set("AAPL", PriceQuote("AAPL", 190.00, 190.00, "t", "flat"))
    await p._poll_once()
    q = cache.get("AAPL")
    assert isinstance(q, PriceQuote)
    d = dataclasses.asdict(q)
    assert (d["ticker"], d["price"], d["previous_price"], d["change_direction"]) == ("AAPL", 191.20, 190.00, "up")
    assert isinstance(d["timestamp"], str) and "T" in d["timestamp"]


@pytest.mark.asyncio
async def test_tc_4_16_invalid_key_fails_start(cache):
    http = FakeHttp()
    http.responder = lambda u, p: (401, None)
    p = make(cache, http)
    with pytest.raises(InvalidApiKey):
        await p.start()
    assert p._task is None


def test_tc_4_18_get_price_passthrough(cache):
    p = make(cache)
    q = PriceQuote("AAPL", 1.0, 1.0, "t", "flat")
    cache.set("AAPL", q)
    assert p.get_price("AAPL") is q
    assert p.get_price("NOPE") is None


@pytest.mark.asyncio
async def test_tc_4_19_start_stop(cache):
    http = FakeHttp()
    p = make(cache, http)
    await p.start()
    task = p._task
    assert task is not None
    await p.stop()
    assert task.done()
    n = len(http.calls)
    await asyncio.sleep(0.05)
    assert len(http.calls) == n


def test_tc_4_20_untrack_has_no_position_check(cache):
    p = MassiveMarketDataProvider("x", "free", cache, tickers={"AAPL", "MSFT"}, http_get=FakeHttp())
    p.untrack("AAPL")
    assert p.tracked_tickers() == {"MSFT"}


@pytest.mark.asyncio
async def test_lookup_resolved_unresolved_and_rate_limited(cache):
    http = FakeHttp()
    p = make(cache, http)
    http.responder = lambda u, q: (200, {"ticker": snapshot_item("AAPL", 10.0)})
    assert (await p._lookup("AAPL")).resolved is True
    http.responder = lambda u, q: (404, {"status": "NOT_FOUND"})
    assert (await p._lookup("ZZZ")).resolved is False
    http.responder = lambda u, q: (429, None)
    with pytest.raises(RateLimited):
        await p._lookup("AAPL")


def test_tier_intervals():
    assert poll_interval_for_tier("free") == 15.0
    assert poll_interval_for_tier("5") == 5.0
    assert poll_interval_for_tier("0.5") == 2.0
    assert poll_interval_for_tier("99") == 15.0


@pytest.mark.asyncio
async def test_poll_loop_survives_exception(cache):
    http = FakeHttp()
    calls = {"n": 0}

    def responder(url, params):
        calls["n"] += 1
        if calls["n"] == 2:  # first poll cycle (call 1 is the auth check)
            raise RuntimeError("boom")
        return 200, {"tickers": [snapshot_item("AAPL", 10.0)]}

    http.responder = responder
    p = make(cache, http)
    p._interval = 0.01
    p.track("AAPL")
    await p.start()
    try:
        for _ in range(100):
            if cache.get("AAPL") is not None:
                break
            await asyncio.sleep(0.02)
        assert cache.get("AAPL") is not None
        assert not p._task.done()
    finally:
        await p.stop()


@pytest.mark.asyncio
async def test_lookup_logs_real_cause_but_stays_unresolved(cache, caplog):
    http = FakeHttp()
    p = make(cache, http)
    for status, needle in ((401, "rejected the API key"), (503, "server error"), (0, "network level")):
        http.responder = lambda u, q, s=status: (s, None)
        caplog.clear()
        with caplog.at_level("INFO"):
            assert (await p._lookup("AAPL")).resolved is False
        assert needle in caplog.text
