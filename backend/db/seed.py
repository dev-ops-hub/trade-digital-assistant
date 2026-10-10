from __future__ import annotations

import sqlite3
from datetime import datetime, timezone

DEFAULT_TICKERS = ["AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX"]


def seed_defaults(conn: sqlite3.Connection) -> None:
    """Seed one profile row and ten watchlist rows if the profile table is empty."""
    row = conn.execute("SELECT COUNT(*) AS cnt FROM users_profile").fetchone()
    if row["cnt"] > 0:
        return

    now = datetime.now(timezone.utc).isoformat()
    conn.execute(
        "INSERT INTO users_profile (id, cash_balance, created_at) VALUES (?, ?, ?)",
        ("default", 10000.0, now),
    )
    for ticker in DEFAULT_TICKERS:
        conn.execute(
            "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
            (f"default-{ticker.lower()}", "default", ticker, now),
        )
