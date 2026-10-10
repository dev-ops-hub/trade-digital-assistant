import dataclasses
import re
from pathlib import Path

import pytest

from market_data import MarketDataProvider, PriceQuote
from market_data.cache import PriceCache

QUOTE = PriceQuote(
    ticker="AAPL",
    price=190.0,
    previous_price=189.5,
    timestamp="2026-01-01T00:00:00Z",
    change_direction="up",
)


def test_TC_1_15_price_quote_has_five_frozen_fields():
    assert (QUOTE.ticker, QUOTE.price, QUOTE.previous_price) == ("AAPL", 190.0, 189.5)
    assert QUOTE.timestamp == "2026-01-01T00:00:00Z"
    assert QUOTE.change_direction == "up"
    assert [f.name for f in dataclasses.fields(PriceQuote)] == [
        "ticker",
        "price",
        "previous_price",
        "timestamp",
        "change_direction",
    ]
    with pytest.raises(dataclasses.FrozenInstanceError):
        QUOTE.price = 1.0  # type: ignore[misc]


def test_TC_1_16_cache_set_get_roundtrip():
    cache = PriceCache()
    cache.set("AAPL", QUOTE)
    assert cache.get("AAPL") is QUOTE
    assert cache.get("MSFT") is None
    assert cache.get_all() == {"AAPL": QUOTE}
    assert cache.tickers() == {"AAPL"}


class _StubProvider:
    """Minimal MarketDataProvider-conformant stub."""

    def __init__(self):
        self._tracked: set[str] = set()

    async def start(self) -> None: ...

    async def stop(self) -> None: ...

    def get_price(self, ticker):
        return None

    def tracked_tickers(self):
        return set(self._tracked)

    def track(self, ticker):
        self._tracked.add(ticker)

    def untrack(self, ticker):
        self._tracked.discard(ticker)


def test_TC_1_17_track_accepts_arbitrary_ticker_string():
    provider: MarketDataProvider = _StubProvider()
    provider.track("ZZZZ-nonstandard")
    assert "ZZZZ-nonstandard" in provider.tracked_tickers()
    assert provider.get_price("ZZZZ-nonstandard") is None


def test_TC_1_17_protocol_declares_contract_methods():
    for name in ("start", "stop", "get_price", "tracked_tickers", "track", "untrack"):
        assert hasattr(MarketDataProvider, name)


def test_TC_1_21_market_data_has_no_simulator_or_rest_code():
    pattern = re.compile(
        r"gbm|geometric|brownian|correlat|massive.*poll|requests\.get|httpx\.", re.IGNORECASE
    )
    root = Path(__file__).resolve().parent.parent / "market_data"
    offenders = [str(p) for p in root.rglob("*.py") if pattern.search(p.read_text())]
    assert offenders == []
