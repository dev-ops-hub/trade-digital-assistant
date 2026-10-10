import os
import sqlite3

DEFAULT_DB_PATH = "db/trade-digital-assistant.db"


def resolve_db_path() -> str:
    """DB file location. Relative to the process cwd (/app in the container)."""
    return os.environ.get("DB_PATH") or DEFAULT_DB_PATH


def get_connection(path: str | None = None) -> sqlite3.Connection:
    """Open a connection in autocommit mode so callers control transactions explicitly."""
    con = sqlite3.connect(path or resolve_db_path(), timeout=30, isolation_level=None)
    return con
