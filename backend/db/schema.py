import os
import threading
from contextlib import closing

from db.connection import get_connection, resolve_db_path
from db.seed import seed_defaults

_init_lock = threading.Lock()

DDL = (
    """
    CREATE TABLE IF NOT EXISTS users_profile (
        id            TEXT PRIMARY KEY,
        cash_balance  REAL NOT NULL DEFAULT 10000.0,
        created_at    TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS watchlist (
        id         TEXT PRIMARY KEY,
        user_id    TEXT NOT NULL DEFAULT 'default',
        ticker     TEXT NOT NULL,
        added_at   TEXT NOT NULL,
        UNIQUE(user_id, ticker)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS positions (
        id          TEXT PRIMARY KEY,
        user_id     TEXT NOT NULL DEFAULT 'default',
        ticker      TEXT NOT NULL,
        quantity    REAL NOT NULL,
        avg_cost    REAL NOT NULL,
        updated_at  TEXT NOT NULL,
        UNIQUE(user_id, ticker)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS trades (
        id           TEXT PRIMARY KEY,
        user_id      TEXT NOT NULL DEFAULT 'default',
        ticker       TEXT NOT NULL,
        side         TEXT NOT NULL CHECK (side IN ('buy', 'sell')),
        quantity     REAL NOT NULL,
        price        REAL NOT NULL,
        executed_at  TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS portfolio_snapshots (
        id           TEXT PRIMARY KEY,
        user_id      TEXT NOT NULL DEFAULT 'default',
        total_value  REAL NOT NULL,
        recorded_at  TEXT NOT NULL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS chat_messages (
        id          TEXT PRIMARY KEY,
        user_id     TEXT NOT NULL DEFAULT 'default',
        role        TEXT NOT NULL CHECK (role IN ('user', 'assistant')),
        content     TEXT NOT NULL,
        actions     TEXT,
        created_at  TEXT NOT NULL
    )
    """,
)


def create_tables(con) -> None:
    for statement in DDL:
        con.execute(statement)


def init_db(path: str | None = None) -> None:
    """Idempotent lazy init: create the schema and seed defaults exactly once.

    Safe to call repeatedly and concurrently. A corrupt (non-SQLite, non-empty)
    file raises sqlite3.DatabaseError and is never modified or re-created.
    """
    db_path = path or resolve_db_path()
    with _init_lock:
        parent = os.path.dirname(os.path.abspath(db_path))
        os.makedirs(parent, exist_ok=True)
        with closing(get_connection(db_path)) as con:
            create_tables(con)
            con.execute("BEGIN IMMEDIATE")
            try:
                (count,) = con.execute("SELECT COUNT(*) FROM users_profile").fetchone()
                if count == 0:
                    seed_defaults(con)
                con.execute("COMMIT")
            except BaseException:
                con.execute("ROLLBACK")
                raise
