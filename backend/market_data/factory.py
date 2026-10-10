from __future__ import annotations

import os

from market_data import MarketDataProvider


class _NotImplementedProvider:
    """Placeholder stub returned this sprint — raises on any real use.

    The selection logic itself (which type is chosen based on env var) is
    what this sprint delivers; the provider bodies are Sprint 2/4's work.
    """

    async def start(self) -> None:
        msg = (
            "No market-data provider is implemented yet. "
            "The simulator provider is built in Sprint 2; "
            "the Massive provider is built in Sprint 4."
        )
        raise NotImplementedError(msg)

    async def stop(self) -> None:
        pass

    def get_price(self, ticker: str) -> None:
        return None

    def tracked_tickers(self) -> set[str]:
        return set()

    def track(self, ticker: str) -> None:
        pass

    def untrack(self, ticker: str) -> None:
        pass


def get_market_data_provider() -> MarketDataProvider:
    """Resolved exactly once at process startup, not re-evaluated per request."""
    key = os.environ.get("MASSIVE_API_KEY", "").strip()
    if key:
        # Return a placeholder that will be replaced by MassiveMarketDataProvider in Sprint 4
        return _NotImplementedProvider()  # type: ignore[return-value]
    # Return a placeholder that will be replaced by SimulatorMarketDataProvider in Sprint 2
    return _NotImplementedProvider()  # type: ignore[return-value]
