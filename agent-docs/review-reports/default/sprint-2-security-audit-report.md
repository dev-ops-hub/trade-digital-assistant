# Sprint 2 — Security Audit Report

**sprint:** 2  **track:** default  **review_iteration:** 1  **generated_at:** 2026-10-14  **author:** security-auditor (Sprint Review Board, via sprintkit-review)

## Scope

PR #12, limited to `backend/market_data/simulator/**`, `backend/stream/**`, `backend/market_data/factory.py`, `backend/app/main.py`, and the dev-only dependency addition in `backend/pyproject.toml`/`uv.lock`. No-auth/no-session/no-multi-tenancy on `GET /api/stream/prices` is the project's accepted v1 architecture (constitution Principle V) and is not flagged.

## Findings

| # | Severity | Status | Finding |
|---|---|---|---|
| 1 | Medium | Confirmed | `_current_watchlist_tickers()` in `backend/stream/routes.py` opens and closes a brand-new SQLite connection on every ~500ms tick, for every open SSE connection, forever. No leak (closed in `finally`), but combined with the simulator's own writer touching the same file every 500ms, this is a real resource-exhaustion/reliability risk (`sqlite3.OperationalError: database is locked`) if more than a handful of concurrent streams are opened — no cap, no connection reuse, no retry/backoff. |
| 2 | Low | Observation | No rate limit or connection cap on `GET /api/stream/prices`. Not an auth gap (out of scope) but an availability concern: amplifies Finding 1. Severity kept Low given the single-user, self-hosted deployment model. |
| 3 | Low/Informational | Confirmed | New dev-only dependencies `httpx2`, `pytest-asyncio` (plus `respx`/`pytest-httpx2`, later removed as unused in commit `efee0a0`) are legitimate, non-typosquatted packages, dev-only (not shipped in the production image). No known-vulnerable pins found via package-registry metadata; a live CVE-database check (pip-audit/osv.dev) could not be completed in this sandbox — treat as "not fully checked," not "clean." |
| 4 | — | Confirmed clean | No secrets, hardcoded credentials, or sensitive data anywhere in the changed files. `MASSIVE_API_KEY` is read via `os.environ.get` and never logged/echoed. |
| 5 | — | Confirmed non-issue | `random` (not `secrets`) is used for GBM shocks/jump probability — correct, since none of this randomness is security-sensitive (simulated price data only). |
| 6 | Low | Probable | Neither `_event_stream` nor `_current_watchlist_tickers` wraps the DB read in try/except. A transient DB error (e.g. triggered by Finding 1's contention) would propagate out of the async generator; Starlette's `StreamingResponse` catches it and terminates only that one connection, not the process — so no process-crash risk, but it is a silent, unlogged failure for that one client. |

## Not checked

No dependency scanner (pip-audit/safety/grype/trivy) was available in this sandbox; a direct query to `api.osv.dev` failed due to a local proxy/CA restriction. Load-testing the SQLite contention scenario in Finding 1 was not performed; the assessment is based on code-path reasoning.

## Verdict: No Critical/High findings. Accept with one Medium (non-blocking) recommendation.

Finding 1 (Medium) is worth fixing in a near-term sprint (reuse a pooled/long-lived read connection, or cap concurrent SSE connections) but does not block Sprint 2's acceptance — it is a scalability/reliability concern under load this single-user app is unlikely to hit in practice, not a vulnerability with a realistic exploit path given the project's accepted no-auth, self-hosted threat model.
