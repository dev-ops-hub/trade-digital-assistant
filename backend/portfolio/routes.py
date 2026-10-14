"""Portfolio endpoints: trade, portfolio, history (US-6..US-10)."""
from __future__ import annotations

import logging
import math

from fastapi import APIRouter, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import JSONResponse

from db.connection import get_connection
from portfolio.snapshots import USER_ID, compute_total_value, ensure_snapshot_task, read_state
from trading.service import execute_trade
from trading.validation import TradeRejectedError

router = APIRouter()
logger = logging.getLogger(__name__)


def _coerce_quantity(value: object) -> float:
    """JSON numbers only (D8). Missing/non-numeric/non-finite -> 0.0 so the single
    shared non-positive-quantity rule produces the pinned message (S3-F10)."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return 0.0
    q = float(value)
    return q if math.isfinite(q) else 0.0


def _error(status: int, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": message})


def _trade_sync(ticker: str, side: str, quantity: float, provider) -> dict:
    conn = get_connection()
    try:
        return execute_trade(ticker, side, quantity, provider=provider, connection=conn)
    finally:
        conn.close()


def _portfolio_sync(provider) -> dict:
    conn = get_connection()
    try:
        cash, positions = read_state(conn)
    finally:
        conn.close()
    quotes: dict = {}

    def get_price(t):
        if t not in quotes:
            quotes[t] = provider.get_price(t)
        return quotes[t]

    out = []
    for p in positions:
        entry = {"ticker": p["ticker"], "quantity": p["quantity"], "avg_cost": p["avg_cost"]}
        quote = get_price(p["ticker"])
        if quote is not None:
            entry["current_price"] = quote.price
            entry["unrealized_pnl"] = (quote.price - p["avg_cost"]) * p["quantity"]
        out.append(entry)
    return {
        "cash_balance": cash,
        "total_value": compute_total_value(cash, positions, get_price),
        "positions": out,
    }


def _history_sync() -> list[dict]:
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT total_value, recorded_at FROM portfolio_snapshots WHERE user_id = ? ORDER BY recorded_at ASC, rowid ASC",
            (USER_ID,),
        ).fetchall()
    finally:
        conn.close()
    return [{"total_value": r["total_value"], "recorded_at": r["recorded_at"]} for r in rows]


@router.post("/api/portfolio/trade")
async def post_trade(request: Request):
    provider = request.app.state.market_data_provider
    ensure_snapshot_task(provider.get_price)
    try:
        body = await request.json()
    except Exception:
        body = {}
    if not isinstance(body, dict):
        body = {}
    ticker = body.get("ticker")
    side = body.get("side")
    ticker = ticker if isinstance(ticker, str) else ""
    side = side if isinstance(side, str) else ""
    quantity = _coerce_quantity(body.get("quantity"))
    try:
        return await run_in_threadpool(_trade_sync, ticker, side, quantity, provider)
    except TradeRejectedError as exc:
        return _error(400, exc.message)
    except Exception:
        logger.exception("trade failed")
        return _error(500, "Internal error: trade was not applied")


@router.get("/api/portfolio")
async def get_portfolio(request: Request):
    provider = request.app.state.market_data_provider
    ensure_snapshot_task(provider.get_price)
    return await run_in_threadpool(_portfolio_sync, provider)


@router.get("/api/portfolio/history")
async def get_history(request: Request):
    ensure_snapshot_task(request.app.state.market_data_provider.get_price)
    return await run_in_threadpool(_history_sync)


__all__ = ["router"]
