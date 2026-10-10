import sqlite3

from db.schema import init_db
from tests.helpers import DEFAULT_TICKERS, rows


def _assert_seeded(path):
    prof = rows(path, "SELECT id, cash_balance FROM users_profile")
    assert prof == [("default", 10000.0)]
    wl = rows(path, "SELECT ticker FROM watchlist")
    assert len(wl) == 10
    assert {r[0] for r in wl} == DEFAULT_TICKERS


def test_TC_1_6_fresh_db_is_seeded(tmp_path):
    path = tmp_path / "test.db"
    init_db(str(path))
    _assert_seeded(path)


def test_TC_1_7_second_init_does_not_reseed_or_overwrite(tmp_path):
    path = tmp_path / "test.db"
    init_db(str(path))
    con = sqlite3.connect(path)
    con.execute("UPDATE users_profile SET cash_balance = 1234.5")
    con.execute("DELETE FROM watchlist WHERE ticker = 'AAPL'")
    con.commit()
    con.close()
    init_db(str(path))
    assert rows(path, "SELECT cash_balance FROM users_profile") == [(1234.5,)]
    assert len(rows(path, "SELECT 1 FROM watchlist")) == 9  # AAPL not re-added


def test_TC_1_7_second_init_keeps_clean_counts(tmp_path):
    path = tmp_path / "test.db"
    init_db(str(path))
    init_db(str(path))
    _assert_seeded(path)


def test_TC_1_8_zero_byte_file_treated_as_missing(tmp_path):
    path = tmp_path / "test.db"
    path.write_bytes(b"")
    init_db(str(path))
    _assert_seeded(path)
