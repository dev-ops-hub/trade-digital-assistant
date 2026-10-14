"""TC-1.11: Corrupted database file handling."""
import sqlite3
from pathlib import Path

from db import init_db


class TestDbInitCorruption:
    def test_corrupted_file_raises_error(self):
        """TC-1.11: Non-SQLite bytes raise an error, file not silently re-created."""
        db_path = Path(__file__).parent / "test_corrupt.db"
        db_path.unlink(missing_ok=True)
        try:
            # Write arbitrary non-SQLite bytes
            db_path.write_bytes(b"\x00" * 20 + b"not a sqlite database")
            original_size = db_path.stat().st_size

            import pytest
            with pytest.raises((sqlite3.DatabaseError, sqlite3.OperationalError)):
                init_db(str(db_path))

            # File should still exist with original content
            assert db_path.exists(), "File was deleted"
            assert db_path.stat().st_size == original_size, "File was modified"

        finally:
            db_path.unlink(missing_ok=True)
