"""TC-1.4 / TC-1.5 — schema DDL.

TC-1.4: `init_db` on a fresh temp path creates exactly the six tables.
TC-1.5: `PRAGMA table_info` for each table matches spec §3.2 exactly,
        including `UNIQUE(user_id, ticker)` on watchlist/positions.
"""

import sqlite3

from db.schema import init_db, TABLES

EXPECTED_COLUMNS = {
    "users_profile": [
        ("id", "TEXT", 0),
        ("cash_balance", "REAL", 1),
        ("created_at", "TEXT", 1),
    ],
    "watchlist": [
        ("id", "TEXT", 0),
        ("user_id", "TEXT", 1),
        ("ticker", "TEXT", 1),
        ("added_at", "TEXT", 1),
    ],
    "positions": [
        ("id", "TEXT", 0),
        ("user_id", "TEXT", 1),
        ("ticker", "TEXT", 1),
        ("quantity", "REAL", 1),
        ("avg_cost", "REAL", 1),
        ("updated_at", "TEXT", 1),
    ],
    "trades": [
        ("id", "TEXT", 0),
        ("user_id", "TEXT", 1),
        ("ticker", "TEXT", 1),
        ("side", "TEXT", 1),
        ("quantity", "REAL", 1),
        ("price", "REAL", 1),
        ("executed_at", "TEXT", 1),
    ],
    "portfolio_snapshots": [
        ("id", "TEXT", 0),
        ("user_id", "TEXT", 1),
        ("total_value", "REAL", 1),
        ("recorded_at", "TEXT", 1),
    ],
    "chat_messages": [
        ("id", "TEXT", 0),
        ("user_id", "TEXT", 1),
        ("role", "TEXT", 1),
        ("content", "TEXT", 1),
        ("actions", "TEXT", 0),
        ("created_at", "TEXT", 1),
    ],
}


def test_TC_1_4_init_db_creates_exactly_six_tables(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(str(db_file))

    conn = sqlite3.connect(db_file)
    try:
        rows = conn.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    finally:
        conn.close()

    table_names = {name for (name,) in rows}
    assert table_names == set(TABLES)


def test_TC_1_5_table_shapes_match_spec(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(str(db_file))

    conn = sqlite3.connect(db_file)
    try:
        for table, expected in EXPECTED_COLUMNS.items():
            info = conn.execute(f"PRAGMA table_info({table})").fetchall()
            # PRAGMA table_info rows: (cid, name, type, notnull, dflt_value, pk)
            actual = [(name, type_, notnull) for (_, name, type_, notnull, _, _) in info]
            assert actual == expected, (
                f"{table}: {actual} != expected {expected}"
            )
    finally:
        conn.close()


def test_TC_1_5_unique_constraints_on_watchlist_and_positions(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(str(db_file))

    conn = sqlite3.connect(db_file)
    try:
        for table in ("watchlist", "positions"):
            indexes = conn.execute(
                f"PRAGMA index_list({table})"
            ).fetchall()
            # index_list rows: (seq, name, unique, origin, partial)
            unique_indexes = [
                name for (_, name, unique, _, _) in indexes if unique == 1
            ]
            assert unique_indexes, f"{table} must carry a UNIQUE constraint"

            # Assert the constraint is specifically over (user_id, ticker) —
            # a UNIQUE(ticker) would still pass the weaker check above but
            # would not pin the shape Sprint 3+ depends on.
            for index_name in unique_indexes:
                cols = conn.execute(
                    f"PRAGMA index_info({index_name})"
                ).fetchall()
                # index_info rows: (seqno, cid, name)
                column_names = {name for (_, _, name) in cols}
                if column_names == {"user_id", "ticker"}:
                    break
            else:
                raise AssertionError(
                    f"{table} UNIQUE constraint must cover exactly "
                    f"(user_id, ticker); got {unique_indexes}"
                )
    finally:
        conn.close()


def test_TC_1_5_chat_messages_actions_nullable_text(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(str(db_file))

    conn = sqlite3.connect(db_file)
    try:
        info = conn.execute("PRAGMA table_info(chat_messages)").fetchall()
        actions = [
            row for row in info if row[1] == "actions"
        ]
        assert actions, "chat_messages.actions column missing"
        (_, _, type_, notnull, _, _) = actions[0]
        assert type_ == "TEXT"
        assert notnull == 0, "chat_messages.actions must be nullable"
    finally:
        conn.close()


def test_TC_1_5_side_and_role_check_constraints(tmp_path):
    db_file = tmp_path / "test.db"
    init_db(str(db_file))

    conn = sqlite3.connect(db_file)
    try:
        trades_sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='trades'"
        ).fetchone()[0]
        assert "CHECK (side IN ('buy', 'sell'))" in trades_sql

        chat_sql = conn.execute(
            "SELECT sql FROM sqlite_master WHERE type='table' AND name='chat_messages'"
        ).fetchone()[0]
        assert "CHECK (role IN ('user', 'assistant'))" in chat_sql
    finally:
        conn.close()