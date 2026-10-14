"""Watchlist endpoints: POST / DELETE / GET /api/watchlist (US-4, US-26)."""
from __future__ import annotations

import logging

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from watchlist import service
from watchlist.service import WatchlistError, WatchlistNotFoundError

router = APIRouter()
logger = logging.getLogger(__name__)
USER_ID = "default"


def _error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": message})


@router.post("/api/watchlist")
async def post_watchlist(request: Request):
    provider = request.app.state.market_data_provider
    service.set_provider(provider)
    try:
        body = await request.json()
    except Exception:
        body = {}
    ticker = body.get("ticker") if isinstance(body, dict) else None
    try:
        result = await service.add_ticker(USER_ID, ticker if isinstance(ticker, str) else "", provider)
    except WatchlistError as exc:
        return _error(400, exc.message)
    except Exception:
        logger.exception("watchlist add failed")
        return _error(500, "Internal error: watchlist was not changed")
    return {"ticker": result.ticker, "status": result.status}


@router.delete("/api/watchlist/{ticker}")
async def delete_watchlist(ticker: str, request: Request):
    provider = request.app.state.market_data_provider
    service.set_provider(provider)
    try:
        result = await service.remove_ticker(USER_ID, ticker, provider)
    except WatchlistNotFoundError as exc:
        return _error(404, exc.message)
    except Exception:
        logger.exception("watchlist remove failed")
        return _error(500, "Internal error: watchlist was not changed")
    return {"ticker": result.ticker, "status": result.status}


@router.get("/api/watchlist")
async def get_watchlist(request: Request):
    return await run_in_threadpool(service.list_watchlist, USER_ID, request.app.state.price_cache)


__all__ = ["router"]
