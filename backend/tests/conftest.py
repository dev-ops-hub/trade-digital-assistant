import pytest


@pytest.fixture(autouse=True)
def _isolated_db(tmp_path, monkeypatch):
    """Keep every test (incl. app lifespan startup) off the real db/ directory."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "app-test.db"))
