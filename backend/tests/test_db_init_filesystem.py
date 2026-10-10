"""TC-1.10 — init_db creates a missing parent directory (EC-1.1)."""

from db.schema import init_db

import sqlite3


def test_TC_1_10_init_db_creates_missing_parent_directory(tmp_path):
    nested = tmp_path / "a" / "b" / "c"
    db_file = nested / "test.db"

    # Parent directories do not exist yet.
    assert not nested.exists()

    init_db(str(db_file))

    assert db_file.exists(), "DB file must be created"
    assert db_file.stat().st_size > 0, "DB file must be a real (non-empty) SQLite file"

    conn = sqlite3.connect(db_file)
    try:
        count = conn.execute("SELECT COUNT(*) FROM users_profile").fetchone()[0]
    finally:
        conn.close()
    assert count == 1