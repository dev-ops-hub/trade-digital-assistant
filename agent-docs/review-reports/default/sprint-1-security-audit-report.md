---
sprint: 1
track: default
review_iteration: 3
generated_at: 2026-10-14
PR: "#9"
author: security-auditor
---
# Sprint 1 Security Audit Report — PR #9 (Re-review 3: non-root container hardening)

## Verdict: ACCEPT (no blockers)

The uncommitted non-root hardening resolves previous finding 2. No Critical or High findings remain. Two new Low findings (`.dockerignore` scoping, image contents) are open. Constitution v1.0.0 read. No MUST rule is violated. The change is not auth scaffolding (Principle V), and it does not alter the shared validation path or trade atomicity (Principles II and IV).

## Findings — Resolution Status

1. **Medium: Suspicious `httpx2` dev dependency** — **FIXED** (cycle 2): removed from `backend/pyproject.toml` and `backend/uv.lock`. `uv.lock` is unchanged in this cycle. The only `pyproject.toml` change is a pytest `docker` marker.
2. **Medium: Docker container runs as root** — **RESOLVED**. Verified by building and running the image:
   - `docker run --rm <img> id` returned `uid=1000(app) gid=1000(app)`.
   - `USER app:app` is placed after the root-only `uv sync` and `useradd` steps and before CMD.
   - `/app`, `/app/backend` and `.venv` are root:root 755. `touch /app/backend/x` gave "Permission denied". Only `/app/db` is owned by `app`.
   - The app user has shell `/usr/sbin/nologin` and no home directory.
   - CMD is a direct `uvicorn` (PID 1), with no `uv run` wrapper at runtime.
   - No setuid binaries were added. Only the stock Debian ones remain.
   - No app secrets are baked in. The only secret-like environment variable is the public CPython `GPG_KEY` from the base image.
3. **Low: No HEALTHCHECK in Dockerfile** — **LEFT AS-IS**: deferred to Sprint 9 per plan.
4. **Low: Sprint schedule in error message** — **FIXED** (cycle 2).
5. **Low: Sentinel/fake API keys in git history** — **LEFT AS-IS**: pre-existing, clearly fake values. Informational only. gitleaks reports 6 history hits and 8 working-tree hits. The history hits are in `planning/specs/sprint-1.md`. The working-tree hits were not individually enumerated or verified.
6. **Low (new): `.dockerignore` bare-name patterns** — **FIXED** after this audit (not re-audited by the security-auditor): the root `.dockerignore` now uses `**/` patterns plus `.env*` and `backend/db/*.db*`, and `backend/db/` is still included. The devops-engineer proved 9 decoy files (nested `.venv`, `__pycache__`, `.pytest_cache`, `.env*`, `*.db*`, `*.pyc`) are absent from the built image, and `backend/db/*.py` is present. Original finding: `.venv`, `__pycache__`, `*.pyc` and `db/` only match at the context root, but the Dockerfile copies `backend/`. A host `backend/.venv` (34M) and `backend/**/__pycache__` enter the build context and the image (`/app/backend` contains `.pytest_cache` and `__pycache__`). `uv sync --frozen` rebuilt the venv, so the practical risk is bloat and stale or host-specific artifacts. A local `backend/db/*.db` or `.env` would also be copied if present. None exists now. Owner: devops-engineer. Fix: use `**/.venv`, `**/__pycache__`, `**/*.pyc`, `**/.pytest_cache`, `.env*` and `backend/db/*.db`. Keep the root `db/` entry as-is. `backend/db/` is a source package and must not be excluded.
7. **Low (new, open): Dev material in the runtime image** — `backend/tests/`, `.pytest_cache`, pytest (dev group) and `uv`/`pip` are present. The app user cannot modify code or the venv, so the risk is low. Optional Sprint 9 hardening: `uv sync --frozen --no-dev`, and exclude tests from the image. Owner: devops-engineer.

## New code review: `check_db_writable` / `DBNotWritableError`
- Check-only. There is no chmod, chown or fallback path.
- TOCTOU between `os.access` and `sqlite3.connect` is theoretical. The check is advisory and fail-fast, SQLite still fails safely, and the path is operator config (`DB_PATH` / `init_db(path)`), not user input. No security impact.
- Information disclosure: the message includes path, process uid/gid and owner uid/gid. It is raised only from `init_db()`, which is called only from the lifespan startup in `app/main.py`. Nothing in `app/` references `DBNotWritableError`, so it is not reachable via any API response. It appears in startup logs and stderr only, and startup aborts. Acceptable for single-user self-hosted v1. Do not surface it through an HTTP handler.
- Verified live: a volume owned by uid 2000 with the default uid 1000 gave the clear `DBNotWritableError` and a non-zero exit. It did not silently fall back or run as root.

## Tests review
- `subprocess.run` is used with argv lists and no `shell=True`. Container and volume names are generated from `uuid4`. No injection surface.
- Containers and the volume are cleaned up in fixtures and `finally` blocks. Ports bind to 127.0.0.1. The Docker tests skip cleanly when the daemon is unavailable. The permission tests skip as root and restore modes.
- Known limit: native Linux bind-mount ownership is only approximated with a volume (the test file says so).

## Areas Cleared
- Non-root runtime and file ownership (verified live)
- SQL injection: all queries parameterized (unchanged)
- Hardcoded secrets in new code and the Dockerfile: none found
- Path traversal: no user input in file paths
- Shell and command injection in tests and Dockerfile build args: none
- Dependencies: no new dependencies, lockfile unchanged
- Error-message disclosure: startup logs only, not exposed via API

## Not Checked
- trivy, hadolint and semgrep are not installed, so base-image CVE scanning was not done and the Dockerfile was reviewed manually.
- Native Linux host bind-mount behaviour.
- Whether the 8 working-tree gitleaks hits are all fake values.
