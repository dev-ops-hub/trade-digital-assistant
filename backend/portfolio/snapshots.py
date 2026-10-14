"""Portfolio valuation and the periodic snapshot writer (FR-3.8, D4, D5)."""
from __future__ import annotations

import asyncio
import logging
import sqlite3
import uuid
from collections.abc import Callable
from datetime import datetime, timezone

from db.connection import get_connection
from market_data import PriceQuote
from market_data.cache import PriceCache

logger = logging.getLogger(__name__)

USER_ID = "default"

PriceLookup = Callable[[str], "PriceQuote | None"]


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def compute_total_value(cash_balance: float, positions: list[dict], get_price: PriceLookup) -> float:
    """The ONE valuation: cash + sum(quantity x current cached price).

    A position with no cached quote contributes 0 (D6 defensive guard).
    """
    total = cash_balance
    for position in positions:
        quote = get_price(position["ticker"])
        if quote is not None:
            total += position["quantity"] * quote.price
    return total


def insert_snapshot(conn: sqlite3.Connection, total_value: float) -> None:
    conn.execute(
        "INSERT INTO portfolio_snapshots (id, user_id, total_value, recorded_at) VALUES (?, ?, ?, ?)",
        (str(uuid.uuid4()), USER_ID, total_value, now_iso()),
    )


def read_state(conn: sqlite3.Connection) -> tuple[float, list[dict]]:
    """Read cash and positions as one consistent committed snapshot (read transaction)."""
    own_txn = not conn.in_transaction
    if own_txn:
        conn.execute("BEGIN")
    try:
        cash = conn.execute("SELECT cash_balance FROM users_profile WHERE id = ?", (USER_ID,)).fetchone()
        rows = conn.execute(
            "SELECT ticker, quantity, avg_cost FROM positions WHERE user_id = ? ORDER BY ticker",
            (USER_ID,),
        ).fetchall()
    finally:
        if own_txn:
            conn.rollback()
    positions = [{"ticker": r["ticker"], "quantity": r["quantity"], "avg_cost": r["avg_cost"]} for r in rows]
    return (cash["cash_balance"] if cash else 0.0), positions


def write_snapshot_now(get_price: PriceLookup) -> None:
    conn = get_connection()
    try:
        # write lock first, then read: the snapshot reflects state at its own commit
        conn.execute("BEGIN IMMEDIATE")
        try:
            cash, positions = read_state(conn)
            insert_snapshot(conn, compute_total_value(cash, positions, get_price))
            conn.commit()
        except Exception:
            conn.rollback()
            raise
    finally:
        conn.close()


async def run_snapshot_loop(interval_seconds: float = 30.0, *, get_price: PriceLookup | None = None) -> None:
    """Append one snapshot every `interval_seconds` until cancelled. Never prunes."""
    lookup = get_price or PriceCache().get
    while True:
        await asyncio.sleep(interval_seconds)
        try:
            await asyncio.to_thread(write_snapshot_now, lookup)
        except Exception:  # a failed tick must not kill the loop, but must be visible
            logger.exception("portfolio snapshot tick failed; will retry next interval")


_task: asyncio.Task | None = None


def ensure_snapshot_task(get_price: PriceLookup, interval_seconds: float = 30.0) -> None:
    """Lazy, once-guarded start (D4). Restarts if the previous task is done or its loop is gone."""
    global _task
    loop = asyncio.get_running_loop()
    if _task is not None and not _task.done() and _task.get_loop() is loop:
        return
    _task = loop.create_task(run_snapshot_loop(interval_seconds, get_price=get_price))


def stop_snapshot_task() -> None:
    global _task
    if _task is not None and not _task.done():
        _task.cancel()
    _task = None
