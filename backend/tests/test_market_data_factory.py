import pytest

from market_data.factory import (
    MassiveMarketDataProvider,
    SimulatorMarketDataProvider,
    get_market_data_provider,
)


def test_TC_1_12_unset_key_selects_simulator(monkeypatch):
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)
    assert isinstance(get_market_data_provider(), SimulatorMarketDataProvider)


def test_TC_1_13_non_empty_key_selects_massive(monkeypatch):
    monkeypatch.setenv("MASSIVE_API_KEY", "abc123")
    assert isinstance(get_market_data_provider(), MassiveMarketDataProvider)


@pytest.mark.parametrize("value", [" ", "", "   \t "])
def test_TC_1_14_blank_key_selects_simulator(monkeypatch, value):
    monkeypatch.setenv("MASSIVE_API_KEY", value)
    assert isinstance(get_market_data_provider(), SimulatorMarketDataProvider)
