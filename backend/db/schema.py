"""SQLite schema (DDL) and lazy initialisation.

Spec §3.2 pins the exact DDL. `init_db()` is idempotent and safe to call
multiple times including concurrently (spec §3.3, decision D2): it is guarded
by a process-wide `threading.Lock` AND is idempotent at the SQL level — six
`CREATE TABLE IF NOT EXISTS` statements, then a single `BEGIN IMMEDIATE`
transaction that counts `users_profile` rows and seeds only when the count is
zero.
"""

import sqlite3
import threading
from pathlib import Path

from db.connection import get_connection
from db.seed import seed_defaults

# Six tables, exactly as pinned by spec §3.2 / PRD §7 / idea.md §7.
DDL_STATEMENTS: list[str] = [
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
]

TABLES = (
    "users_profile",
    "watchlist",
    "positions",
    "trades",
    "portfolio_snapshots",
    "chat_messages",
)

_init_lock = threading.Lock()


def create_tables(conn: sqlite3.Connection) -> None:
    """Run all six `CREATE TABLE IF NOT EXISTS` statements on `conn`."""
    for statement in DDL_STATEMENTS:
        conn.execute(statement)


def init_db(path: str | None = None) -> None:
    """Initialise the schema and seed defaults, idempotently.

    Creates the parent directory if missing (EC-1.1), creates all six tables,
    then — inside a single guarded transaction — seeds exactly one profile row
    and ten watchlist rows only when `users_profile` is empty. Existing data is
    never re-seeded, overwritten, or duplicated (FR-1.6, EC-16). A 0-byte file
    is treated as missing (EC-1.5).
    """
    db_path = path if path is not None else _default_path()

    # Fail fast on a corrupted (non-SQLite) file rather than wiping it (EC-1.2).
    file = Path(db_path)
    if file.exists() and file.stat().st_size > 0:
        _verify_sqlite_file(db_path)

    parent = file.parent
    if str(parent) and not parent.exists():
        parent.mkdir(parents=True, exist_ok=True)

    with _init_lock:
        conn = get_connection(db_path)
        try:
            create_tables(conn)
            conn.execute("BEGIN IMMEDIATE")
            try:
                (count,) = conn.execute(
                    "SELECT COUNT(*) FROM users_profile"
                ).fetchone()
                if count == 0:
                    seed_defaults(conn)
                conn.commit()
            except BaseException:
                conn.rollback()
                raise
        finally:
            conn.close()


def _default_path() -> str:
    # Resolve at call time (not import time) so tests can override `DB_PATH`
    # via env before startup and the real `db/` is never touched.
    from db.connection import resolve_db_path

    return resolve_db_path()


def _verify_sqlite_file(db_path: str) -> None:
    """Raise `sqlite3.DatabaseError` if `db_path` is not a valid SQLite file."""
    conn = sqlite3.connect(db_path)
    try:
        conn.execute("PRAGMA schema_version")
    finally:
        conn.close()