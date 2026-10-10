"""Market-data abstraction contract (spec §3.4).

Defines the single interface that Sprint 2's simulator and Sprint 4's Massive
client both implement (`MarketDataProvider` Protocol), the per-ticker data
shape (`PriceQuote` with a `change_direction` field), and the persistence of a
stable public import path. Concrete implementations live in later sprints.
"""

from dataclasses import dataclass
from typing import Literal, Protocol

ChangeDirection = Literal["up", "down", "flat"]


@dataclass(frozen=True)
class PriceQuote:
    """One ticker's latest quote (PRD FR-4 five-field payload)."""

    ticker: str
    price: float
    previous_price: float
    timestamp: str  # ISO-8601
    change_direction: ChangeDirection


class MarketDataProvider(Protocol):
    """Contract for any market-data source (simulator or Massive).

    Conforming implementations are interchangeable (ADR-007): downstream code
    swaps providers with no signature or cache-shape change (FR-1.9).
    """

    async def start(self) -> None:
        """Begin producing prices (background task/poll loop). Called once at app startup."""
        ...

    async def stop(self) -> None:
        """Stop the background task cleanly (used by tests and shutdown)."""
        ...

    def get_price(self, ticker: str) -> PriceQuote | None:
        """Read-only. Returns None if the ticker is not yet tracked/has no quote."""
        ...

    def tracked_tickers(self) -> set[str]: ...

    def track(self, ticker: str) -> None:
        """Start tracking an arbitrary ticker string — no hardcoded whitelist."""
        ...

    def untrack(self, ticker: str) -> None: ...


__all__ = ["ChangeDirection", "PriceQuote", "MarketDataProvider"]