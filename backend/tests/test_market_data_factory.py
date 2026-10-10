"""TC-1.12 / TC-1.13 / TC-1.14 — market-data provider selection rule.

TC-1.12: `MASSIVE_API_KEY` unset -> simulator provider type.
TC-1.13: `MASSIVE_API_KEY="abc123"` -> Massive provider type.
TC-1.14: `MASSIVE_API_KEY=" "` (whitespace-only) -> simulator (assumption A3).
"""

import pytest

from market_data.factory import get_market_data_provider


@pytest.fixture(autouse=True)
def _clear_env(monkeypatch):
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)


def _provider_name():
    return get_market_data_provider().provider_name


def test_TC_1_12_unset_key_selects_simulator(monkeypatch):
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)
    assert _provider_name() == "simulator"


def test_TC_1_12_empty_key_selects_simulator(monkeypatch):
    monkeypatch.setenv("MASSIVE_API_KEY", "")
    assert _provider_name() == "simulator"


def test_TC_1_13_nonempty_key_selects_massive(monkeypatch):
    monkeypatch.setenv("MASSIVE_API_KEY", "abc123")
    assert _provider_name() == "massive"


def test_TC_1_14_whitespace_only_key_selects_simulator(monkeypatch):
    monkeypatch.setenv("MASSIVE_API_KEY", " ")
    assert _provider_name() == "simulator"