"""TC-2.1 through TC-2.6, TC-2.16 through TC-2.19: SimulatorMarketDataProvider tests."""
from __future__ import annotations

import asyncio

import pytest

from market_data.cache import PriceCache
from market_data.simulator.params import DEFAULT_PARAMS
from market_data.simulator.provider import SimulatorMarketDataProvider

DEFAULT_TICKERS = {"AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"}


class TestSimulatorProvider:
    def setup_method(self):
        PriceCache._reset()

    def teardown_method(self):
        PriceCache._reset()

    def test_get_price_before_start_returns_seed(self):
        """TC-2.1: get_price before start() returns the seeded quote."""
        cache = PriceCache()
        provider = SimulatorMarketDataProvider(cache=cache)
        quote = provider.get_price("AAPL")
        assert quote is not None
        assert quote.price == DEFAULT_PARAMS["AAPL"].seed_price

    @pytest.mark.asyncio
    async def test_start_stop_cycle_changes_price(self):
        """TC-2.2: start()/stop() cycle changes the price, both return without raising."""
        cache = PriceCache()
        provider = SimulatorMarketDataProvider(cache=cache)
        seed_quote = provider.get_price("AAPL")
        assert seed_quote is not None

        await provider.start()
        await asyncio.sleep(1.2)
        await provider.stop()

        assert provider._task is None or provider._task.done()

        new_quote = provider.get_price("AAPL")
        assert new_quote is not None
        assert new_quote.price != seed_quote.price

    def test_tracked_tickers_returns_default_ten(self):
        """TC-2.3: tracked_tickers() returns the exact default 10-ticker set."""
        provider = SimulatorMarketDataProvider(cache=PriceCache())
        assert provider.tracked_tickers() == DEFAULT_TICKERS

    def test_track_uncurated_ticker_gets_random_seed_in_range(self):
        """TC-2.4: track() on an uncurated ticker assigns a price in [50, 300]."""
        provider = SimulatorMarketDataProvider(cache=PriceCache())
        provider.track("PYPL")
        assert "PYPL" in provider.tracked_tickers()
        quote = provider.get_price("PYPL")
        assert quote is not None
        assert 50 <= quote.price <= 300

    def test_untrack_removes_from_tracked_set(self):
        """TC-2.5: track() then untrack() removes the ticker from tracked_tickers()."""
        provider = SimulatorMarketDataProvider(cache=PriceCache())
        provider.track("ZCORP")
        provider.untrack("ZCORP")
        assert "ZCORP" not in provider.tracked_tickers()

    @pytest.mark.asyncio
    async def test_all_six_protocol_methods_callable_directly(self):
        """TC-2.6: all six Protocol methods callable directly in isolation."""
        provider = SimulatorMarketDataProvider(cache=PriceCache())

        # tracked_tickers
        tracked = provider.tracked_tickers()
        assert isinstance(tracked, set)

        # track
        provider.track("DIRECTCALL")
        assert "DIRECTCALL" in provider.tracked_tickers()

        # get_price
        quote = provider.get_price("DIRECTCALL")
        assert quote is not None

        # untrack
        provider.untrack("DIRECTCALL")
        assert "DIRECTCALL" not in provider.tracked_tickers()

        # start
        await provider.start()
        assert provider._task is not None

        # stop
        await provider.stop()
        assert provider._task is None

    @pytest.mark.asyncio
    async def test_stop_without_start_does_not_raise(self):
        """TC-2.16: stop() without start() does not raise."""
        provider = SimulatorMarketDataProvider(cache=PriceCache())
        await provider.stop()  # should not raise

    @pytest.mark.asyncio
    async def test_double_start_does_not_spawn_second_task(self):
        """TC-2.17: calling start() twice doesn't spawn a second loop task."""
        provider = SimulatorMarketDataProvider(cache=PriceCache())
        await provider.start()
        first_task = provider._task
        await provider.start()
        second_task = provider._task
        assert first_task is second_task
        await provider.stop()

    def test_get_price_never_tracked_returns_none(self):
        """TC-2.18: get_price() for a never-tracked ticker returns None."""
        provider = SimulatorMarketDataProvider(cache=PriceCache())
        assert provider.get_price("NEVERTRACKED") is None

    @pytest.mark.asyncio
    async def test_cache_timestamps_approximately_500ms_apart(self):
        """TC-2.19: consecutive cache timestamps for a ticker are ~500ms apart."""
        from datetime import datetime

        cache = PriceCache()
        provider = SimulatorMarketDataProvider(cache=cache)
        await provider.start()
        try:
            timestamps = []
            for _ in range(5):
                await asyncio.sleep(0.5)
                quote = cache.get("AAPL")
                assert quote is not None
                timestamps.append(datetime.fromisoformat(quote.timestamp))
        finally:
            await provider.stop()

        gaps = [
            (timestamps[i + 1] - timestamps[i]).total_seconds()
            for i in range(len(timestamps) - 1)
        ]
        for gap in gaps:
            assert 0.2 <= gap <= 1.5
