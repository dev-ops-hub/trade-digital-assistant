"""TC-1.6, TC-1.7, TC-1.8: Database seed tests."""
import sqlite3
from pathlib import Path

from db import init_db
from db.seed import DEFAULT_TICKERS


class TestDbSeed:
    def test_seed_default_data(self):
        """TC-1.6: One profile row and ten watchlist rows after init."""
        db_path = Path(__file__).parent / "test_seed.db"
        db_path.unlink(missing_ok=True)
        try:
            init_db(str(db_path))
            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row

            profile = conn.execute("SELECT * FROM users_profile").fetchall()
            assert len(profile) == 1
            assert profile[0]["id"] == "default"
            assert profile[0]["cash_balance"] == 10000.0

            watchlist = conn.execute(
                "SELECT ticker FROM watchlist ORDER BY ticker"
            ).fetchall()
            tickers = [row["ticker"] for row in watchlist]
            assert len(tickers) == 10
            assert set(tickers) == set(DEFAULT_TICKERS)

            conn.close()
        finally:
            db_path.unlink(missing_ok=True)

    def test_no_reseed_on_restart(self):
        """TC-1.7: Second init_db call does not duplicate rows."""
        db_path = Path(__file__).parent / "test_reseed.db"
        db_path.unlink(missing_ok=True)
        try:
            init_db(str(db_path))

            # Modify cash_balance to detect overwrite
            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            conn.execute(
                "UPDATE users_profile SET cash_balance = 5000.0 WHERE id = 'default'"
            )
            conn.commit()
            conn.close()

            # Second init (simulating restart)
            init_db(str(db_path))

            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            profile = conn.execute("SELECT * FROM users_profile").fetchall()
            assert len(profile) == 1
            assert profile[0]["cash_balance"] == 5000.0, "cash_balance was overwritten!"

            watchlist = conn.execute(
                "SELECT COUNT(*) AS cnt FROM watchlist"
            ).fetchone()
            assert watchlist["cnt"] == 10, "Watchlist was duplicated!"

            conn.close()
        finally:
            db_path.unlink(missing_ok=True)

    def test_zero_byte_file_treated_as_missing(self):
        """TC-1.8: 0-byte file triggers lazy-init."""
        db_path = Path(__file__).parent / "test_empty.db"
        db_path.unlink(missing_ok=True)
        try:
            # Create empty file
            db_path.write_text("")
            assert db_path.stat().st_size == 0

            init_db(str(db_path))

            conn = sqlite3.connect(str(db_path))
            conn.row_factory = sqlite3.Row
            profile = conn.execute("SELECT * FROM users_profile").fetchall()
            assert len(profile) == 1

            watchlist = conn.execute(
                "SELECT COUNT(*) AS cnt FROM watchlist"
            ).fetchone()
            assert watchlist["cnt"] == 10

            conn.close()
        finally:
            db_path.unlink(missing_ok=True)
