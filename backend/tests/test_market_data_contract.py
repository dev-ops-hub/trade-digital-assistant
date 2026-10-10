"""TC-1.15 / TC-1.16 / TC-1.17 / TC-1.21 — market-data contract.

TC-1.15: `PriceQuote` constructs with all five fields and is frozen (immutable).
TC-1.16: `PriceCache.set` then `.get` round-trips; untracked `.get` -> None.
TC-1.17: `track()` accepts an arbitrary non-default ticker, no hardcoded whitelist.
TC-1.21: no GBM/correlation/Massive REST code exists in `backend/market_data/`.
"""

import dataclasses
import subprocess
from pathlib import Path

import pytest

from market_data import ChangeDirection, PriceQuote
from market_data.cache import PriceCache
from market_data.factory import _SimulatorProviderSelection


def test_TC_1_15_price_quote_has_five_fields_and_is_frozen():
    quote = PriceQuote(
        ticker="AAPL",
        price=190.0,
        previous_price=189.5,
        timestamp="2026-01-01T00:00:00Z",
        change_direction="up",
    )
    assert quote.ticker == "AAPL"
    assert quote.price == 190.0
    assert quote.previous_price == 189.5
    assert quote.timestamp == "2026-01-01T00:00:00Z"
    assert quote.change_direction == "up"

    assert set(f.name for f in dataclasses.fields(PriceQuote)) == {
        "ticker", "price", "previous_price", "timestamp", "change_direction",
    }

    with pytest.raises(dataclasses.FrozenInstanceError):
        quote.price = 200.0  # frozen dataclass must reject mutation


def test_TC_1_16_price_cache_round_trip_and_miss():
    quote = PriceQuote("AAPL", 190.0, 189.5, "2026-01-01T00:00:00Z", "up")
    cache = PriceCache()
    cache.set("AAPL", quote)

    assert cache.get("AAPL") is quote
    assert cache.get("MSFT") is None

    assert cache.tickers() == {"AAPL"}
    assert cache.get_all() == {"AAPL": quote}


def test_TC_1_17_track_accepts_arbitrary_nondefault_ticker():
    provider = _SimulatorProviderSelection()
    provider.track("ZZZZ-nonstandard")
    assert "ZZZZ-nonstandard" in provider.tracked_tickers()


def test_TC_1_17_untrack_removes_ticker():
    provider = _SimulatorProviderSelection()
    provider.track("ZZZZ-nonstandard")
    provider.untrack("ZZZZ-nonstandard")
    assert "ZZZZ-nonstandard" not in provider.tracked_tickers()


def test_TC_1_21_no_simulator_math_or_massive_rest_code_in_market_data():
    market_data_dir = Path(__file__).resolve().parent.parent / "market_data"
    patterns = [
        r"gbm",
        r"geometric",
        r"brownian",
        r"correlat",
        r"massive.*poll",
        r"requests\.get",
        r"httpx\.",
    ]
    # grep -riEI <pattern> (binary-skip) — expect no match across
    # backend/market_data/ (contract-only code).
    for pattern in patterns:
        result = subprocess.run(
            ["grep", "-riEI", pattern, str(market_data_dir)],
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0, (
            f"pattern {pattern!r} matched in market_data/ (contract-only expected):\n"
            f"{result.stdout}"
        )