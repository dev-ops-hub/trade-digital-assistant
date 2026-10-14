from __future__ import annotations

import os
import sqlite3
from pathlib import Path

DB_PATH = os.environ.get("DB_PATH", "db/trade-digital-assistant.db")


class DBNotWritableError(RuntimeError):
    """The SQLite DB directory or file cannot be opened for writing by this process."""


def _owner(path: Path) -> str:
    try:
        st = path.stat()
        return f"owner uid={st.st_uid} gid={st.st_gid}"
    except OSError:
        return "owner unknown"


def check_db_writable(path: str | None = None) -> None:
    """Fail fast with an actionable message if the DB location is not writable.

    Checks only; never chmods, chowns or falls back to another location. SQLite
    in WAL mode needs the directory writable (for -wal/-shm files) as well as the file.
    """
    db_path = Path(os.path.abspath(path or DB_PATH))
    directory = db_path.parent
    problem = None
    try:
        directory.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        problem = f"cannot create directory {directory} ({exc.strerror})"
    if problem is None and not os.access(directory, os.W_OK | os.X_OK):
        problem = f"directory {directory} is not writable"
    if problem is None and db_path.exists() and not os.access(db_path, os.R_OK | os.W_OK):
        problem = f"file {db_path} is not readable and writable"
    if problem is None:
        return
    target = directory if directory.exists() else next(
        (p for p in directory.parents if p.exists()), directory
    )
    raise DBNotWritableError(
        f"Cannot open SQLite database at {db_path}: {problem}. "
        f"Process uid={os.geteuid()} gid={os.getegid()}; "
        f"{target} {_owner(target)}"
        + (f"; {db_path} {_owner(db_path)}" if db_path.exists() else "")
        + ". Fix: run the container with --user \"$(id -u):$(id -g)\" "
        "(the db/ bind mount must be owned by that user), or build the image with "
        "APP_UID/APP_GID matching the bind mount owner "
        "(--build-arg APP_UID=$(id -u) --build-arg APP_GID=$(id -g))."
    )


def get_connection(path: str | None = None) -> sqlite3.Connection:
    """Get a SQLite connection, creating the parent directory if needed."""
    db_path = Path(path or DB_PATH)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn
