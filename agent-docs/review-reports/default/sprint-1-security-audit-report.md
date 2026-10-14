---
sprint: 1
track: default
review_iteration: 4
generated_at: 2026-10-14
PR: "#9"
author: security-auditor
---
# Sprint 1 Security Audit Report — PR #9 (Re-review 4: commit 7aace5e re-audit)

## Verdict: ACCEPT (no blockers)

Commit 7aace5e was re-audited independently. Finding 6 (`.dockerignore`) is verified FIXED by the security-auditor with its own decoy build. The non-root image result was re-confirmed. No Critical, High or Medium findings remain. Two Low items (3 and 7) are open and deferred to Sprint 9. Constitution v1.0.0 read. No MUST rule is violated. The change is not auth scaffolding (Principle V), and it does not alter the shared validation path or trade atomicity (Principles II and IV).

## Findings — Resolution Status

1. **Medium: Suspicious `httpx2` dev dependency** — **FIXED** (cycle 2): removed from `backend/pyproject.toml` and `backend/uv.lock`. The only `pyproject.toml` change in 7aace5e is a pytest `docker` marker.
2. **Medium: Docker container runs as root** — **RESOLVED**. Verified earlier by building and running the image (`uid=1000(app)`, root-owned code, only `/app/db` writable, nologin shell, direct `uvicorn` CMD, no setuid additions, no baked app secrets). Re-confirmed in iteration 4: a fresh build runs as `uid=1000(app) gid=1000(app) groups=1000(app)`.
3. **Low: No HEALTHCHECK in Dockerfile** — **LEFT AS-IS**: deferred to Sprint 9 per plan.
4. **Low: Sprint schedule in error message** — **FIXED** (cycle 2).
5. **Low: Sentinel/fake API keys in git history** — **LEFT AS-IS**: informational. The 6 history hits are in `planning/specs/sprint-1.md`. The 8 working-tree hits are now enumerated: all are `generic-api-key` hits in gitignored Next.js build artifacts under `frontend/.next/` (`cache/.previewinfo` x2, `cache/.rscinfo`, `prerender-manifest.json` x2, `server/server-reference-manifest.json`, `server/preview-props.json` x2). They are auto-generated local preview/server-action keys, not credentials. They are untracked and excluded from the Docker context by `**/.next`. No action is needed.
6. **Low: `.dockerignore` bare-name patterns** — **FIXED**, independently verified by the security-auditor in iteration 4. `.dockerignore` now uses `**/node_modules`, `**/.next`, `**/.venv`, `**/__pycache__`, `**/*.pyc`, `**/.pytest_cache`, `.env*`, `**/.env*`, root `db/`, and `backend/db/*.db`, `*.db-wal`, `*.db-shm`. It has no `**/db`. Proof: 14 decoys were created, the image was built, and the image was inspected with `docker run --rm --entrypoint sh`.
   - Excluded from the image, as required:
     - `backend/.venv/*`
     - `backend/app/__pycache__/*.pyc`
     - `backend/tests/__pycache__/*.pyc`
     - `backend/app/nested/*.pyc`
     - `backend/app/sub/.venv/*`
     - `backend/.pytest_cache/*`
     - `backend/.env`, `backend/.env.local`, `.env.decoy`
     - `backend/db/*.db`, `*.db-wal`, `*.db-shm`
     - `frontend/node_modules/*`
   - Kept in the image, as required: `backend/db/` source package (`__init__.py`, `connection.py`, `schema.py`, `seed.py`, plus a decoy `DECOY_keep.py`).
   - Control decoy `backend/db/DECOY.sqlite3` is copied (the patterns only cover `.db*`). This is informational only, because the app uses `.db` only.
   - Decoys, containers and the probe image were removed afterwards, and the working tree is clean.
7. **Low (open): Dev material in the runtime image** — **UNCHANGED**. `backend/tests/` and pytest (dev group) are present in the image, and `uv sync --frozen` still runs without `--no-dev`. The app user cannot modify code or the venv, so the risk is low. Optional Sprint 9 hardening: `uv sync --frozen --no-dev` and exclude tests from the image. Owner: devops-engineer.

## New code review: `check_db_writable` / `DBNotWritableError` (unchanged from iteration 3, not re-run)
- Check-only. There is no chmod, chown or fallback path.
- The TOCTOU between `os.access` and `sqlite3.connect` is theoretical and advisory. The path is operator config, not user input, and SQLite still fails safely.
- Information disclosure: the message includes path and uid/gid. It is raised only from `init_db()` at lifespan startup and goes to logs/stderr only. It is not reachable via any API response. Do not surface it through an HTTP handler.
- Verified live in iteration 3: a volume owned by uid 2000 with the default uid 1000 produced the clear error and a non-zero exit, with no silent fallback.

## Tests review (iteration 3 result, not re-run in iteration 4)
- `subprocess.run` uses argv lists with no `shell=True`. Container and volume names come from `uuid4`.
- Cleanup is done in fixtures and `finally` blocks. Ports bind to 127.0.0.1. Docker tests skip when the daemon is unavailable.

## Areas Cleared
- Non-root runtime and file ownership
- Docker build context hygiene (`.dockerignore`, verified with decoys)
- SQL injection: all queries parameterized
- Hardcoded secrets in new code and the Dockerfile: none found
- Working-tree gitleaks hits: all 8 are gitignored Next.js build artifacts, not credentials
- Path traversal, shell and command injection: none found
- Dependencies: no new dependencies, lockfile unchanged
- Error-message disclosure: startup logs only

## Not Checked
- trivy, hadolint and semgrep are not installed, so base-image CVE scanning was not done and the Dockerfile was reviewed manually.
- Native Linux host bind-mount behaviour.
- pytest suites, the DB-permission failure path and the root-owned `/app` write test were not re-run in iteration 4. They rely on the iteration 3 results.
- gitleaks history hits (6) were not re-enumerated in iteration 4.
