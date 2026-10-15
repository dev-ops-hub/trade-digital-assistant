"""Runs the model's proposed actions through the shared trade and watchlist paths.

Owns no rule: every outcome and every error text comes from the called functions.
"""
from __future__ import annotations

import logging
import sqlite3

from chat.constants import INTERNAL_ACTION_ERROR, USER_ID
from llm.schema import LLMOutput
from trading import service as trading_service
from trading.validation import TradeRejectedError
from watchlist import service as watchlist_service
from watchlist.service import WatchlistError, WatchlistNotFoundError

logger = logging.getLogger(__name__)


async def execute_actions(
    output: LLMOutput, *, provider, connection: sqlite3.Connection
) -> tuple[list[dict], list[dict], list[dict]]:
    """Return (trades_executed, watchlist_changes_applied, errors).

    All watchlist changes run first, then all trades, each in list order; every
    action succeeds or fails on its own.
    """
    trades_executed: list[dict] = []
    applied: list[dict] = []
    errors: list[dict] = []

    for change in output.watchlist_changes:
        try:
            if change.action == "add":
                result = await watchlist_service.add_ticker(USER_ID, change.ticker)
            else:
                result = await watchlist_service.remove_ticker(USER_ID, change.ticker)
            applied.append({"ticker": result.ticker, "action": change.action})
        except WatchlistNotFoundError as exc:
            errors.append({"type": "watchlist", "ticker": change.ticker, "action": "remove", "error": exc.message})
        except WatchlistError as exc:
            errors.append({"type": "watchlist", "ticker": change.ticker, "action": change.action, "error": exc.message})
        except Exception:
            logger.exception("watchlist action failed")
            errors.append(
                {"type": "watchlist", "ticker": change.ticker, "action": change.action, "error": INTERNAL_ACTION_ERROR}
            )

    for trade in output.trades:
        try:
            rec = trading_service.execute_trade(
                trade.ticker, trade.side, trade.quantity, provider=provider, connection=connection
            )
            trades_executed.append(
                {"ticker": rec["ticker"], "side": rec["side"], "quantity": rec["quantity"], "price": rec["price"]}
            )
        except TradeRejectedError as exc:
            errors.append(_trade_error(trade, exc.message))
        except Exception:
            logger.exception("trade action failed")
            errors.append(_trade_error(trade, INTERNAL_ACTION_ERROR))

    return trades_executed, applied, errors


def _trade_error(trade, message: str) -> dict:
    return {"type": "trade", "ticker": trade.ticker, "side": trade.side, "quantity": trade.quantity, "error": message}
