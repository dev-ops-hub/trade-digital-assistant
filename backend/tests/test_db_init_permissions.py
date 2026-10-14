"""EC-1.9: init_db fails fast with an actionable message when the DB path is not writable."""
import os
import sqlite3

import pytest

from db import init_db
from db.connection import DBNotWritableError

is_root = os.geteuid() == 0
skip_root = pytest.mark.skipif(is_root, reason="root bypasses permission checks")


@skip_root
class TestDbInitPermissions:
    def test_readonly_directory_fails_with_actionable_message(self, tmp_path):
        d = tmp_path / "db"
        d.mkdir()
        d.chmod(0o555)
        db_path = d / "t.db"
        try:
            with pytest.raises(DBNotWritableError) as ei:
                init_db(str(db_path))
        finally:
            d.chmod(0o755)
        msg = str(ei.value)
        assert str(db_path) in msg
        assert f"uid={os.geteuid()}" in msg and f"gid={os.getegid()}" in msg
        st = d.stat()
        assert f"owner uid={st.st_uid}" in msg and f"gid={st.st_gid}" in msg
        assert '--user "$(id -u):$(id -g)"' in msg
        assert "APP_UID" in msg and "APP_GID" in msg
        assert not db_path.exists()

    def test_readonly_existing_db_file_fails(self, tmp_path):
        db_path = tmp_path / "t.db"
        init_db(str(db_path))
        db_path.chmod(0o444)
        try:
            with pytest.raises(DBNotWritableError) as ei:
                init_db(str(db_path))
        finally:
            db_path.chmod(0o644)
        assert str(db_path) in str(ei.value)

    def test_uncreatable_parent_directory_fails(self, tmp_path):
        parent = tmp_path / "ro"
        parent.mkdir()
        parent.chmod(0o555)
        try:
            with pytest.raises(DBNotWritableError) as ei:
                init_db(str(parent / "sub" / "t.db"))
        finally:
            parent.chmod(0o755)
        assert "--user" in str(ei.value)

    def test_error_is_not_a_bare_sqlite_error(self, tmp_path):
        d = tmp_path / "db"
        d.mkdir()
        d.chmod(0o555)
        try:
            with pytest.raises(Exception) as ei:
                init_db(str(d / "t.db"))
        finally:
            d.chmod(0o755)
        assert not isinstance(ei.value, sqlite3.OperationalError)


class TestDbInitWritableUnchanged:
    def test_writable_directory_still_works(self, tmp_path):
        db_path = tmp_path / "db" / "t.db"
        init_db(str(db_path))
        init_db(str(db_path))
        assert db_path.is_file()
