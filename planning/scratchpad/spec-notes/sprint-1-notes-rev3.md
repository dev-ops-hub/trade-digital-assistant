Constitution: v1.0.0 read




Checker: `check_spec.py - --plan planning/sprint.md --sprint 1` returned OK on the revised text. No files were created or modified.

Findings fixed:
- S1-F7: new FR-1.35 (`app.state.db_path` and `app.state.settings` set in `create_app`; `connect()` keeps the sqlite3 default 5 s timeout, so busy_timeout reads 5000; optional keyword-only extension contract, Sprint 2 adds `market_source=None`). Added AC-1.32 and TC-1.39. TC-1.24 now asserts `app.state.db_path == tmp_db` and that `app.state.settings` is a `Settings`. Section 3 `create_app` bullets and the lifespan line were updated, since settings are now loaded in `create_app`, not in the lifespan.
- S1-F8: TC-1.8 now greps `docker run` lines only (exactly one line, containing `-p 127.0.0.1:8000:8000`), with four separate negative greps for `-P`, `--publish-all`, `-p 8000:8000` and `0.0.0.0`. Start step 5 now says the `docker run` command and its `-p` option are on one line and `docker run` appears nowhere else in the script, comments included.
- S1-F9: start step 4 says what happens if the waited-for container exits (fall through to stale removal and normal start). New FR-1.36, AC-1.33, EC-1.25 and TC-1.30(d). TC-1.30(b) now says the hand-run container HAS a DB mount, so it keeps running.
- S1-F10: quantity is `INTEGER NOT NULL` in units of 10^-4 shares under integer cents (TEXT under Decimal) in `positions` and `trades`. D1 and TC-1.5 were updated. The frontend page is now `frontend/src/app/page.tsx`.
- S1-F11: A9 now says Sprint 4 must enforce the ceiling and Sprints 2 and 3 note it as not reachable. FR-1.32, AC-1.29, TC-1.3 and the section 8 bullet carry the same wording, and the ADR must state it.

Beyond the literal findings, I added new IDs where a requirement needed a test (FR-1.36, AC-1.32, AC-1.33, EC-1.25, TC-1.39, D11, D12). Edits to existing rows were limited to FR-1.32, AC-1.29, TC-1.3, TC-1.5, TC-1.8, TC-1.24, TC-1.30, A9, D1 and the section 7 and 8 rows. No existing ID was removed or renumbered.

Gaps: none. No open Q or C.

Decisions

## S1-US23 | S1-US23 | technical-product-manager | 2026-10-04
Title: Fixed app.state names and 5 s database busy timeout
Decided by: agent, assumption, not yet confirmed

Context
The auditor noted that later sprints need stable names for the database path and the settings on the app object. It also noted that the sprint was silent on how long a database call waits when the file is locked.

Decision
`create_app` sets `app.state.db_path` and `app.state.settings` (loaded once per call) before returning. `connect()` keeps the sqlite3 default 5 s busy timeout and sets nothing else. Later sprints may add only optional keyword-only arguments to `create_app` (Sprint 2 adds `market_source=None`) and must not change the existing three parameters.

Example
Sprint 2 builds `create_app(tmp_db, tmp_static, market_source=fake)`. Its tests read `app.state.db_path == tmp_db`. A concurrent write that waits 3 s for a lock succeeds instead of failing, because the timeout is 5000 ms.

Why
Fixed names stop each sprint inventing its own attribute. Keeping the library default avoids two sprints choosing different timeouts.

Rejected
Setting a longer custom timeout: nothing in the PRD asks for it. Loading settings in the lifespan: the attribute would not exist before the app starts, which makes tests harder to write.

Impact
FR-1.35, AC-1.32, TC-1.24, TC-1.39, D11. Sprints 2 and later read `app.state`.

Dependencies
FR-1.33 (`extra_routers`, same function); Sprint 2 `create_app` extension; Constitution V (atomic trades rely on the busy timeout).

## S1-US23 | S1-US23 | technical-product-manager | 2026-10-04
Title: A waiting start whose container exits falls through to a normal start
Decided by: agent, assumption, not yet confirmed

Context
When one start finds port 8000 held by another start's container, it waits up to 15 s. The spec did not say what happens if that container exits during the wait, for example on a database error.

Decision
The waiting start stops waiting, removes the exited container (the stale-container step) and runs the normal start. It exits 0 once its own container runs. It does not print "already running".

Example
Start A creates a container with no database mount and it exits after 3 s. Start B, waiting since second 1, sees the exit at second 3, removes it, runs `docker run` with the `db/` mount and exits 0. Health returns 200 at second 8.

Why
Otherwise B would either wait out the full 15 s on a dead container or exit 1 for a port that is now free. This keeps start idempotent and gives each case one exit code.

Rejected
Exit 1 with a message: the port is free and a retry would work, so failing is unhelpful. Keep waiting 15 s: it hides a dead container.

Impact
FR-1.36, AC-1.33, EC-1.25, TC-1.30(d), D12. TC-1.30(b) hand-run container now has a DB mount.

Dependencies
D4 (start exit codes), FR-1.11, FR-1.13.

## S1-US30 | S1-US30 | technical-product-manager | 2026-10-04
Title: Price ceiling is enforced by Sprint 4 only
Decided by: agent, assumption, not yet confirmed

Context
The $1,000,000.00 per-share price ceiling is an ADR assumption, not a PRD rule. The earlier wording required Sprints 2, 3 and 4 to reject a price above it, but Sprints 2 and 3 get prices only from the simulator.

Decision
Sprint 4 (real prices) must enforce the ceiling or amend the ADR first. Sprints 2 and 3 only note it as not reachable. The ADR states this and Sprint 1 enforces nothing.

Example
The simulator in Sprint 2 never produces a price near $1,000,000.00, so Sprint 2 needs no check. In Sprint 4 a provider returns $2,500,000.00 for a ticker and the app must reject that price instead of overflowing the 10^14 average-cost maximum.

Why
It puts the check where a price can actually exceed the ceiling and avoids dead code in earlier sprints.

Rejected
Enforcing in every price-handling sprint: adds untestable code in Sprints 2 and 3. Dropping the ceiling: the fit argument for 64-bit storage depends on it.

Impact
A9, FR-1.32, AC-1.29, TC-1.3, section 8. Sprint 4 spec must add the enforcement.

Dependencies
A4 (ceiling value); ADR 0001; Sprint 4 real-data intake.