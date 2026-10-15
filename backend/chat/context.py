"""Portfolio context and conversation history for the LLM (FR-7.1, FR-7.26)."""
from __future__ import annotations

import json
import sqlite3

from chat import store
from chat.constants import HISTORY_LIMIT, USER_ID
from portfolio.snapshots import compute_total_value, read_state

ACTIONS_SUFFIX = "\n\nActions attempted this turn (JSON): "


def load_portfolio_context(conn: sqlite3.Connection, provider) -> dict:
    cash, positions = read_state(conn)
    quotes: dict = {}

    def get_price(ticker: str):
        if ticker not in quotes:
            quotes[ticker] = provider.get_price(ticker)
        return quotes[ticker]

    out_positions = []
    for p in sorted(positions, key=lambda x: x["ticker"]):
        entry = {"ticker": p["ticker"], "quantity": p["quantity"], "avg_cost": p["avg_cost"]}
        quote = get_price(p["ticker"])
        if quote is not None:
            entry["current_price"] = quote.price
            entry["unrealized_pnl"] = (quote.price - p["avg_cost"]) * p["quantity"]
        out_positions.append(entry)

    tickers = [
        r["ticker"]
        for r in conn.execute(
            "SELECT ticker FROM watchlist WHERE user_id = ? ORDER BY ticker", (USER_ID,)
        ).fetchall()
    ]
    watchlist = []
    for t in tickers:
        quote = get_price(t)
        watchlist.append({"ticker": t, "price": quote.price if quote is not None else None})

    return {
        "cash_balance": cash,
        "total_value": compute_total_value(cash, positions, get_price),
        "positions": out_positions,
        "watchlist": watchlist,
    }


def _has_actions(stored: str | None) -> bool:
    if not stored:
        return False
    try:
        data = json.loads(stored)
    except ValueError:
        return False
    return isinstance(data, dict) and any(data.get(k) for k in ("trades_executed", "watchlist_changes_applied", "errors"))


def load_history(conn: sqlite3.Connection) -> list[dict]:
    history = []
    for row in store.recent_rows(conn, HISTORY_LIMIT):
        content = row["content"]
        if row["role"] == "assistant" and _has_actions(row["actions"]):
            content += ACTIONS_SUFFIX + row["actions"]
        history.append({"role": row["role"], "content": content})
    return history
