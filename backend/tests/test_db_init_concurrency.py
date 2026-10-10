import threading

from db.schema import init_db
from tests.helpers import rows


def test_TC_1_9_concurrent_init_seeds_once(tmp_path):
    path = tmp_path / "test.db"
    errors = []
    barrier = threading.Barrier(8)

    def worker():
        try:
            barrier.wait()
            init_db(str(path))
        except Exception as exc:  # noqa: BLE001
            errors.append(exc)

    threads = [threading.Thread(target=worker) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == []
    assert len(rows(path, "SELECT 1 FROM users_profile")) == 1
    assert len(rows(path, "SELECT 1 FROM watchlist")) == 10
