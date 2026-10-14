"""Atomic trade execution (FR-3.9, D3, D9). The only caller of `validate_trade`."""
from __future__ import annotations

import sqlite3
import uuid

from market_data import MarketDataProvider, PriceQuote
from portfolio.snapshots import USER_ID, compute_total_value, insert_snapshot, now_iso
from trading.validation import TradeIntent, TradeRejectedError, validate_trade


_DUST = 1e-9


def _insert_trade(conn: sqlite3.Connection, ticker: str, side: str, quantity: float, price: float, executed_at: str) -> None:
    conn.execute(
        "INSERT INTO trades (id, user_id, ticker, side, quantity, price, executed_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (str(uuid.uuid4()), USER_ID, ticker, side, quantity, price, executed_at),
    )


def execute_trade(
    ticker: str,
    side: str,
    quantity: float,
    *,
    provider: MarketDataProvider,
    connection: sqlite3.Connection,
) -> dict:
    """Validate and apply one market order in a single BEGIN IMMEDIATE transaction.

    Raises TradeRejectedError (rolled back) on a validation failure; any other
    exception rolls back and propagates unwrapped. The connection must have no
    open transaction (BEGIN IMMEDIATE is issued here).
    """
    quotes: dict[str, PriceQuote | None] = {}

    def get_price(t: str) -> PriceQuote | None:
        # memoised so the fill price and the snapshot valuation use the same quote
        if t not in quotes:
            quotes[t] = provider.get_price(t)
        return quotes[t]

    conn = connection
    conn.execute("BEGIN IMMEDIATE")
    try:
        row = conn.execute("SELECT cash_balance FROM users_profile WHERE id = ?", (USER_ID,)).fetchone()
        cash = row["cash_balance"]
        held_rows = conn.execute(
            "SELECT ticker, quantity, avg_cost FROM positions WHERE user_id = ?", (USER_ID,)
        ).fetchall()
        held = {r["ticker"]: r["quantity"] for r in held_rows}
        quote = get_price(ticker) if isinstance(ticker, str) else None
        fill_price = quote.price if quote is not None else None

        error = validate_trade(TradeIntent(ticker, side, quantity), held, cash, fill_price)  # type: ignore[arg-type]
        if error is not None:
            conn.rollback()
            raise TradeRejectedError(error)

        executed_at = now_iso()
        existing = next((r for r in held_rows if r["ticker"] == ticker), None)
        if side == "buy":
            new_cash = cash - quantity * fill_price
            if existing is None:
                conn.execute(
                    "INSERT INTO positions (id, user_id, ticker, quantity, avg_cost, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                    (str(uuid.uuid4()), USER_ID, ticker, quantity, fill_price, executed_at),
                )
            else:
                old_qty, old_avg = existing["quantity"], existing["avg_cost"]
                new_avg = (old_avg * old_qty + fill_price * quantity) / (old_qty + quantity)
                conn.execute(
                    "UPDATE positions SET quantity = ?, avg_cost = ?, updated_at = ? WHERE user_id = ? AND ticker = ?",
                    (old_qty + quantity, new_avg, executed_at, USER_ID, ticker),
                )
        else:
            new_cash = cash + quantity * fill_price
            remaining = existing["quantity"] - quantity
            if remaining <= _DUST:  # |held - sold| <= 1e-9 (either direction) counts as fully sold (FR-3.10)
                conn.execute("DELETE FROM positions WHERE user_id = ? AND ticker = ?", (USER_ID, ticker))
            else:
                conn.execute(
                    "UPDATE positions SET quantity = ?, updated_at = ? WHERE user_id = ? AND ticker = ?",
                    (remaining, executed_at, USER_ID, ticker),
                )
        conn.execute("UPDATE users_profile SET cash_balance = ? WHERE id = ?", (new_cash, USER_ID))
        _insert_trade(conn, ticker, side, quantity, fill_price, executed_at)

        post_rows = conn.execute(
            "SELECT ticker, quantity FROM positions WHERE user_id = ?", (USER_ID,)
        ).fetchall()
        total = compute_total_value(new_cash, [dict(r) for r in post_rows], get_price)
        insert_snapshot(conn, total)
        conn.commit()
    except TradeRejectedError:
        raise
    except BaseException:
        conn.rollback()
        raise
    return {
        "ticker": ticker,
        "side": side,
        "quantity": float(quantity),
        "price": fill_price,
        "executed_at": executed_at,
    }
