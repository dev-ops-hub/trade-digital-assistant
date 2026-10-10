"""TC-1.18 / TC-1.22 — Docker skeleton integration (requires Docker).

TC-1.18: build the image, run it with a bind-mounted db dir, health check on
         the mapped port, and confirm `trade-digital-assistant.db` appears on
         the host bind-mount path (not only inside the image layer).
TC-1.22: stop (not `rm -v`), re-run against the same bind mount, health check
         again, and confirm seeded row counts are unchanged (no reseed).

Marked as a slow/Docker-dependent suite: skipped unless Docker is available.
"""

import shutil
import socket
import subprocess
import time
import urllib.request
from pathlib import Path

import pytest

IMAGE = "tda-sprint1-skeleton"
REPO_ROOT = Path(__file__).resolve().parent.parent.parent  # backend/tests -> backend -> repo root


def _docker_available() -> bool:
    if shutil.which("docker") is None:
        return False
    try:
        subprocess.run(
            ["docker", "info"],
            check=True,
            capture_output=True,
            timeout=30,
        )
        return True
    except Exception:  # noqa: BLE001
        return False


pytestmark = pytest.mark.skipif(
    not _docker_available(), reason="Docker not available — skipping Docker suite"
)


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_healthy(port: int, timeout: float = 60.0) -> bytes:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(
                f"http://127.0.0.1:{port}/api/health", timeout=2
            ) as resp:
                return resp.read()
        except Exception:  # noqa: BLE001
            time.sleep(1.0)
    raise AssertionError("health endpoint did not come up in time")


def _run(cmd, **kwargs):
    return subprocess.run(cmd, check=True, capture_output=True, text=True, **kwargs)


def _stop_container(name):
    subprocess.run(
        ["docker", "stop", name], capture_output=True, text=True, check=False
    )
    subprocess.run(
        ["docker", "rm", name], capture_output=True, text=True, check=False
    )


def test_TC_1_18_and_TC_1_22_docker_skeleton_health_and_bind_mount(tmp_path):
    # TC-1.18 build.
    _run(["docker", "build", "-t", IMAGE, "."], cwd=str(REPO_ROOT))

    host_db = tmp_path / "db"
    host_db.mkdir()
    port = _free_port()
    container = "tda-sprint1-test"

    def start_container():
        _stop_container(container)
        _run(
            [
                "docker", "run", "-d",
                "--name", container,
                "-p", f"{port}:8000",
                "-v", f"{host_db}:/app/db",
                IMAGE,
            ],
            cwd=str(REPO_ROOT),
        )

    try:
        start_container()
        body = _wait_healthy(port)
        assert b'"status": "ok"' in body

        db_file = host_db / "trade-digital-assistant.db"
        assert db_file.exists(), "SQLite file must appear on the host bind mount"

        # TC-1.22: stop (not rm -v) and re-run against the same host db dir.
        subprocess.run(
            ["docker", "stop", container], check=False,
            capture_output=True, text=True,
        )
        subprocess.run(
            ["docker", "rm", container], check=False,
            capture_output=True, text=True,
        )

        start_container()
        body = _wait_healthy(port)
        assert b'"status": "ok"' in body

        # Row counts unchanged across restart: no reseed.
        import sqlite3

        conn = sqlite3.connect(db_file)
        try:
            profiles = conn.execute(
                "SELECT COUNT(*) FROM users_profile"
            ).fetchone()[0]
            watchlist = conn.execute(
                "SELECT COUNT(*) FROM watchlist"
            ).fetchone()[0]
        finally:
            conn.close()
        assert profiles == 1, "profile row count must stay 1 after restart"
        assert watchlist == 10, "watchlist row count must stay 10 after restart"
    finally:
        _stop_container(container)