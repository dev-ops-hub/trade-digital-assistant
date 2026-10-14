from __future__ import annotations

import logging
import os

from market_data import MarketDataProvider
from market_data.cache import PriceCache
from market_data.massive.client import MassiveMarketDataProvider
from market_data.simulator.provider import SimulatorMarketDataProvider


def _initial_tracked_tickers() -> set[str]:
    """One-time read of watchlist + open-position tickers to seed the Massive
    provider's tracked set; thereafter it changes only via track()/untrack()."""
    try:
        from db.connection import get_connection

        conn = get_connection()
        try:
            rows = conn.execute(
                "SELECT ticker FROM watchlist UNION SELECT ticker FROM positions"
            ).fetchall()
        finally:
            conn.close()
        return {r["ticker"] for r in rows}
    except Exception:
        logging.getLogger(__name__).warning("Could not read initial tracked tickers", exc_info=True)
        return set()


def get_market_data_provider(cache: PriceCache) -> MarketDataProvider:
    """Resolved exactly once at process startup, not re-evaluated per request."""
    key = os.environ.get("MASSIVE_API_KEY", "").strip()
    if key:
        tier = os.environ.get("MASSIVE_TIER", "free").strip().lower()
        return MassiveMarketDataProvider(
            api_key=key, tier=tier, cache=cache, tickers=_initial_tracked_tickers()
        )
    return SimulatorMarketDataProvider(cache=cache)
