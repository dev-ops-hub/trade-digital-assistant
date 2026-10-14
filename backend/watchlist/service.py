"""Watchlist add/remove: the single shared path (Constitution II) used by the
HTTP routes and, in Sprint 7, the AI chat executor."""
from __future__ import annotations

import asyncio
import logging
import sqlite3
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any, Literal

from db.connection import get_connection
from market_data import MarketDataProvider
from market_data.cache import PriceCache
from market_data.massive.client import MassiveMarketDataProvider, RateLimited

logger = logging.getLogger(__name__)

NOT_FOUND_MESSAGE = "Ticker '{ticker}' not found on watchlist"  # the one place the text is defined
_MAX_ECHO = 32

_provider: MarketDataProvider | None = None


@dataclass
class WatchlistResult:
    status: Literal["added", "already_present", "removed"]
    ticker: str


class WatchlistError(Exception):
    """400-equivalent validation failure; `.message` is the response error text."""

    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


class WatchlistNotFoundError(Exception):
    """404-equivalent: ticker not on the watchlist (FR-4.21)."""

    def __init__(self, ticker: str) -> None:
        self.ticker = ticker
        self.message = NOT_FOUND_MESSAGE.format(ticker=ticker)
        super().__init__(self.message)


def set_provider(provider: MarketDataProvider) -> None:
    """Register the active market-data provider (callers: HTTP routes, Sprint 7 chat)."""
    global _provider
    _provider = provider


def _resolve_provider(provider: MarketDataProvider | None) -> MarketDataProvider:
    # Precedence: explicit argument, then the app's lifespan-built provider (the
    # live source of truth; avoids a stale module-global), then set_provider().
    p = provider
    if p is None:
        from app.main import app

        p = getattr(app.state, "market_data_provider", None) or _provider
    if p is None:
        raise RuntimeError("No market-data provider available; call watchlist.service.set_provider()")
    return p


def _normalize(ticker: Any) -> str:
    return ticker.strip().upper() if isinstance(ticker, str) else ""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def list_watchlist(user_id: str, cache: PriceCache) -> list[dict]:
    """Read-only (FR-4.20): watchlist rows only, added_at ASC then ticker ASC."""
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT ticker FROM watchlist WHERE user_id = ? ORDER BY added_at ASC, ticker ASC",
            (user_id,),
        ).fetchall()
    finally:
        conn.close()
    out: list[dict] = []
    for row in rows:
        quote = cache.get(row["ticker"])
        out.append(
            {
                "ticker": row["ticker"],
                "price": quote.price if quote else None,
                "previous_price": quote.previous_price if quote else None,
                "timestamp": quote.timestamp if quote else None,
                "change_direction": quote.change_direction if quote else None,
            }
        )
    return out


def _exists_sync(user_id: str, ticker: str) -> bool:
    conn = get_connection()
    try:
        return conn.execute(
            "SELECT 1 FROM watchlist WHERE user_id = ? AND ticker = ?", (user_id, ticker)
        ).fetchone() is not None
    finally:
        conn.close()


def _insert_sync(user_id: str, ticker: str) -> bool:
    """Returns True if inserted, False if the UNIQUE constraint says it already exists (A5)."""
    conn = get_connection()
    try:
        try:
            with conn:
                conn.execute(
                    "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
                    (str(uuid.uuid4()), user_id, ticker, _now_iso()),
                )
            return True
        except sqlite3.IntegrityError:
            return False
    finally:
        conn.close()


def _delete_sync(user_id: str, ticker: str) -> bool | None:
    """Deletes only the watchlist row. Returns None if no such row, else whether an
    open position remains for the ticker (read in the same transaction)."""
    conn = get_connection()
    try:
        with conn:
            cur = conn.execute(
                "DELETE FROM watchlist WHERE user_id = ? AND ticker = ?", (user_id, ticker)
            )
            if cur.rowcount == 0:
                return None
            return conn.execute(
                "SELECT 1 FROM positions WHERE user_id = ? AND ticker = ?", (user_id, ticker)
            ).fetchone() is not None
    finally:
        conn.close()


def _still_needed_sync(user_id: str, ticker: str) -> bool:
    """True if the ticker is on the watchlist or has an open position."""
    conn = get_connection()
    try:
        return conn.execute(
            "SELECT 1 FROM watchlist WHERE user_id = ? AND ticker = ? "
            "UNION SELECT 1 FROM positions WHERE user_id = ? AND ticker = ?",
            (user_id, ticker, user_id, ticker),
        ).fetchone() is not None
    finally:
        conn.close()


async def add_ticker(
    user_id: str, ticker: str, provider: MarketDataProvider | None = None
) -> WatchlistResult:
    symbol = _normalize(ticker)
    if not symbol:
        raise WatchlistError("Ticker must not be empty")
    p = _resolve_provider(provider)

    # FR-4.8: duplicate check BEFORE any backend lookup.
    if await asyncio.to_thread(_exists_sync, user_id, symbol):
        return WatchlistResult("already_present", symbol)

    if isinstance(p, MassiveMarketDataProvider):
        shown = symbol if len(symbol) <= _MAX_ECHO else symbol[:_MAX_ECHO] + "..."
        try:
            result = await p._lookup(symbol)
        except RateLimited:
            raise WatchlistError(
                f"Could not validate ticker '{shown}': market data is rate-limited, try again shortly"
            ) from None
        if not result.resolved:
            raise WatchlistError(f"Ticker '{shown}' could not be resolved by the market-data provider")

    inserted = await asyncio.to_thread(_insert_sync, user_id, symbol)
    try:
        p.track(symbol)  # simulator seeds uncurated tickers here (FR-4.7)
    except Exception:
        logger.exception("track(%s) failed after the watchlist row was committed", symbol)
    else:
        # Close the add/remove race: a remove_ticker committed between the insert and
        # track() would have found nothing to untrack, leaving an orphan tracked ticker.
        try:
            if not await asyncio.to_thread(_still_needed_sync, user_id, symbol):
                p.untrack(symbol)
        except Exception:
            logger.exception("post-track membership re-check for %s failed", symbol)
    return WatchlistResult("added" if inserted else "already_present", symbol)


async def remove_ticker(
    user_id: str, ticker: str, provider: MarketDataProvider | None = None
) -> WatchlistResult:
    symbol = _normalize(ticker)
    p = _resolve_provider(provider)
    held = await asyncio.to_thread(_delete_sync, user_id, symbol)
    if held is None:
        raise WatchlistNotFoundError(symbol)
    if not held:
        try:
            p.untrack(symbol)  # position-only tickers stay tracked (FR-4.12)
        except Exception:
            # The row is already deleted and committed: do not false-500 (mirrors track()).
            logger.exception("untrack(%s) failed after the watchlist row was deleted", symbol)
    return WatchlistResult("removed", symbol)


__all__ = [
    "NOT_FOUND_MESSAGE",
    "WatchlistResult",
    "WatchlistError",
    "WatchlistNotFoundError",
    "add_ticker",
    "remove_ticker",
    "list_watchlist",
    "set_provider",
]
