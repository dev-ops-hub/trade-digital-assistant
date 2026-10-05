Constitution: v1.0.0 read




**Gaps**

No open Q or C; Status is `ready`. The checker printed `OK`. Non-blocking points for the caller:

- The Sprint 3 spec still names `positions(user_id, ticker, quantity, avg_cost)` in its "Stored data" paragraph (its D7). Sprint 3 should be revised to name `avg_cost_e8` (or `avg_cost TEXT` if the ADR picks Decimal). I did not touch it, per the dispatch.
- A9: no sprint yet owns enforcing the $1,000,000.00 price ceiling. It is recorded as an ADR assumption (FR-1.32) and the Sprint 1 spec lists the enforcement under section 8, naming Sprints 2, 3 and 4 as the sprints that accept prices. Those specs need a rule that rejects a price above it, or the ADR needs amending.
- A5 text correction: the exact product 0.3333 x 100.01 is 33.333333, not 33.3333. The user-confirmed result ($33.33) is unchanged.
- S1-F2 is closed: TC-1.28 no longer needs Linux CI. The Linux run is a manual check, user-confirmed 2026-10-04; section 7 and section 10 say so, and CI platform stays out of scope.
- Spec design choices beyond the findings, as D4 and D8 to D10: the start script's concurrent-start exit codes (D4), the `extra_routers` parameter on `create_app` (D8), `pytest-asyncio` in auto mode (D10), and a Linux-only unwritable-`db/` test, TC-1.36, which is skipped on macOS.

**Decisions**

### S1-F1 — Average-cost column and negative-tie rule owned by Sprint 1
- **Decided by:** technical-product-manager (revise mode, round 1)
- **Context:** Sprint 3 needs average cost held to 8 decimals and negative P&L ties rounded away from zero. Sprint 1 fixed `positions.avg_cost_cents INTEGER`, which cannot hold 8 dp, and Sprint 3 does not touch `backend/app/db/**`.
- **Decision:** Sprint 1 replaces `avg_cost_cents` with `avg_cost_e8 INTEGER NOT NULL` (dollars x 10^8) under integer cents, or `avg_cost TEXT NOT NULL` with 8 dp under Decimal. The ADR states the 8-dp average-cost representation and the away-from-zero rule for negative ties (FR-1.2, FR-1.31, FR-1.32). D5 now says Sprint 1 owns all four table schemas.
- **Example:** 1 share at $100.00 then 2 at $100.01 gives (100.00 + 200.02) / 3 = 100.00666667, stored as 10000666667. A ceiling-priced average of $1,000,000.00 is 10^14 and fits int64. A P&L of -0.005 shows -0.01.
- **Why:** A scaled integer keeps exact 8 dp with no float and no change to the "integer cents" money choice. The weighted-average numerator reaches about 2 x 10^24, so it is computed in Python integers, never in SQL.
- **Rejected:** Keep `avg_cost_cents` and round the average to the cent (breaks Sprint 3 A7 and the EC-3.18 P&L of $2.98). A REAL column (violates Principle IV). Let Sprint 3 alter the schema (two sprints would edit one schema).
- **Impact:** FR-1.2, FR-1.31, FR-1.32, AC-1.28, AC-1.29, TC-1.2, TC-1.3, TC-1.5, TC-1.35, EC-1.21, EC-1.22. The Sprint 3 spec must change its stored-data paragraph to `avg_cost_e8`.
- **Dependencies:** The ADR (US-30) decides integer cents or Decimal. If it picks Decimal, the column becomes `avg_cost TEXT`.

### S1-F4 — JSON 404 catch-all registered after all routers
- **Decided by:** technical-product-manager (revise mode, round 1)
- **Context:** A catch-all `/api/{path:path}` registered early would shadow the Sprint 2 and 3 routers.
- **Decision:** `create_app` registers health, then every router (including a new `extra_routers` parameter), then the catch-all, then the static mount (FR-1.33, D8). TC-1.37 proves a later-registered route is served.
- **Example:** A test router with `GET /api/probe` returns 200 `{"ok": true}`, while `/api/nope` still returns 404 `{"error": "not found"}`.
- **Why:** Starlette matches routes in registration order. The parameter makes the ordering testable without a Sprint 2 router.
- **Rejected:** A 404 exception handler for `/api` paths (a wrong-method request on a real route could become 404 instead of 405). Registering the catch-all in `main.py` after calls by later sprints (the order would depend on edits that do not exist yet).
- **Impact:** FR-1.33, AC-1.30, EC-1.23, TC-1.37; section 3 `main.py`.
- **Dependencies:** Sprints 2 and 3 must add `include_router` above the `# --- api fallback ---` marker.

### S1-F6 — Concurrent-start exit codes
- **Decided by:** technical-product-manager (revise mode, round 1)
- **Context:** TC-1.30, D4 and FR-1.13 disagreed when the losing start hit a port conflict (the other start's container holds port 8000) rather than a container-name conflict.
- **Decision:** Exit 0 with "already running" when a container named `trade-digital-assistant` is `created` or `running`, whether the loser sees a name conflict or the bound port. Exit 1 only when another process holds port 8000 (FR-1.11, FR-1.13, D4, TC-1.30, TC-1.11). Start removes only `exited` containers.
- **Example:** Two `start.sh` run together. The loser finds port 8000 bound by the winner's container, waits up to 15 s for it to run, prints "already running" and exits 0. With `python3 -m http.server 8000` running instead, start exits 1 with "port 8000 is already in use".
- **Why:** Each outcome has one exit code, and the winner's container is not mistaken for a foreign process.
- **Rejected:** Exit 1 for any port conflict (breaks idempotent start). Remove any container of that name (could delete the winner's starting container).
- **Impact:** FR-1.11, FR-1.13, AC-1.9, AC-1.10, EC-1.9, EC-1.24, TC-1.30, TC-1.11; section 3 start steps.
- **Dependencies:** None.

### S1-F5 — Test dependencies in pyproject.toml
- **Decided by:** technical-product-manager (revise mode, round 1)
- **Context:** `TestClient` needs `httpx`, and Sprint 2 concurrency tests need an async test plugin.
- **Decision:** A `dev` dependency group lists `pytest`, `httpx` and `pytest-asyncio`, with `asyncio_mode = "auto"` (FR-1.34, D10). TC-1.38 checks the file and runs one async test.
- **Example:** `async def test_async_health` calls `/api/health` through `httpx.AsyncClient` and gets 200.
- **Why:** Sprint 2 and later sprints do not need to change dependencies, and auto mode needs no per-test marker.
- **Rejected:** Leave it to Sprint 2 (it does not touch `backend/pyproject.toml` or `backend/uv.lock`). Use `anyio` as the plugin (a second async idiom next to `pytest-asyncio`).
- **Impact:** FR-1.34, AC-1.31, TC-1.38; `backend/pyproject.toml`, `backend/uv.lock`.
- **Dependencies:** The builder runs `uv lock` once after editing the file.