"""TC-1.4, TC-1.5: Database schema tests."""
import sqlite3
from pathlib import Path

from db import init_db


class TestDbSchema:
    def test_all_six_tables_created(self):
        """TC-1.4: All six tables exist after init_db."""
        db_path = Path(__file__).parent / "test_schema.db"
        db_path.unlink(missing_ok=True)
        try:
            init_db(str(db_path))
            conn = sqlite3.connect(str(db_path))
            tables = {
                row[0]
                for row in conn.execute(
                    "SELECT name FROM sqlite_master WHERE type='table'"
                ).fetchall()
            }
            expected = {
                "users_profile",
                "watchlist",
                "positions",
                "trades",
                "portfolio_snapshots",
                "chat_messages",
            }
            assert tables == expected, f"Missing tables: {expected - tables}"
            conn.close()
        finally:
            db_path.unlink(missing_ok=True)

    def test_table_columns_and_constraints(self):
        """TC-1.5: Column names/types/constraints match spec exactly."""
        db_path = Path(__file__).parent / "test_schema_cols.db"
        db_path.unlink(missing_ok=True)
        try:
            init_db(str(db_path))
            conn = sqlite3.connect(str(db_path))

            # Check UNIQUE constraint on watchlist by inspecting CREATE TABLE SQL
            sql_watchlist = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND tbl_name='watchlist'"
            ).fetchone()[0]
            assert "UNIQUE(user_id, ticker)" in sql_watchlist, (
                "Missing UNIQUE(user_id, ticker) on watchlist"
            )

            # Check UNIQUE constraint on positions
            sql_positions = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND tbl_name='positions'"
            ).fetchone()[0]
            assert "UNIQUE(user_id, ticker)" in sql_positions, (
                "Missing UNIQUE(user_id, ticker) on positions"
            )

            # Check positions.quantity and avg_cost are REAL
            pos_cols = {
                row[1]: row[2]
                for row in conn.execute("PRAGMA table_info(positions)").fetchall()
            }
            assert pos_cols["quantity"] == "REAL", "positions.quantity should be REAL"
            assert pos_cols["avg_cost"] == "REAL", "positions.avg_cost should be REAL"

            # Check chat_messages.actions is nullable TEXT
            chat_cols = {
                row[1]: (row[2], row[3])
                for row in conn.execute("PRAGMA table_info(chat_messages)").fetchall()
            }
            assert chat_cols["actions"][0] == "TEXT", "chat_messages.actions should be TEXT"
            assert chat_cols["actions"][1] == 0, "chat_messages.actions should be nullable"

            # Check trades.side has CHECK constraint
            trades_cols = {
                row[1]: (row[2], row[3])
                for row in conn.execute("PRAGMA table_info(trades)").fetchall()
            }
            assert trades_cols["side"][0] == "TEXT", "trades.side should be TEXT"

            # Verify trades.side CHECK constraint via CREATE TABLE SQL
            sql_trades = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND tbl_name='trades'"
            ).fetchone()[0]
            assert "CHECK (side IN ('buy', 'sell'))" in sql_trades, (
                "Missing CHECK (side IN ('buy', 'sell')) on trades.side"
            )

            conn.close()
        finally:
            db_path.unlink(missing_ok=True)
