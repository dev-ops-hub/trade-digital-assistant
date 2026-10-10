"""TC-1.18, TC-1.22, AC-1.19. Marked slow: require a running Docker daemon.

Run with: uv run pytest -m slow
"""

import shutil
import sqlite3
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
IMAGE = "tda-sprint1-skeleton"
PORT = 18000

pytestmark = pytest.mark.slow


def _docker_available() -> bool:
    if shutil.which("docker") is None:
        return False
    return subprocess.run(["docker", "info"], check=False, capture_output=True).returncode == 0


def _run(*args, **kw):
    return subprocess.run(args, check=False, capture_output=True, text=True, **kw)


def _health(timeout=40):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://localhost:{PORT}/api/health", timeout=2) as r:
                return r.status, r.read().decode()
        except Exception:  # noqa: BLE001
            time.sleep(0.5)
    raise AssertionError("health check never succeeded")


def _counts(db_file):
    con = sqlite3.connect(db_file)
    try:
        return (
            con.execute("SELECT COUNT(*) FROM users_profile").fetchone()[0],
            con.execute("SELECT COUNT(*) FROM watchlist").fetchone()[0],
        )
    finally:
        con.close()


def test_AC_1_19_dockerfile_is_single_stage_python_only():
    text = (REPO / "Dockerfile").read_text()
    froms = [ln for ln in text.splitlines() if ln.strip().upper().startswith("FROM ")]
    assert len(froms) == 1
    assert "python" in froms[0].lower()
    assert "node" not in text.lower() and "npm" not in text.lower()


@pytest.mark.skipif(not _docker_available(), reason="Docker daemon not available")
def test_TC_1_18_and_TC_1_22_container_health_bind_mount_and_restart(tmp_path):
    db_dir = tmp_path / "db"
    db_dir.mkdir()
    build = _run("docker", "build", "-t", IMAGE, str(REPO))
    assert build.returncode == 0, build.stderr

    def start():
        r = _run(
            "docker",
            "run",
            "-d",
            "--name",
            IMAGE,
            "-p",
            f"{PORT}:8000",
            "-v",
            f"{db_dir}:/app/db",
            IMAGE,
        )
        assert r.returncode == 0, r.stderr

    _run("docker", "rm", "-f", IMAGE)
    try:
        start()
        status, body = _health()
        assert status == 200 and '"ok"' in body
        db_file = db_dir / "trade-digital-assistant.db"
        assert db_file.is_file()
        assert _counts(db_file) == (1, 10)
        _run("docker", "stop", IMAGE)
        _run("docker", "rm", IMAGE)
        start()
        status, _ = _health()
        assert status == 200
        assert _counts(db_file) == (1, 10)
    finally:
        _run("docker", "rm", "-f", IMAGE)
