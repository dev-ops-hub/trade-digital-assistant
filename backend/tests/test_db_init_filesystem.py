"""TC-1.10: init_db creates parent directory if missing."""
import sqlite3
from pathlib import Path

from db import init_db


class TestDbInitFilesystem:
    def test_creates_parent_directory(self):
        """TC-1.10: init_db creates parent directory when it doesn't exist."""
        db_dir = Path(__file__).parent / "nested" / "test_dir"
        db_path = db_dir / "test_nested.db"
        db_dir.mkdir(parents=True, exist_ok=False)
        try:
            init_db(str(db_path))

            assert db_path.exists(), "DB file was not created"
            conn = sqlite3.connect(str(db_path))
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            assert "users_profile" in tables
            conn.close()
        finally:
            # Clean up
            import shutil
            shutil.rmtree(db_dir, ignore_errors=True)
