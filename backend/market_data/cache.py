"""Shared in-memory price cache (PRD FR-5b, spec §3.4).

One shared instance per process. Exactly one writer (the active
`MarketDataProvider`'s background task); any number of readers (SSE handlers,
REST handlers). A price update from the writer is visible to every reader
within one update cycle, without each client triggering its own backend fetch.
"""

from market_data import PriceQuote


class PriceCache:
    """A ticker-keyed store of the latest `PriceQuote` per tracked ticker."""

    def __init__(self) -> None:
        self._quotes: dict[str, PriceQuote] = {}

    def get(self, ticker: str) -> PriceQuote | None:
        """Return the latest quote for `ticker`, or None if untracked."""
        return self._quotes.get(ticker)

    def get_all(self) -> dict[str, PriceQuote]:
        """Return a shallow copy of the full cache (ticker -> quote)."""
        return dict(self._quotes)

    def set(self, ticker: str, quote: PriceQuote) -> None:
        """Store/overwrite `quote` for `ticker` (writer-only by convention)."""
        self._quotes[ticker] = quote

    def tickers(self) -> set[str]:
        """Return the set of currently cached tickers."""
        return set(self._quotes)


__all__ = ["PriceCache"]