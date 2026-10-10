from db.schema import init_db
from tests.helpers import rows


def test_TC_1_10_creates_missing_parent_directory(tmp_path):
    path = tmp_path / "nested" / "deeper" / "test.db"
    assert not path.parent.exists()
    init_db(str(path))
    assert path.is_file()
    assert len(rows(path, "SELECT 1 FROM users_profile")) == 1
