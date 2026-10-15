# Sprint 9 Security Audit Report (security-auditor)

- sprint: 9
- track: default
- review_iteration: 1
- generated_at: 2026-10-15
- author: sprintkit-review board (security-auditor)

Scope: Dockerfile, scripts/*.sh and *.ps1, backend/app/main.py diff, .dockerignore (unchanged, already excludes `.env*`).

## Verified controls
- Image runs as `app:app` (uid 1000), code dirs root-owned and read-only to the app, only /app/db writable (TC-9.35 passed against the real image).
- No secrets in the image: `.env*` excluded by .dockerignore; keys passed at run time with `--env-file`; TC-9.20 passed.
- No shell injection surface: all script variables quoted; no user-controlled input reaches `docker` arguments. Scripts never use `docker rm -v`, volume rm or prune.
- Static mount is read-only StaticFiles on a fixed path under the image; `/api/*` routes registered first and not shadowed (TC-9.28/30). No path traversal beyond Starlette's StaticFiles protections.
- Dependencies installed from lockfiles (`npm ci`, `uv sync --frozen`).

## Findings
- Low (observation, spec-mandated): `-p 8000:8000` publishes the unauthenticated API (trades, chat) on all host interfaces, so anyone on the LAN can reach it. This is the spec'd form (TC-9.2 asserts `0.0.0.0:8000->8000`) and Constitution V / NFR-10 accept no-auth for a local single-user app; binding to 127.0.0.1 would be a spec change. Track as a v1 documentation note, not for this PR.
- Low: base images and `pip install uv` are unpinned (`node:20-slim`, `python:3.12-slim`); Node 20 is past upstream EOL. Spec-mandated tags (FR-9.1). Backlog.
- Low: `ENV LITELLM_LOCAL_MODEL_COST_MAP=True` only stops a startup fetch of a price map; it reduces network exposure. Accepted by user (to be logged as D10).

No Critical, High or Medium findings. No security blockers.
