from dataclasses import dataclass
from typing import Literal, Protocol

ChangeDirection = Literal["up", "down", "flat"]


@dataclass(frozen=True)
class PriceQuote:
    ticker: str
    price: float
    previous_price: float
    timestamp: str  # ISO-8601
    change_direction: ChangeDirection


class MarketDataProvider(Protocol):
    """Protocol for market data providers (simulator or Massive)."""

    async def start(self) -> None:
        """Begin producing prices (background task/poll loop). Called once at app startup."""
        ...

    async def stop(self) -> None:
        """Stop the background task cleanly (used by tests and shutdown)."""
        ...

    def get_price(self, ticker: str) -> PriceQuote | None:
        """Read-only. Returns None if the ticker is not yet tracked/has no quote."""
        ...

    def tracked_tickers(self) -> set[str]:
        """Return the set of currently tracked tickers."""
        ...

    def track(self, ticker: str) -> None:
        """Start tracking an arbitrary ticker string — no hardcoded whitelist."""
        ...

    def untrack(self, ticker: str) -> None:
        """Stop tracking a ticker."""
        ...


__all__ = ["ChangeDirection", "PriceQuote", "MarketDataProvider"]
