"""Market-data provider selection (PRD FR-1, spec §3.4).

Resolved exactly once at process startup (US-2/AC: "not re-evaluated per
request"). `MASSIVE_API_KEY` non-empty (after whitespace stripping) selects the
Massive provider; unset/empty/whitespace-only selects the simulator.

Since neither concrete implementation exists in Sprint 1 (spec §3.4, decision
D4), this factory returns placeholder stub types so the *selection rule itself*
is testable now; the stubs only raise when `start()` is actually called.
"""

import os


class _SelectionStub:
    """Common placeholder behaviour for the concrete providers (Sprint 2/4).

    Tracking is a real in-memory set so the interface contract (arbitrary ticker
    strings appear in `tracked_tickers()`) is honoured before the concrete
    implementations land. `start()`/`get_price()` raise only when called.
    """

    provider_name: str = "stub"

    def __init__(self) -> None:
        self._tracked: set[str] = set()

    async def start(self) -> None:
        raise NotImplementedError(self._start_not_implemented_message())

    async def stop(self) -> None:
        return None

    def get_price(self, ticker: str):
        return None

    def tracked_tickers(self) -> set[str]:
        return set(self._tracked)

    def track(self, ticker: str) -> None:
        self._tracked.add(ticker)

    def untrack(self, ticker: str) -> None:
        self._tracked.discard(ticker)

    def _start_not_implemented_message(self) -> str:
        return "concrete provider lands in a later sprint"


class _SimulatorProviderSelection(_SelectionStub):
    """Placeholder marker for the simulator provider (implemented in Sprint 2)."""

    provider_name = "simulator"

    def _start_not_implemented_message(self) -> str:
        return "SimulatorMarketDataProvider lands in Sprint 2"


class _MassiveProviderSelection(_SelectionStub):
    """Placeholder marker for the Massive provider (implemented in Sprint 4)."""

    provider_name = "massive"

    def _start_not_implemented_message(self) -> str:
        return "MassiveMarketDataProvider lands in Sprint 4"


def get_market_data_provider():
    """Select the market-data provider from `MASSIVE_API_KEY`.

    Returns the simulator selection when the key is unset/empty/whitespace-only,
    else the Massive selection (spec §3.4, assumptions A3).
    """
    key = os.environ.get("MASSIVE_API_KEY", "").strip()
    if key:
        return _MassiveProviderSelection()
    return _SimulatorProviderSelection()


def _provider_class_of(instance) -> type:
    return type(instance)


__all__ = ["get_market_data_provider"]