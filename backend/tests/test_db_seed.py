"""TC-1.6 / TC-1.7 / TC-1.8 — seed data and no-reseed behaviour.

TC-1.6: fresh init seeds 1 profile row (id="default", cash_balance=10000.0)
        and exactly ten watchlist rows.
TC-1.7: a second init_db call against the same path does not duplicate or
        overwrite (manual cash_balance modification preserved).
TC-1.8: a 0-byte file is treated as missing and seeded afresh.
"""

import sqlite3

from db.seed import DEFAULT_WATCHLIST_TICKERS
from db.schema import init_db

EXPECTED_TICKERS = {
    "AAPL", "GOOGL", "MSFT", "AMZN", "TSLA",
    "NVDA", "META", "JPM", "V", "NFLX",
}


def test_TC_1_6_fresh_init_seeds_one_profile_and_ten_watchlist(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(str(db_file))

    conn = sqlite3.connect(db_file)
    try:
        profiles = conn.execute("SELECT * FROM users_profile").fetchall()
        assert len(profiles) == 1
        (id_, cash, created_at) = profiles[0]
        assert id_ == "default"
        assert cash == 10000.0
        assert created_at

        watchlist = {
            ticker for (ticker,) in conn.execute(
                "SELECT ticker FROM watchlist"
            ).fetchall()
        }
        assert watchlist == EXPECTED_TICKERS
        assert tuple(DEFAULT_WATCHLIST_TICKERS) == (
            "AAPL", "GOOGL", "MSFT", "AMZN", "TSLA",
            "NVDA", "META", "JPM", "V", "NFLX",
        )
    finally:
        conn.close()


def test_TC_1_7_second_init_does_not_reseed_or_overwrite(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(str(db_file))

    conn = sqlite3.connect(db_file)
    try:
        conn.execute("UPDATE users_profile SET cash_balance = 4321.5")
        conn.execute("DELETE FROM watchlist WHERE ticker = 'TSLA'")
        conn.commit()
    finally:
        conn.close()

    # Simulate a restart.
    init_db(str(db_file))

    conn = sqlite3.connect(db_file)
    try:
        (cash,) = conn.execute(
            "SELECT cash_balance FROM users_profile WHERE id = 'default'"
        ).fetchone()
        assert cash == 4321.5, "manual cash_balance change must be preserved"

        profiles = conn.execute("SELECT COUNT(*) FROM users_profile").fetchone()[0]
        assert profiles == 1, "profile must not be duplicated on restart"

        watchlist = {
            ticker for (ticker,) in conn.execute(
                "SELECT ticker FROM watchlist"
            ).fetchall()
        }
        assert watchlist == EXPECTED_TICKERS - {"TSLA"}, (
            "watchlist must not be re-seeded on restart"
        )
    finally:
        conn.close()


def test_TC_1_8_zero_byte_file_treated_as_missing(tmp_path):
    db_file = tmp_path / "test.db"
    db_file.write_bytes(b"")

    init_db(str(db_file))

    conn = sqlite3.connect(db_file)
    try:
        profiles = conn.execute("SELECT COUNT(*) FROM users_profile").fetchone()[0]
        assert profiles == 1
        watchlist = {
            ticker for (ticker,) in conn.execute(
                "SELECT ticker FROM watchlist"
            ).fetchall()
        }
        assert watchlist == EXPECTED_TICKERS
    finally:
        conn.close()