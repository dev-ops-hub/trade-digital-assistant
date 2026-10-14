"""Massive (Polygon-compatible) REST market-data provider (Sprint 4).

Implements Sprint 1's MarketDataProvider Protocol and writes into the shared
PriceCache with the same shape the simulator writes.
"""
from __future__ import annotations

import asyncio
import json
import logging
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from market_data import ChangeDirection, PriceQuote
from market_data.cache import PriceCache

logger = logging.getLogger(__name__)

BASE_URL = "https://api.massive.com"
_SNAPSHOT_PATH = "/v2/snapshot/locale/us/markets/stocks/tickers"
FREE_INTERVAL_SECONDS = 15.0
MIN_PAID_INTERVAL_SECONDS = 2.0

HttpGet = Callable[[str, dict[str, str]], Awaitable[tuple[int, Any]]]


class RateLimited(Exception):
    """Massive answered 429 (rate limit)."""


class InvalidApiKey(Exception):
    """Massive rejected the configured API key (401/403)."""


@dataclass
class QuoteResult:
    resolved: bool
    price: float | None = None
    previous_price: float | None = None
    timestamp: str | None = None


async def _default_http_get(url: str, params: dict[str, str]) -> tuple[int, Any]:
    """Stdlib GET run in a worker thread. Returns (status, parsed JSON or None);
    status 0 means a network-level failure."""

    def _do() -> tuple[int, Any]:
        full = f"{url}?{urllib.parse.urlencode(params)}"
        req = urllib.request.Request(full, headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310
                return resp.status, json.loads(resp.read().decode("utf-8") or "null")
        except urllib.error.HTTPError as exc:
            try:
                body = json.loads(exc.read().decode("utf-8") or "null")
            except Exception:
                body = None
            return exc.code, body
        except Exception:
            logger.warning("Massive request failed at the network level")
            return 0, None

    return await asyncio.to_thread(_do)


def poll_interval_for_tier(tier: str) -> float:
    """free -> 15s; a numeric paid-tier value is clamped into [2, 15]; any other
    value is treated conservatively as 15s (A6: no PRD-defined tier names)."""
    t = (tier or "free").strip().lower()
    if t == "free":
        return FREE_INTERVAL_SECONDS
    try:
        return min(FREE_INTERVAL_SECONDS, max(MIN_PAID_INTERVAL_SECONDS, float(t)))
    except ValueError:
        return FREE_INTERVAL_SECONDS


def _direction(price: float, previous: float) -> ChangeDirection:
    if price > previous:
        return "up"
    if price < previous:
        return "down"
    return "flat"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _extract_price(item: dict) -> float | None:
    last = (item.get("lastTrade") or {}).get("p")
    day = (item.get("day") or {}).get("c")
    prev = (item.get("prevDay") or {}).get("c")
    for candidate in (last, day, prev):
        if isinstance(candidate, (int, float)) and not isinstance(candidate, bool) and candidate > 0:
            return float(candidate)
    return None


class MassiveMarketDataProvider:
    """REST-polling MarketDataProvider (implements US-36's Protocol literally)."""

    def __init__(
        self,
        api_key: str,
        tier: str,
        cache: PriceCache,
        tickers: set[str] | None = None,
        http_get: HttpGet | None = None,
        base_url: str = BASE_URL,
    ) -> None:
        self._api_key = api_key
        self._tier = tier
        self._cache = cache
        self._tickers: set[str] = set(tickers or ())
        self._http_get: HttpGet = http_get or _default_http_get
        self._base_url = base_url.rstrip("/")
        self._interval = poll_interval_for_tier(tier)
        self._task: asyncio.Task[None] | None = None

    # -- Protocol ---------------------------------------------------------
    async def start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        await self._check_auth()  # InvalidApiKey propagates: startup fails (FR-4.15)
        self._task = asyncio.create_task(self._run_loop())

    async def stop(self) -> None:
        task = self._task
        if task is None:
            return
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            if not task.cancelled():
                raise
        self._task = None

    def get_price(self, ticker: str) -> PriceQuote | None:
        return self._cache.get(ticker)

    def tracked_tickers(self) -> set[str]:
        return set(self._tickers)

    def track(self, ticker: str) -> None:
        self._tickers.add(ticker)

    def untrack(self, ticker: str) -> None:
        # No position check here: the caller (watchlist.service.remove_ticker) owns it.
        self._tickers.discard(ticker)

    # -- internals --------------------------------------------------------
    def _auth_params(self, extra: dict[str, str] | None = None) -> dict[str, str]:
        params = dict(extra or {})
        params["apiKey"] = self._api_key
        return params

    async def _run_loop(self) -> None:
        while True:
            try:
                await self._poll_once()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Massive poll cycle failed; will retry next interval")
            await asyncio.sleep(self._interval)

    async def _check_auth(self) -> None:
        status, _ = await self._http_get(
            self._base_url + _SNAPSHOT_PATH, self._auth_params({"tickers": "AAPL"})
        )
        if status in (401, 403):
            raise InvalidApiKey(
                f"MASSIVE_API_KEY was rejected by Massive (HTTP {status}); "
                "fix or unset the key. Not falling back to the simulator."
            )
        if status != 200:
            logger.warning("Massive auth check was inconclusive (HTTP %s); continuing", status)

    async def _poll_once(self) -> None:
        tickers = sorted(self._tickers)
        if not tickers:
            return
        status, body = await self._http_get(
            self._base_url + _SNAPSHOT_PATH,
            self._auth_params({"tickers": ",".join(tickers)}),
        )
        if status == 429:
            logger.info("Massive poll rate-limited; skipping this cycle")
            return
        if status != 200 or not isinstance(body, dict):
            logger.warning("Massive poll returned HTTP %s; skipping this cycle", status)
            return
        for item in body.get("tickers") or []:
            if not isinstance(item, dict):
                continue
            ticker = item.get("ticker")
            price = _extract_price(item)
            if not isinstance(ticker, str) or price is None:
                continue
            prior = self._cache.get(ticker)
            if prior is not None:
                previous = prior.price
            else:
                prev_close = (item.get("prevDay") or {}).get("c")
                previous = float(prev_close) if isinstance(prev_close, (int, float)) and prev_close > 0 else price
            self._cache.set(
                ticker,
                PriceQuote(
                    ticker=ticker,
                    price=price,
                    previous_price=previous,
                    timestamp=_now_iso(),
                    change_direction=_direction(price, previous),
                ),
            )

    async def _lookup(self, ticker: str) -> QuoteResult:
        path = f"{_SNAPSHOT_PATH}/{urllib.parse.quote(ticker, safe='')}"
        status, body = await self._http_get(self._base_url + path, self._auth_params())
        if status == 429:
            raise RateLimited(f"Massive lookup for {ticker} was rate-limited")
        if status != 200 or not isinstance(body, dict):
            # Same outcome for the caller (unresolved), but log the real cause (N3).
            if status in (401, 403):
                logger.warning("Massive lookup for %s rejected the API key (HTTP %s)", ticker, status)
            elif status == 0:
                logger.warning("Massive lookup for %s failed at the network level", ticker)
            elif status >= 500:
                logger.warning("Massive lookup for %s hit a server error (HTTP %s)", ticker, status)
            elif status == 404:
                logger.info("Massive lookup for %s: ticker not found (HTTP 404)", ticker)
            else:
                logger.warning("Massive lookup for %s returned unexpected HTTP %s", ticker, status)
            return QuoteResult(resolved=False)
        item = body.get("ticker")
        if not isinstance(item, dict):
            return QuoteResult(resolved=False)
        price = _extract_price(item)
        if price is None:
            return QuoteResult(resolved=False)
        prev_close = (item.get("prevDay") or {}).get("c")
        previous = float(prev_close) if isinstance(prev_close, (int, float)) and prev_close > 0 else price
        return QuoteResult(resolved=True, price=price, previous_price=previous, timestamp=_now_iso())


__all__ = [
    "MassiveMarketDataProvider",
    "QuoteResult",
    "RateLimited",
    "InvalidApiKey",
    "poll_interval_for_tier",
]
