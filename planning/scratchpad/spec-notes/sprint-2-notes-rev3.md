Constitution: v1.0.0 read

The checker (check_spec.py with --plan planning/sprint.md --sprint 2, spec on stdin) printed OK on the text below. No files were created or modified. Because I could not save the spec myself, the text below must be pasted into planning/specs/sprint-2.md by the caller.




**Gaps (none block Status ready; each is for the caller to relay):**
1. Sprint 3 spec (sprint-3.md) needs a matching change from Sprint 2. It must call `app.state.market_source.set_tracked(compute_tracked(conn))` right after each committed position-changing trade. It must carry the end-to-end test (sell the last share of an unwatched ticker, buy it at once, expect 400 "price is stale"). Its `TradeTicket` and `PositionsTable` must use `usePriceStreamContext()`, not `usePriceStream` (S3-F12). The Sprint 2 test only proves the half in Sprint 2's reach: after the call, `latest()` has no entry for the ticker. A Sprint 2 test cannot reach the 400 itself, since no trade endpoint exists yet.
2. D14 to D17 and the D11 amendment are agent decisions not yet confirmed by the user. If the user rejects D16 (the `subscribe()` shape), FR-2.53, AC-2.42 and TC-2.61 change. The stream could instead read `latest()` after an awaited first pull, but that would reintroduce the gap.
3. Sprint 1 spec check. Sprint 1 FR-1.33 and section 3 describe `create_app(db_path, static_dir, extra_routers)`, but the Sprint 1 text I read does not state that it sets `app.state.db_path` and `app.state.settings`. The brief says it does, and I wrote Sprint 2 on that basis, with "verify the names in the code" in section 3. Sprint 1 should list those two names if it does not already.
4. Sprint 1 still names the average-cost column `avg_cost_e8`. I used it for all fixtures. Sprint 3 D7 still says `avg_cost_cents`, which Sprint 1 FR-1.31 forbids. That is a Sprint 3 finding, not mine to fix here.

**Decisions**

Each entry is "story or epic ID | title | decided by", followed by the seven sections.

**S2-1 | compute_tracked is the single owner of the tracked set (D14) | agent, assumption, not yet confirmed**

Context
The round 2 audit (S2-F11) noted that nobody owned the tracked set, which is the watchlist plus tickers with an open position. It also noted that a ticker whose position was just closed could stay in the price cache for up to a cycle. An immediate buy of that ticker would then fill at an unwatched, aging price.

Decision
Add `compute_tracked(conn)` in `backend/app/market/tracked.py`. It reads the watchlist and positions tables itself and never uses the market-data interface. The lifespan calls `source.set_tracked(compute_tracked(conn))` every cycle, and the watchlist routes call it after each committed change. Sprint 3 calls it right after a committed trade that changes positions. Requirement FR-2.51.

Example
The learner holds 1 share of ZZZZ, which is not on the watchlist, and sells it. The sell commits and Sprint 3 calls `set_tracked(compute_tracked(conn))`. `latest()` no longer has ZZZZ, so an immediate buy of ZZZZ finds no price and is rejected with 400 "price is stale".

Why
It gives one owner for the set, keeps market-data free of DB knowledge, and removes the one-cycle window where a price could be served for a ticker nobody tracks.

Rejected
(a) The simulator reads positions itself: this mixes DB access into the market-data interface (NFR-2.3). (b) Wait for the next cycle: this leaves the stale-fill window open.

Impact
FR-2.51; AC-2.40; EC-2.38; TC-2.58, TC-2.59; section 8 (Sprint 3 call and end-to-end test).

Dependencies
FR-2.20, FR-2.21 and FR-2.22 (watchlist and position tracking); D12 (`latest()` cache); Sprint 3 trade stories and its stale-price rule (Constitution III).

**S2-1 | App state names and a stub injection seam for the market source (D15) | agent, assumption, not yet confirmed**

Context
S2-F12 found that Sprint 2 text named the injection of a stub source without saying which `app.state` attribute held it. Sprint 1 only sets `db_path` and `settings`.

Decision
The lifespan builds the simulator, or uses an injected stub, and sets it as `app.state.market_source`. It also sets `app.state.sleep`. `create_app` gets an optional keyword-only `market_source=None` argument. The stream and watchlist code read only `app.state.market_source`. Requirement FR-2.52.

Example
A test calls `create_app(tmp_db, tmp_static, market_source=StubSource())` with a stub whose mode is "stub". `GET /api/watchlist` reports `"mode": "stub"` and the stream emits the stub's ticks. No module global is patched.

Why
Tests need a seam that does not patch globals, and `backend/app/main.py` is already in Touches.

Rejected
(a) Patch a module-level factory in tests: fragile and hidden. (b) Put the source on a global singleton: it breaks parallel tests.

Impact
FR-2.52; AC-2.32, AC-2.41; TC-2.42, TC-2.55, TC-2.60; the app wiring paragraph in section 3.

Dependencies
NFR-2.3 and Constitution II (one market-data interface); Sprint 1 `create_app` (FR-1.33); D11 (`live_server` fixture passes `market_source`).

**S2-1 | subscribe() registers when called, and the stream subscribes before it reads latest() (D16) | agent, assumption, not yet confirmed**

Context
S2-F13 found a gap. An async generator registers its queue only on first iteration, so a cycle completing between the snapshot read and the registration could be lost. That would break the previous-price chain of FR-2.6.

Decision
`subscribe()` is a plain method that registers the queue inside the call and returns an async iterator with an idempotent `aclose()`. On connect the stream subscribes, then calls `latest()` once and builds all snapshots from that read. Anything produced after the registration is queued and sent after the snapshot. Requirement FR-2.53.

Example
AAPL is 190.38 at the `latest()` read. A cycle then moves it to 190.57 before the first send. The client gets 190.38 (flat, previous 190.38) and then 190.57 (up, previous 190.38), with no event dropped and none repeated.

Why
Registering first guarantees that every tick after the read is queued. Timestamp filtering drops only ticks not newer than the snapshot.

Rejected
(a) Read `latest()` first and subscribe after: that opens the gap. (b) Keep an async generator and force a first pull: that waits for the next tick and delays the snapshot past the 2 s limit when a cycle is slow.

Impact
FR-2.53; AC-2.42; EC-2.39; TC-2.61; the `subscribe()` contract; NFR-2.17 (release in `aclose()`).

Dependencies
FR-2.6 and FR-2.49 (snapshot and previous-price chain); D12; Sprint 4 (a second source must follow the same contract).

**S2-5 | One PriceStreamProvider shared by every price consumer (D17) | agent, assumption, not yet confirmed**

Context
S3-F12: Sprint 3's `TradeTicket` and `PositionsTable` both need the last-tick map and the price events. If each called `usePriceStream`, the page would open two EventSources and run two silence timers.

Decision
Sprint 2 exports `PriceStreamProvider` and `usePriceStreamContext()`, which returns ticks, connection state, last event and mode. The provider is mounted once in `frontend/src/app/page.tsx`. `usePriceStream` is used only inside the provider. The Sprint 2 table, label and indicator stay prop-driven. Requirements FR-2.54 and FR-2.55.

Example
`WatchlistTable` and Sprint 3's `TradeTicket` read the same context. After a drop, one EventSource reconnects and both show "Reconnecting" and "stale" together.

Why
It guarantees one connection, one state and one set of stale markers on the page.

Rejected
(a) Each consumer calls `usePriceStream`: two connections that can disagree. (b) A module-level singleton: hard to test and to reset between tests.

Impact
FR-2.54, FR-2.55; AC-2.43, AC-2.44; EC-2.40; TC-2.62, TC-2.63; section 3 Frontend; Sprint 3 stories that read prices.

Dependencies
FR-2.41 to FR-2.47 (connection state and silence rule); Sprint 3 (`TradeTicket`, `PositionsTable`); D6, D7, D13.

**S2-5 | e2e backend runs from a temp working directory, with no invented setting (D11 amendment) | agent, assumption, not yet confirmed**

Context
S2-F10: the TC-2.38 backend stop and restart text referred to a Sprint 1 DB-location setting that does not exist. `create_app` uses the relative `db/` and `static` paths.

Decision
`startBackend()` creates a temp directory holding `db/` and a `static` symlink to `frontend/out`. It runs `uv run --project <repo>/backend uvicorn app.main:app --app-dir <repo>/backend --host 127.0.0.1 --port 8000` from that directory with no API keys. It stops the process group with SIGTERM and reuses the same directory on restart.

Example
The test stops the backend and the indicator leaves Connected. `startBackend()` starts again in the same temp directory and finds the same `db/trade-digital-assistant.db`. The indicator returns to Connected with no reload.

Why
It needs no new setting and exercises the real defaults.

Rejected
(a) Add a `DB_PATH` environment variable: it widens Sprint 1 scope and is not needed. (b) Run in `backend/` and use its `db/`: it would touch the developer's real DB.

Impact
TC-2.38; D11; the test-tooling paragraph in section 3.

Dependencies
Sprint 1 `create_app` defaults and FR-1.18 (a missing `db/` makes the app fail); D11 (Playwright is the first thing dropped on overrun).