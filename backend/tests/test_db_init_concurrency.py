"""TC-1.9 — concurrent init_db races resolve to exactly one seed pass."""

import threading

from db.schema import init_db

import sqlite3


def test_TC_1_9_concurrent_init_seeds_exactly_once(tmp_path):
    db_file = str(tmp_path / "test.db")

    threads = []
    errors = []

    def worker():
        try:
            init_db(db_file)
        except BaseException as exc:  # noqa: BLE001 — collect any failure
            errors.append(exc)

    for _ in range(8):
        t = threading.Thread(target=worker)
        threads.append(t)
        t.start()
    for t in threads:
        t.join()

    assert not errors, f"unhandled exception during concurrent init: {errors}"

    conn = sqlite3.connect(db_file)
    try:
        profiles = conn.execute("SELECT COUNT(*) FROM users_profile").fetchone()[0]
        watchlist = conn.execute("SELECT COUNT(*) FROM watchlist").fetchone()[0]
    finally:
        conn.close()

    assert profiles == 1, "exactly one profile row expected"
    assert watchlist == 10, "exactly ten watchlist rows expected"