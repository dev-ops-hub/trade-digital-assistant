import sqlite3

from db.schema import init_db
from tests.helpers import rows

TABLES = {
    "users_profile",
    "watchlist",
    "positions",
    "trades",
    "portfolio_snapshots",
    "chat_messages",
}


def test_TC_1_4_creates_exactly_six_tables(tmp_path):
    path = tmp_path / "test.db"
    init_db(str(path))
    names = {r[0] for r in rows(path, "SELECT name FROM sqlite_master WHERE type='table'")}
    names -= {"sqlite_sequence"}
    assert names == TABLES


def _cols(path, table):
    # (name, type, notnull, default)
    return {r[1]: (r[2], r[3], r[4]) for r in rows(path, f"PRAGMA table_info({table})")}


def _unique_sets(path, table):
    out = []
    for r in rows(path, f"PRAGMA index_list({table})"):
        if r[2]:  # unique
            cols = [c[2] for c in rows(path, f"PRAGMA index_info({r[1]})")]
            out.append(cols)
    return out


def test_TC_1_5_column_shapes_match_ddl(tmp_path):
    path = tmp_path / "test.db"
    init_db(str(path))

    assert _cols(path, "users_profile") == {
        "id": ("TEXT", 0, None),
        "cash_balance": ("REAL", 1, "10000.0"),
        "created_at": ("TEXT", 1, None),
    }
    assert _cols(path, "watchlist") == {
        "id": ("TEXT", 0, None),
        "user_id": ("TEXT", 1, "'default'"),
        "ticker": ("TEXT", 1, None),
        "added_at": ("TEXT", 1, None),
    }
    assert _cols(path, "positions") == {
        "id": ("TEXT", 0, None),
        "user_id": ("TEXT", 1, "'default'"),
        "ticker": ("TEXT", 1, None),
        "quantity": ("REAL", 1, None),
        "avg_cost": ("REAL", 1, None),
        "updated_at": ("TEXT", 1, None),
    }
    assert _cols(path, "trades") == {
        "id": ("TEXT", 0, None),
        "user_id": ("TEXT", 1, "'default'"),
        "ticker": ("TEXT", 1, None),
        "side": ("TEXT", 1, None),
        "quantity": ("REAL", 1, None),
        "price": ("REAL", 1, None),
        "executed_at": ("TEXT", 1, None),
    }
    assert _cols(path, "portfolio_snapshots") == {
        "id": ("TEXT", 0, None),
        "user_id": ("TEXT", 1, "'default'"),
        "total_value": ("REAL", 1, None),
        "recorded_at": ("TEXT", 1, None),
    }
    assert _cols(path, "chat_messages") == {
        "id": ("TEXT", 0, None),
        "user_id": ("TEXT", 1, "'default'"),
        "role": ("TEXT", 1, None),
        "content": ("TEXT", 1, None),
        "actions": ("TEXT", 0, None),  # nullable
        "created_at": ("TEXT", 1, None),
    }
    assert ["user_id", "ticker"] in _unique_sets(path, "watchlist")
    assert ["user_id", "ticker"] in _unique_sets(path, "positions")


def test_TC_1_5_check_constraints_enforced(tmp_path):
    path = tmp_path / "test.db"
    init_db(str(path))
    con = sqlite3.connect(path)
    try:
        for sql in (
            "INSERT INTO trades VALUES ('t','default','AAPL','hold',1,1,'x')",
            "INSERT INTO chat_messages VALUES ('c','default','system','hi',NULL,'x')",
        ):
            try:
                con.execute(sql)
            except sqlite3.IntegrityError:
                continue
            raise AssertionError(f"CHECK constraint not enforced: {sql}")
    finally:
        con.close()
