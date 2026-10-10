"""Shared pytest fixtures.

Ensures tests that boot the FastAPI app default to a throwaway DB path rather
than touching the developer's real `db/` directory.
"""

import os
import tempfile

import pytest


@pytest.fixture(autouse=True)
def _isolated_db_path(tmp_path, monkeypatch):
    """Point `DB_PATH` at a temp dir so app-lifespan lazy-init never touches
    the real `db/` during otherwise DB-touching tests."""
    monkeypatch.setenv("DB_PATH", str(tmp_path / "tda-test.db"))


@pytest.fixture(autouse=True)
def _no_massive_key(monkeypatch):
    """Keep provider-selection tests deterministic."""
    monkeypatch.delenv("MASSIVE_API_KEY", raising=False)