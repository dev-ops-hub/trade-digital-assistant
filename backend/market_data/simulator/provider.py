from __future__ import annotations

import asyncio
import logging
import random
from datetime import datetime, timezone

from market_data import ChangeDirection, PriceQuote
from market_data.cache import PriceCache
from market_data.simulator.engine import maybe_event_jump, step_price
from market_data.simulator.params import (
    DEFAULT_PARAMS,
    SECTOR_GROUPS,
    UNCURATED_DRIFT,
    UNCURATED_VOLATILITY,
    TickerParams,
)

logger = logging.getLogger(__name__)

_CYCLE_SECONDS: float = 0.5
# dt expressed in years, annualized, matching the ~500ms cadence (D-level choice,
# not pinned by the spec beyond "a time step in years, e.g. 0.5s cadence annualized").
_DT_YEARS: float = _CYCLE_SECONDS / (365 * 24 * 60 * 60)


def _direction(new_price: float, previous_price: float) -> ChangeDirection:
    if new_price > previous_price:
        return "up"
    if new_price < previous_price:
        return "down"
    return "flat"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class SimulatorMarketDataProvider:
    """GBM-based MarketDataProvider implementation (Sprint 2).

    Implements Sprint 1's MarketDataProvider Protocol literally: start, stop,
    get_price, tracked_tickers, track, untrack.
    """

    def __init__(self, cache: PriceCache, tickers: set[str] | None = None) -> None:
        self._cache = cache
        self._tracked: set[str] = set(tickers) if tickers is not None else set(DEFAULT_PARAMS.keys())
        self._params: dict[str, TickerParams] = {}
        self._task: asyncio.Task[None] | None = None

        for ticker in self._tracked:
            self._params[ticker] = self._resolve_params(ticker)
            self._write_initial_quote(ticker)

    def _resolve_params(self, ticker: str) -> TickerParams:
        if ticker in DEFAULT_PARAMS:
            return DEFAULT_PARAMS[ticker]
        seed_price = random.uniform(50.0, 300.0)
        return TickerParams(
            seed_price=seed_price, drift=UNCURATED_DRIFT, volatility=UNCURATED_VOLATILITY
        )

    def _write_initial_quote(self, ticker: str) -> None:
        params = self._params[ticker]
        quote = PriceQuote(
            ticker=ticker,
            price=params.seed_price,
            previous_price=params.seed_price,
            timestamp=_now_iso(),
            change_direction="flat",
        )
        self._cache.set(ticker, quote)

    async def start(self) -> None:
        if self._task is not None and not self._task.done():
            logger.warning("SimulatorMarketDataProvider.start() called while already running; no-op")
            return
        self._task = asyncio.create_task(self._run_loop())

    async def stop(self) -> None:
        task = self._task
        if task is None:
            return
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass
        self._task = None

    def get_price(self, ticker: str) -> PriceQuote | None:
        return self._cache.get(ticker)

    def tracked_tickers(self) -> set[str]:
        return set(self._tracked)

    def track(self, ticker: str) -> None:
        if ticker not in self._tracked:
            self._tracked.add(ticker)
        if ticker not in self._params:
            self._params[ticker] = self._resolve_params(ticker)
            self._write_initial_quote(ticker)

    def untrack(self, ticker: str) -> None:
        self._tracked.discard(ticker)

    async def _run_loop(self) -> None:
        try:
            while True:
                await asyncio.sleep(_CYCLE_SECONDS)
                self._step_cycle()
        except asyncio.CancelledError:
            raise

    def _step_cycle(self) -> None:
        tracked_snapshot = set(self._tracked)

        sector_shocks: dict[str, float] = {}
        for sector, members in SECTOR_GROUPS.items():
            if members & tracked_snapshot:
                sector_shocks[sector] = random.gauss(0.0, 1.0)

        def _sector_shock_for(ticker: str) -> float:
            for sector, members in SECTOR_GROUPS.items():
                if ticker in members:
                    if sector in sector_shocks:
                        return sector_shocks[sector]
                    return random.gauss(0.0, 1.0)
            # Uncurated/singleton ticker: its own sector of one.
            return random.gauss(0.0, 1.0)

        for ticker in tracked_snapshot:
            params = self._params.get(ticker)
            if params is None:
                params = self._resolve_params(ticker)
                self._params[ticker] = params

            current = self._cache.get(ticker)
            previous_price = current.price if current is not None else params.seed_price

            sector_shock = _sector_shock_for(ticker)
            idiosyncratic_shock = random.gauss(0.0, 1.0)

            new_price = step_price(
                previous_price, params, _DT_YEARS, sector_shock, idiosyncratic_shock
            )
            new_price = maybe_event_jump(new_price)

            quote = PriceQuote(
                ticker=ticker,
                price=new_price,
                previous_price=previous_price,
                timestamp=_now_iso(),
                change_direction=_direction(new_price, previous_price),
            )
            self._cache.set(ticker, quote)


__all__ = ["SimulatorMarketDataProvider"]
