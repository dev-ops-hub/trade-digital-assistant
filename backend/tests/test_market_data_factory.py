"""TC-1.12, TC-1.13, TC-1.14, TC-2.20, TC-2.22: Market data factory selection tests."""
import os
from unittest.mock import patch

from market_data.cache import PriceCache
from market_data.factory import get_market_data_provider
from market_data.massive.client import MassiveMarketDataProvider
from market_data.simulator.provider import SimulatorMarketDataProvider


class TestMarketDataFactory:
    def setup_method(self):
        PriceCache._reset()
        self.env_patcher = patch.dict(os.environ, {}, clear=True)
        self.env_patcher.start()

    def teardown_method(self):
        self.env_patcher.stop()
        PriceCache._reset()

    def test_unset_key_selects_simulator(self):
        """TC-1.12: MASSIVE_API_KEY unset -> simulator provider type."""
        provider = get_market_data_provider(cache=PriceCache())
        assert isinstance(provider, SimulatorMarketDataProvider)

    def test_empty_key_selects_simulator(self):
        """TC-1.12: MASSIVE_API_KEY='' -> simulator provider type."""
        os.environ["MASSIVE_API_KEY"] = ""
        provider = get_market_data_provider(cache=PriceCache())
        assert isinstance(provider, SimulatorMarketDataProvider)

    def test_non_empty_key_selects_massive(self):
        """TC-1.13: MASSIVE_API_KEY='abc123' -> Massive provider type."""
        os.environ["MASSIVE_API_KEY"] = "abc123"
        provider = get_market_data_provider(cache=PriceCache())
        assert isinstance(provider, MassiveMarketDataProvider)

    def test_whitespace_only_key_selects_simulator(self):
        """TC-1.14: MASSIVE_API_KEY=' ' (single space) -> simulator type."""
        os.environ["MASSIVE_API_KEY"] = " "
        provider = get_market_data_provider(cache=PriceCache())
        assert isinstance(provider, SimulatorMarketDataProvider)

    def test_no_http_call_made_on_resolution(self):
        """TC-2.20: resolving the simulator branch makes no HTTP/network call."""
        with patch("httpx2.Client.request", side_effect=AssertionError("HTTP call made")), patch(
            "httpx2.AsyncClient.request", side_effect=AssertionError("HTTP call made")
        ):
            provider = get_market_data_provider(cache=PriceCache())
            assert isinstance(provider, SimulatorMarketDataProvider)

        os.environ["MASSIVE_API_KEY"] = ""
        with patch("httpx2.Client.request", side_effect=AssertionError("HTTP call made")), patch(
            "httpx2.AsyncClient.request", side_effect=AssertionError("HTTP call made")
        ):
            provider = get_market_data_provider(cache=PriceCache())
            assert isinstance(provider, SimulatorMarketDataProvider)

    def test_resolution_not_reevaluated_per_call(self):
        """TC-2.22: already-resolved provider instance unaffected by later env var mutation."""
        provider_a = get_market_data_provider(cache=PriceCache())
        assert isinstance(provider_a, SimulatorMarketDataProvider)

        os.environ["MASSIVE_API_KEY"] = "nowset"

        # provider_a remains the simulator and continues operating unchanged.
        assert isinstance(provider_a, SimulatorMarketDataProvider)
        assert provider_a.get_price("AAPL") is not None


def test_tc_4_21_massive_branch_constructed_with_same_cache():
    """TC-4.21: Massive branch builds a real provider with the identical cache."""
    PriceCache._reset()
    cache = PriceCache()
    with patch.dict(os.environ, {"MASSIVE_API_KEY": "x"}, clear=True), patch.object(
        MassiveMarketDataProvider, "__init__", return_value=None
    ) as ctor:
        provider = get_market_data_provider(cache)
    assert isinstance(provider, MassiveMarketDataProvider)
    assert ctor.call_args.kwargs["cache"] is cache
    PriceCache._reset()
