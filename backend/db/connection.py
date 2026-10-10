"""SQLite connection resolution.

`DB_PATH` defaults to `db/trade-digital-assistant.db` relative to the process
working directory (which is `/app` inside the container, matching the
`./db:/app/db` bind mount), and is overridable via a `DB_PATH` environment
variable so tests can point at a temp file (spec §3.2). Access is synchronous
stdlib `sqlite3` (spec §3.3, decision D3).
"""

import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = "db/trade-digital-assistant.db"


def resolve_db_path() -> str:
    """Return the DB path from the `DB_PATH` env var, or the default."""
    return os.environ.get("DB_PATH", DEFAULT_DB_PATH)


DB_PATH = resolve_db_path()


def get_connection(path: str | None = None) -> sqlite3.Connection:
    """Open a SQLite connection to `path` (or the resolved `DB_PATH`).

    When `path` is None the DB path is resolved lazily (at call time) so a
    `DB_PATH` env override set after import is honoured — important for tests
    and for Sprint 3's trade-engine callers.

    Uses the default row factory (plain tuples); callers that need named
    columns set `conn.row_factory = sqlite3.Row` themselves.
    """
    db_path = path if path is not None else resolve_db_path()
    return sqlite3.connect(db_path)