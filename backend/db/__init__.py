from __future__ import annotations

import threading
from pathlib import Path

from db.connection import DB_PATH, DBNotWritableError, check_db_writable, get_connection
from db.schema import create_tables
from db.seed import seed_defaults

_init_lock = threading.Lock()


def init_db(path: str | None = None) -> None:
    """Idempotent lazy initializer. Safe to call multiple times, including concurrently.

    Creates the parent directory if missing, creates all six tables if they
    don't exist, and seeds default data if the users_profile table is empty.
    """
    db_path = Path(path or DB_PATH)

    with _init_lock:
        check_db_writable(str(db_path))
        conn = get_connection(str(db_path))
        try:
            # Verify the file is a valid SQLite database (raises on corruption)
            conn.execute("SELECT 1")
            create_tables(conn)
            conn.execute("BEGIN IMMEDIATE")
            seed_defaults(conn)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
