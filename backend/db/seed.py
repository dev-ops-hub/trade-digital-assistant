"""Default seed data (PRD FR-31, spec §3.3).

Called only inside `init_db()`'s guarded transaction when `users_profile` is
empty: one profile row (`id="default"`, `cash_balance=10000.0`) and ten
watchlist rows (AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX), each
with a UUID `id` and an ISO-8601 `added_at` timestamp.
"""

import sqlite3
from datetime import datetime, timezone
from uuid import uuid4

DEFAULT_USER_ID = "default"
DEFAULT_CASH_BALANCE = 10000.0

# Order matters for readability/tests only; the seed is a set of ten tickers.
DEFAULT_WATCHLIST_TICKERS = (
    "AAPL",
    "GOOGL",
    "MSFT",
    "AMZN",
    "TSLA",
    "NVDA",
    "META",
    "JPM",
    "V",
    "NFLX",
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def seed_defaults(conn: sqlite3.Connection) -> None:
    """Insert the default profile and watchlist rows.

    Assumes the caller has already begun a transaction. Idempotent only in the
    sense that `init_db()` gates it behind a count==0 check — this function
    itself performs unconditional inserts.
    """
    now = _now_iso()
    conn.execute(
        "INSERT INTO users_profile (id, cash_balance, created_at) VALUES (?, ?, ?)",
        (DEFAULT_USER_ID, DEFAULT_CASH_BALANCE, now),
    )
    for ticker in DEFAULT_WATCHLIST_TICKERS:
        conn.execute(
            "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
            (str(uuid4()), DEFAULT_USER_ID, ticker, now),
        )