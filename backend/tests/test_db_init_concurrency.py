"""TC-1.9: Concurrent init_db concurrency test."""
import concurrent.futures
import sqlite3
from pathlib import Path

from db import init_db


class TestDbInitConcurrency:
    def test_concurrent_init_db(self):
        """TC-1.9: N threads calling init_db simultaneously produce exactly one seed."""
        db_path = Path(__file__).parent / "test_concurrent.db"
        db_path.unlink(missing_ok=True)
        try:
            n_threads = 8

            def _init():
                init_db(str(db_path))

            with concurrent.futures.ThreadPoolExecutor(max_workers=n_threads) as exe:
                futures = [exe.submit(_init) for _ in range(n_threads)]
                for f in concurrent.futures.as_completed(futures):
                    f.result()  # re-raise if any thread failed

            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            profile = conn.execute("SELECT COUNT(*) AS cnt FROM users_profile").fetchone()
            assert profile["cnt"] == 1, f"Expected 1 profile row, got {profile['cnt']}"

            watchlist = conn.execute("SELECT COUNT(*) AS cnt FROM watchlist").fetchone()
            assert watchlist["cnt"] == 10, f"Expected 10 watchlist rows, got {watchlist['cnt']}"

            conn.close()
        finally:
            db_path.unlink(missing_ok=True)
