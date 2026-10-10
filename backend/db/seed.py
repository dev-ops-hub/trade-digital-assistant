from datetime import UTC, datetime
from uuid import uuid4

DEFAULT_USER_ID = "default"
DEFAULT_CASH_BALANCE = 10000.0
DEFAULT_TICKERS = ("AAPL", "GOOGL", "MSFT", "AMZN", "TSLA", "NVDA", "META", "JPM", "V", "NFLX")


def _now() -> str:
    return datetime.now(UTC).isoformat()


def seed_defaults(con) -> None:
    """Insert the default profile and watchlist. Caller owns the transaction."""
    now = _now()
    con.execute(
        "INSERT INTO users_profile (id, cash_balance, created_at) VALUES (?, ?, ?)",
        (DEFAULT_USER_ID, DEFAULT_CASH_BALANCE, now),
    )
    con.executemany(
        "INSERT INTO watchlist (id, user_id, ticker, added_at) VALUES (?, ?, ?, ?)",
        [(str(uuid4()), DEFAULT_USER_ID, t, now) for t in DEFAULT_TICKERS],
    )
