from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator
from dataclasses import asdict

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

from db.connection import get_connection
from market_data.cache import PriceCache

router = APIRouter()

_CYCLE_SECONDS: float = 0.5


def _current_watchlist_tickers() -> list[str]:
    """Reads the current watchlist table rows (FR-2.15, A1 — re-queried every
    cycle so a ticker added mid-connection is picked up without a reconnect)."""
    conn = get_connection()
    try:
        rows = conn.execute("SELECT ticker FROM watchlist").fetchall()
        return [row["ticker"] for row in rows]
    finally:
        conn.close()


async def _event_stream(request: Request, cache: PriceCache) -> AsyncIterator[str]:
    while not await request.is_disconnected():
        tickers = _current_watchlist_tickers()
        quotes = []
        for ticker in tickers:
            quote = cache.get(ticker)
            if quote is not None:
                quotes.append(asdict(quote))
        yield f"data: {json.dumps(quotes)}\n\n"
        await asyncio.sleep(_CYCLE_SECONDS)


@router.get("/api/stream/prices")
async def stream_prices(request: Request) -> StreamingResponse:
    cache: PriceCache = request.app.state.price_cache
    return StreamingResponse(_event_stream(request, cache), media_type="text/event-stream")


__all__ = ["router"]
