from __future__ import annotations

import os

from market_data import MarketDataProvider, PriceQuote
from market_data.cache import PriceCache
from market_data.simulator.provider import SimulatorMarketDataProvider


class _NotImplementedProvider:
    """Placeholder stub — raises on any real use.

    The selection logic itself (which type is chosen based on env var) is
    what this sprint delivers; the provider bodies are later sprints' work.
    """

    async def start(self) -> None:
        msg = (
            "No market-data provider is implemented yet. "
            "Concrete providers are built in later sprints."
        )
        raise NotImplementedError(msg)

    async def stop(self) -> None:
        pass

    def get_price(self, ticker: str) -> PriceQuote | None:
        return None

    def tracked_tickers(self) -> set[str]:
        return set()

    def track(self, ticker: str) -> None:
        pass

    def untrack(self, ticker: str) -> None:
        pass


def get_market_data_provider(cache: PriceCache) -> MarketDataProvider:
    """Resolved exactly once at process startup, not re-evaluated per request."""
    key = os.environ.get("MASSIVE_API_KEY", "").strip()
    if key:
        # Return a placeholder that will be replaced by MassiveMarketDataProvider in Sprint 4
        return _NotImplementedProvider()
    return SimulatorMarketDataProvider(cache=cache)
