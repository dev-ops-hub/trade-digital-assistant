"""TC-1.11 — corrupted (non-SQLite) DB file fails fast, never wiped (EC-1.2)."""

import sqlite3

import pytest

from db.schema import init_db


def test_TC_1_11_corrupted_file_raises_and_is_left_unmodified(tmp_path):
    db_file = tmp_path / "test.db"
    original = b"this is definitely not a sqlite file"
    db_file.write_bytes(original)

    with pytest.raises(sqlite3.DatabaseError):
        init_db(str(db_file))

    # The file must be left exactly as-is — not silently re-created or wiped.
    assert db_file.read_bytes() == original