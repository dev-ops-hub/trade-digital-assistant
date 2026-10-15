"""Sprint 1 Docker integration tests (slow, require a Docker daemon).

TC-1.18  build + run + health + host-visible SQLite file
TC-1.22  stop/start against the same bind mount: no reseed
TC-1.24  container process is non-root (uid != 0), image USER is `app`
TC-1.25  code dir /app/backend is not writable; /app/db is writable without a mount
TC-1.26  bind-mounted DB persists across restart under the non-root user
TC-1.27  works with an arbitrary `--user <uid>:<gid>` (Linux bind-mount ownership)
TC-1.28  Dockerfile text: ARGs, USER, direct uvicorn CMD (static, no Docker needed)
TC-1.29  ownership mismatch on /app/db (volume approximation of a Linux bind mount)

The whole Docker suite is skipped cleanly when the `docker` CLI or daemon is
unavailable. Select/deselect with `-m docker` / `-m "not docker"`.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import sqlite3
import subprocess
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[2]
DOCKERFILE = REPO_ROOT / "Dockerfile"
IMAGE = "tda-sprint1-skeleton"
DB_FILE = "trade-digital-assistant.db"
ARBITRARY_UID = 4242  # not 1000, not 0, not any uid baked into the image


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def _docker(*args: str, check: bool = True, timeout: int = 600) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, check=check, timeout=timeout
    )


def _docker_available() -> bool:
    if shutil.which("docker") is None:
        return False
    try:
        return _docker("info", check=False, timeout=30).returncode == 0
    except (subprocess.TimeoutExpired, OSError):
        return False


needs_docker = [
    pytest.mark.docker,
    pytest.mark.skipif(not _docker_available(), reason="Docker CLI/daemon not available"),
]


def _wait_health(port: int, timeout: float = 40.0) -> tuple[int, str]:
    deadline = time.time() + timeout
    last: Exception | None = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as r:
                return r.status, r.read().decode()
        except (urllib.error.URLError, ConnectionError, OSError) as exc:
            last = exc
            time.sleep(0.5)
    raise AssertionError(f"health check never succeeded: {last!r}")


def _host_port(name: str) -> int:
    out = _docker("port", name, "8000/tcp").stdout.strip().splitlines()[0]
    return int(out.rsplit(":", 1)[1])


def _run(db_dir: Path, name: str, *extra: str) -> int:
    """Start a detached container with db_dir bind-mounted; return host port."""
    _docker(
        "run", "-d", "--name", name, "-p", "127.0.0.1::8000",
        "-v", f"{db_dir}:/app/db", *extra, IMAGE,
    )
    return _host_port(name)


def _rm(name: str) -> None:
    _docker("rm", "-f", name, check=False)


def _counts(db_path: Path) -> tuple[int, int]:
    conn = sqlite3.connect(str(db_path))
    try:
        profile = conn.execute("SELECT COUNT(*) FROM users_profile").fetchone()[0]
        watch = conn.execute("SELECT COUNT(*) FROM watchlist").fetchone()[0]
        return profile, watch
    finally:
        conn.close()


@pytest.fixture(scope="module")
def image():
    if not _docker_available():
        pytest.skip("Docker CLI/daemon not available")
    build = _docker("build", "-t", IMAGE, str(REPO_ROOT), check=False)
    assert build.returncode == 0, build.stderr[-2000:]
    return IMAGE


@pytest.fixture
def db_dir(tmp_path: Path) -> Path:
    d = tmp_path / "db"
    d.mkdir()
    # Writable by any uid so the arbitrary-uid test is portable. The default
    # (uid 1000) path does not depend on this on Docker Desktop, which maps ownership.
    d.chmod(0o777)
    return d


@pytest.fixture
def cname():
    name = f"tda-s1-{uuid.uuid4().hex[:8]}"
    yield name
    _rm(name)


# --------------------------------------------------------------------------
# TC-1.28: static Dockerfile checks (no Docker required)
# --------------------------------------------------------------------------
class TestDockerfileText:
    def test_non_root_shape(self):
        """TC-1.28: ARGs default 1000, USER app:app, direct uvicorn CMD, no `uv run`."""
        text = DOCKERFILE.read_text()
        lines = [l.strip() for l in text.splitlines() if not l.strip().startswith("#")]
        body = "\n".join(lines)
        assert re.search(r"^ARG APP_UID=1000$", body, re.M)
        assert re.search(r"^ARG APP_GID=1000$", body, re.M)
        assert re.search(r"^USER app:app$", body, re.M)
        assert "PYTHONDONTWRITEBYTECODE=1" in body
        cmd = [l for l in lines if l.startswith("CMD ")]
        assert len(cmd) == 1
        argv = json.loads(cmd[0][len("CMD "):])
        assert argv[0] == "uvicorn"
        assert "uv" not in argv[:2] and "run" not in argv[:2]
        # USER must come after the root-only build steps and before CMD
        assert body.index("USER app:app") > body.index("uv sync --frozen")
        assert body.index("USER app:app") < body.index("CMD ")

    def test_single_stage_python_only(self):
        """AC-1.19 superseded by Sprint 9 (FR-9.1): the Dockerfile is multi-stage
        (Node build stage, then Python), but the FINAL stage stays Python-only
        with no node/npm runtime."""
        text = DOCKERFILE.read_text()
        froms = re.findall(r"^FROM ", text, re.M)
        assert len(froms) == 2
        final = text.rsplit("\nFROM ", 1)[1]
        assert final.startswith("python:3.12-slim")
        assert "node" not in final.lower().replace("nonexistent", "")


# --------------------------------------------------------------------------
# Docker integration
# --------------------------------------------------------------------------
@pytest.mark.docker
@pytest.mark.skipif(not _docker_available(), reason="Docker CLI/daemon not available")
class TestDockerSkeleton:
    def test_tc_1_18_health_and_host_db(self, image, db_dir, cname):
        """TC-1.18 (AC-1.16/1.17/1.18): health 200, DB file on host, one uvicorn process."""
        port = _run(db_dir, cname)
        status, body = _wait_health(port)
        assert status == 200 and json.loads(body) == {"status": "ok"}
        assert (db_dir / DB_FILE).is_file()
        top = _docker("top", cname).stdout
        assert len([l for l in top.splitlines() if "uvicorn" in l]) == 1

    def test_tc_1_22_restart_no_reseed(self, image, db_dir, cname):
        """TC-1.22 (EC-1.6): stop/start on same bind mount keeps 1 profile / 10 watchlist rows."""
        port = _run(db_dir, cname)
        _wait_health(port)
        _docker("stop", cname)
        assert _counts(db_dir / DB_FILE) == (1, 10)
        _docker("start", cname)
        _wait_health(_host_port(cname))
        _docker("stop", cname)
        assert _counts(db_dir / DB_FILE) == (1, 10)

    def test_tc_1_24_process_is_not_root(self, image, db_dir, cname):
        """TC-1.24 (AC-1.23): image USER is app (not root); the serving process uid != 0."""
        cfg_user = _docker("image", "inspect", "-f", "{{.Config.User}}", image).stdout.strip()
        assert cfg_user == "app:app"
        port = _run(db_dir, cname)
        _wait_health(port)
        # PID 1 is uvicorn itself (direct CMD, no `uv run` wrapper): check its real/effective uid.
        pid1_cmd = _docker("exec", cname, "cat", "/proc/1/cmdline").stdout
        assert "uvicorn" in pid1_cmd
        status = _docker("exec", cname, "cat", "/proc/1/status").stdout
        uids = re.search(r"^Uid:\s+(\d+)\s+(\d+)", status, re.M).groups()
        assert uids == ("1000", "1000")
        uid = _docker("exec", cname, "id", "-u").stdout.strip()
        assert uid == "1000"  # default APP_UID

    def test_tc_1_25_code_readonly_db_writable(self, image):
        """TC-1.25 (AC-1.24): /app/backend not writable, /app/db writable (no mount)."""
        ro = _docker(
            "run", "--rm", "--entrypoint", "sh", image, "-c",
            "touch /app/backend/probe", check=False,
        )
        assert ro.returncode != 0
        assert "denied" in ro.stderr.lower() or "read-only" in ro.stderr.lower()
        rw = _docker(
            "run", "--rm", "--entrypoint", "sh", image, "-c",
            "touch /app/db/probe && rm /app/db/probe",
            check=False,
        )
        assert rw.returncode == 0, rw.stderr

    def test_tc_1_26_persists_across_restart_as_non_root(self, image, db_dir, cname):
        """TC-1.26 (AC-1.25): a row written to the bind-mounted DB survives container removal."""
        port = _run(db_dir, cname)
        _wait_health(port)
        _docker("stop", cname)
        conn = sqlite3.connect(str(db_dir / DB_FILE))
        conn.execute("UPDATE users_profile SET cash_balance = 4321.5")
        conn.commit()
        conn.close()
        _rm(cname)  # remove the container entirely; only the bind mount remains
        port = _run(db_dir, cname)
        _wait_health(port)
        _docker("stop", cname)
        conn = sqlite3.connect(str(db_dir / DB_FILE))
        try:
            cash = conn.execute("SELECT cash_balance FROM users_profile").fetchone()[0]
        finally:
            conn.close()
        assert cash == 4321.5
        assert _counts(db_dir / DB_FILE) == (1, 10)

    def test_tc_1_27_arbitrary_user(self, image, db_dir, cname):
        """TC-1.27 (AC-1.26): `--user <uid>:<gid>` not present in the image still serves + writes DB."""
        port = _run(db_dir, cname, "--user", f"{ARBITRARY_UID}:{ARBITRARY_UID}")
        status, _ = _wait_health(port)
        assert status == 200
        assert _docker("exec", cname, "id", "-u").stdout.strip() == str(ARBITRARY_UID)
        assert (db_dir / DB_FILE).is_file()
        _docker("stop", cname)
        assert _counts(db_dir / DB_FILE) == (1, 10)

    def test_tc_1_29_ownership_mismatch_approximation(self, image, cname):
        """TC-1.29 (AC-1.27, EC-1.9): enforced uid ownership on /app/db.

        APPROXIMATION of a Linux-host bind mount: a throwaway Docker-managed volume
        (ext4 inside the Docker VM, so uid ownership IS enforced, unlike Docker
        Desktop's macOS/Windows file-sharing mounts which map ownership). The volume
        is made non-empty first so Docker does not copy-up the image's /app/db ownership.
        This does not prove behaviour on a native Linux host bind mount.
        """
        vol = f"tda-own-{uuid.uuid4().hex[:8]}"
        _docker("volume", "create", vol)
        try:
            owner_cmd = "touch /h/.keep && chown 2000:2000 /h /h/.keep && chmod 755 /h"
            _docker("run", "--rm", "-u", "0", "-v", f"{vol}:/h", "--entrypoint", "sh", image,
                    "-c", owner_cmd)
            # (a) default uid 1000 vs dir owned by 2000 -> fails fast (non-zero exit), never silently serves
            bad = _docker("run", "--name", cname, "-v", f"{vol}:/app/db", image, check=False,
                          timeout=60)
            assert bad.returncode != 0
            out = bad.stderr + bad.stdout
            assert "DBNotWritableError" in out
            assert f"/app/db/{DB_FILE}" in out
            assert "uid=1000 gid=1000" in out
            assert "owner uid=2000 gid=2000" in out
            assert '--user "$(id -u):$(id -g)"' in out and "APP_UID" in out and "APP_GID" in out
            _rm(cname)
            # (b) --user matching the dir owner works and the DB is owned by that uid
            port = _run_volume(vol, cname, "--user", "2000:2000")
            assert _wait_health(port)[0] == 200
            ls = _docker("run", "--rm", "-v", f"{vol}:/h", "--entrypoint", "ls", image, "-ln", "/h").stdout
            assert re.search(rf"\s2000\s+2000\s+\d+.*{re.escape(DB_FILE)}", ls)
        finally:
            _rm(cname)
            _docker("volume", "rm", "-f", vol, check=False)


def _run_volume(vol: str, name: str, *extra: str) -> int:
    _docker("run", "-d", "--name", name, "-p", "127.0.0.1::8000", "-v", f"{vol}:/app/db",
            *extra, IMAGE)
    return _host_port(name)
