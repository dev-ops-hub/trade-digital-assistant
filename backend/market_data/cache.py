from __future__ import annotations

from market_data import PriceQuote


class PriceCache:
    """One shared instance per process.

    Exactly one writer (the active MarketDataProvider's background task); any
    number of readers (SSE handlers, REST handlers).
    """

    def __init__(self) -> None:
        self._quotes: dict[str, PriceQuote] = {}

    def get(self, ticker: str) -> PriceQuote | None:
        return self._quotes.get(ticker)

    def get_all(self) -> dict[str, PriceQuote]:
        return dict(self._quotes)

    def set(self, ticker: str, quote: PriceQuote) -> None:
        """Writer-only by convention."""
        self._quotes[ticker] = quote

    def tickers(self) -> set[str]:
        return set(self._quotes)
