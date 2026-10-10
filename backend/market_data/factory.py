import os

from market_data import PriceQuote


class _NotImplementedProvider:
    """Placeholder until Sprint 2 (simulator) / Sprint 4 (Massive) supply the bodies.

    Selection logic is this sprint's deliverable; start() is the only thing that raises.
    """

    def __init__(self) -> None:
        self._tracked: set[str] = set()

    async def start(self) -> None:
        raise NotImplementedError(f"{type(self).__name__} is implemented in a later sprint")

    async def stop(self) -> None:
        return None

    def get_price(self, ticker: str) -> PriceQuote | None:
        return None

    def tracked_tickers(self) -> set[str]:
        return set(self._tracked)

    def track(self, ticker: str) -> None:
        self._tracked.add(ticker)

    def untrack(self, ticker: str) -> None:
        self._tracked.discard(ticker)


class SimulatorMarketDataProvider(_NotImplementedProvider):
    """Implemented in Sprint 2."""


class MassiveMarketDataProvider(_NotImplementedProvider):
    """Implemented in Sprint 4."""


def get_market_data_provider():
    """Resolved once at process startup, not per request."""
    key = os.environ.get("MASSIVE_API_KEY", "").strip()
    if key:
        return MassiveMarketDataProvider()
    return SimulatorMarketDataProvider()
