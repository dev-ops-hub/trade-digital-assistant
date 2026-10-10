import sqlite3

import pytest

from db.schema import init_db


def test_TC_1_11_corrupt_file_fails_fast_and_is_untouched(tmp_path):
    path = tmp_path / "test.db"
    payload = b"this is not sqlite!!"
    assert len(payload) == 20
    path.write_bytes(payload)
    with pytest.raises(sqlite3.DatabaseError):
        init_db(str(path))
    assert path.read_bytes() == payload
