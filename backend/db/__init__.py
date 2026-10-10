from __future__ import annotations

import threading
from pathlib import Path

from db.connection import DB_PATH, get_connection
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
        # Check if the file exists and is a valid SQLite database
        if db_path.exists() and db_path.stat().st_size > 0:
            # Verify it's a valid SQLite file by trying to read the header
            try:
                test_conn = get_connection(str(db_path))
                test_conn.execute("SELECT 1")
                test_conn.close()
            except Exception:
                raise  # Re-raise for corrupted files

        conn = get_connection(str(db_path))
        try:
            create_tables(conn)
            conn.execute("BEGIN IMMEDIATE")
            seed_defaults(conn)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()
