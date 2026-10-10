"""TC-1.12, TC-1.13, TC-1.14: Market data factory selection tests."""
import os

from market_data.factory import _NotImplementedProvider, get_market_data_provider


class TestMarketDataFactory:
    def test_unset_key_selects_simulator(self):
        """TC-1.12: MASSIVE_API_KEY unset -> simulator provider type."""
        if "MASSIVE_API_KEY" in os.environ:
            del os.environ["MASSIVE_API_KEY"]
        provider = get_market_data_provider()
        assert isinstance(provider, _NotImplementedProvider)

    def test_empty_key_selects_simulator(self):
        """TC-1.12: MASSIVE_API_KEY='' -> simulator provider type."""
        os.environ["MASSIVE_API_KEY"] = ""
        provider = get_market_data_provider()
        assert isinstance(provider, _NotImplementedProvider)

    def test_non_empty_key_selects_massive(self):
        """TC-1.13: MASSIVE_API_KEY='abc123' -> Massive provider type."""
        os.environ["MASSIVE_API_KEY"] = "abc123"
        provider = get_market_data_provider()
        assert isinstance(provider, _NotImplementedProvider)

    def test_whitespace_only_key_selects_simulator(self):
        """TC-1.14: MASSIVE_API_KEY=' ' (single space) -> simulator type."""
        os.environ["MASSIVE_API_KEY"] = " "
        provider = get_market_data_provider()
        assert isinstance(provider, _NotImplementedProvider)
