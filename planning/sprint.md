# Trade Digital Assistant — Sprint Plan

**Sprint cadence:** 2.5 days per sprint
**Team:** Solo developer with heavy AI coding assistance (Claude Code), no fixed external deadline
**Total sprints:** 10
**Timeline:** ~2-3 weeks target budget (8-12 sprints, user-confirmed). Critical path is 8 sprints (~20 days / ~3 weeks); serial total is 10 sprints (~25 days) — the 2-sprint gap is the parallelism this plan offers. Mild timeline tension flagged: the critical path alone fits the stated budget, but the full serial sum runs slightly over "2-3 weeks" if no parallel execution occurs.
**v1 Scope:** Everything in `agent-docs/idea.md` / `planning/product-req-document(PRD).md` as audited and approved — market data (simulator + Massive), portfolio/trading engine, trading terminal frontend UI, AI chat assistant with autonomous execution, Docker packaging, full test strategy. Nothing deferred beyond the PRD's existing Out of Scope (v2) table: multi-tenancy/auth, hosted multi-user deployment, limit orders, short selling, cloud IaC, analytics/instrumentation.

**Parallelism note:** After Sprint 2 the plan can fan out to Sprints 3 and 4, and after both are done to Sprints 5 and 7 (frontend and backend chat, file-disjoint). Sprints 3 and 4 each add one include line to `app/main.py` (user-approved 2026-10-10), so their `**Touches:**` intersect and the scheduler runs them one after the other (it never co-schedules sprints whose Touches intersect); Sprint 7 adds its own line but only after Sprints 3 and 4 are done. Every sprint declares `**Touches:**`; the other concurrently-schedulable sprints are file-disjoint.

---

## Sprint 1 — Project Skeleton & Shared Contracts (Days 1–2.5) [DONE]

**Goal:** Establish the shared contracts every later sprint builds on — backend/frontend project skeletons, DB schema with lazy-init/seed, the market-data interface contract, and a minimal Docker skeleton — with nothing user-facing yet.

**Dependencies:** none
**Touches:** `backend/**`, `frontend/**`, `Dockerfile`, `db/**`
**Touches note:** `frontend/**` is the skeleton only.
**Spec:** `planning/specs/sprint-1.md` (approved — product-auditor PASS, round 2, 2026-10-09)

### US-34 — Backend Project Skeleton (FastAPI/uv) [2 SP]

*Epic: EP-1. Foundational infrastructure story (underlies EP-1 through EP-5; filed under EP-1, the first epic it feeds, per user decision 2026-10-14). As a developer continuing this build, I want a FastAPI backend scaffolded as a `uv` project so Sprint 2+ can add real routes into a structure that already matches the architecture decisions.*

**Story Points:** 2

**Acceptance criteria**
- [x] `uv sync` installs dependencies from a committed lockfile, no manual pip/venv
- [x] `GET /api/health` returns a success status, the only live route this sprint
- [x] `backend/` has its own `pyproject.toml` and a `db/` subpackage reserved for schema/seed logic
- [x] No trade/watchlist/portfolio/chat route logic exists yet beyond `/api/health`

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-1.1 | Backend project MUST be managed with `uv` (lockfile + `pyproject.toml`) | ADR-005 |
| FR-1.2 | `GET /api/health` MUST exist and return success while the process is up | PRD FR-33 |
| FR-1.3 | FastAPI app MUST serve all `/api/*` routes from one process on port 8000 | ADR-004 |

**Story dependencies:** none

### US-35 — SQLite Schema, Lazy Init, and Seed Data [3 SP]

*Epic: EP-1. Foundational infrastructure story (filed under EP-1 per user decision 2026-10-14). As a developer continuing this build, I want the SQLite schema, lazy initialization, and seed data to exist exactly as the PRD specifies, so Sprint 3 can read/write real portfolio data.*

**Story Points:** 3

**Acceptance criteria**
- [x] Missing DB file/tables → backend lazily creates all 6 tables (`users_profile`, `watchlist`, `positions`, `trades`, `portfolio_snapshots`, `chat_messages`) with no migration step
- [x] Fresh schema seeds exactly one `users_profile` row (`cash_balance=10000.0`) and ten watchlist entries (AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX)
- [x] Table shapes match PRD §7 exactly: `UNIQUE(user_id, ticker)` on `watchlist`/`positions`; REAL types for fractional shares; `chat_messages.actions` nullable TEXT
- [x] Restart with existing data does not re-seed or overwrite (EC-16)
- [x] DB file empty (0 bytes) is treated as missing and triggers lazy-init
- [x] Near-simultaneous first-requests do not create duplicate seed rows (idempotent/guarded init)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-1.4 | Lazy schema creation + default seed data on missing file/tables, no migration step | PRD FR-31 |
| FR-1.5 | Schema MUST include all six PRD §7 tables, each with hardcoded `user_id="default"` | PRD §7; NFR-10 |
| FR-1.6 | Lazy-init MUST NOT re-seed/overwrite existing data on repeated startup | PRD FR-31; EC-16 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-1.2 | This sprint establishes the durability foundation (bind-mounted file structure) only — the full cross-restart guarantee is tested end-to-end in Sprint 10 (US-33) | PRD NFR-5 (foundation only) |

**Story dependencies:** US-34

### US-36 — Market-Data Abstraction Interface (Contract Only) [2 SP]

*Epic: EP-1. Foundational infrastructure story (filed under EP-1 per user decision 2026-10-14). As a developer continuing this build, I want the market-data interface defined, so Sprint 2's simulator and Sprint 4's Massive client are written against one stable shape instead of each inventing its own.*

**Story Points:** 2

**Acceptance criteria**
- [x] Interface specifies backend selection: `MASSIVE_API_KEY` non-empty → Massive; unset/empty → simulator
- [x] Interface specifies the per-ticker data shape: ticker, price, previous price, timestamp, change direction
- [x] Shared price-cache contract defined: one in-memory cache keyed by ticker, one writer, any-number-of-readers
- [x] No GBM math, correlated-move logic, or Massive REST polling implemented — contract only
- [x] Interface accepts arbitrary ticker strings, not hard-coded to the default ten

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-1.7 | One market-data abstraction, two interchangeable implementations, selected by `MASSIVE_API_KEY` | PRD FR-1 |
| FR-1.8 | Interface specifies a single shared in-memory price cache (latest/previous price, timestamp per ticker) | PRD FR-5b |
| FR-1.9 | Both implementations MUST conform to the same interface — no downstream code change on swap | ADR-007 |

**Story dependencies:** US-34

### US-37 — Minimal Docker Skeleton [2 SP]

*Epic: EP-1. Foundational infrastructure story (filed under EP-1 per user decision 2026-10-14). As a developer continuing this build, I want a minimal Dockerfile and bind-mount convention established now, so Sprints 2-8 build inside the same container shape before Sprint 9's full packaging.*

**Story Points:** 2

**Acceptance criteria**
- [x] `docker build`/`docker run` boots the backend skeleton on port 8000
- [x] Bind mount `./db:/app/db` — US-35's lazy-init file appears at the bind-mounted path, not inside the image layer
- [x] Exactly one process serves port 8000, no separate frontend container
- [x] No multi-stage Node build step yet — single-stage Python-only is acceptable here (full multi-stage lands in Sprint 9)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-1.10 | Docker skeleton MUST bind-mount `db/` to `/app/db`, not a named volume | PRD FR-30 |
| FR-1.11 | Skeleton MUST run as a single container, single port, no compose-based scale-out | ADR-004 |

**Story dependencies:** US-34, US-35

### US-38 — Frontend Project Skeleton (Next.js Static Export) [2 SP]

*Epic: EP-1. Foundational infrastructure story (filed under EP-1 per user decision 2026-10-14). As a developer continuing this build, I want the Next.js frontend scaffolded with `output: 'export'` and no components yet, so Sprint 5+ can add real UI into a structure matching ADR-002, and Sprint 9's Docker build can later bake in a frontend build stage.*

**Story Points:** 2

**Acceptance criteria**
- [x] Next.js app scaffolded with `output: 'export'` config, builds a static-export artifact
- [x] No watchlist, chart, trade-bar, or chat UI components exist yet — scaffolding only
- [x] Build output is a static artifact with no Next.js server/SSR/ISR runtime dependency

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-1.12 | Frontend MUST be a Next.js app configured for static export (`output: 'export'`), no SSR/ISR | ADR-002 |
| FR-1.13 | This sprint scaffolds project structure/build config only — no feature components | New (scoped by this sprint; anchored to ADR-002, no PRD FR number exists) |

**Story dependencies:** none (parallel to US-34 through US-37; added per user decision 2026-10-09)

---

## Sprint 2 — Market Simulator & SSE Streaming (Days 2.5–5) [DONE]

**Goal:** Implement the GBM price simulator, the shared in-memory price cache, and the SSE streaming endpoint — the first live, observable behavior in the system.

**Dependencies:** Sprint 1
**Touches:** `backend/market_data/simulator/**`, `backend/stream/**`, `backend/market_data/cache.py`, `backend/market_data/factory.py`, `app/main.py`
**Touches note:** `factory.py`: no-key branch only. `app/main.py`: lifespan edit.
**Spec:** `planning/specs/sprint-2.md` (written in Step 10)

### US-1 — Live Watchlist Price Updates

*Epic: EP-1. As a trader, I want watchlist prices to update live every ~500ms so the app feels like a real trading terminal.*

**Story Points:** 5

**Acceptance criteria**
- [x] Simulator generates and holds an initial price for each of the ten default tickers on startup
- [x] Each ticker's GBM step uses its own drift/volatility parameters
- [x] Correlated moves applied via sector grouping (resolved 2026-10-09): tech group (AAPL, GOOGL, MSFT, AMZN, META, NVDA) biased to move together; finance group (JPM, V) biased together; auto (TSLA) and media (NFLX) are singleton groups
- [x] Occasional 2-5% event jumps occur and are distinguishable from normal GBM noise
- [x] Price cache updates at ~500ms intervals (qualitative tolerance, no numeric band specified)
- [x] GBM never produces a non-positive price (implementation must floor/clamp; no PRD-specified exact rule)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-2.1 | Simulator mode generates prices via GBM with per-ticker drift/volatility and 2-5% event jumps | PRD FR-2 |
| FR-2.2 | Correlated moves via simple sector grouping (tech/finance/auto/media as above) | PRD FR-2; user decision 2026-10-09 |
| FR-2.3 | Price cache updates at ~500ms intervals per tracked ticker | PRD FR-2 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-2.1 | Price generation/cache updates occur at ~500ms cadence | PRD NFR-1 |

**Story dependencies:** Sprint 1 (US-35 seed data, US-36 interface contract)

### US-2 — Simulator Runs Out of the Box

*Epic: EP-1. As a trader, I want the app to run with realistic simulated data out of the box, no API key required, so I can start practicing immediately.*

**Story Points:** 1

**Acceptance criteria**
- [x] `MASSIVE_API_KEY` unset or empty string → simulator mode selected, no external API call attempted
- [x] Seed prices exist for all ten default tickers with no manual migration step
- [x] Mode selection happens once at startup, not re-evaluated per request

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-2.4 | Simulator selected by default when `MASSIVE_API_KEY` unset/empty | PRD FR-1 |
| FR-2.5 | Lazy schema/seed produces a usable out-of-the-box watchlist with no manual setup | PRD FR-31 |

**Story dependencies:** Sprint 1 (US-35, US-36)

### US-5 — SSE Price Stream Backend

*Epic: EP-1. As a trader, I want a continuously-updating backend stream of live prices, so the connection-status indicator (Sprint 5) can reflect whether the stream is up.*

**Story Points:** 3

**Acceptance criteria**
- [x] `GET /api/stream/prices` pushes ticker/price/previous-price/timestamp/change-direction for every tracked ticker via native `EventSource`
- [x] One shared cache serves multiple simultaneous clients — simulator computes once per cycle regardless of client count
- [x] Pushes occur at ~500ms cadence
- [x] Long-lived connection stays open (server doesn't unilaterally close it) so native `EventSource` reconnection is meaningful
- [x] Scope for Sprint 2: watchlist tickers only (position-held-but-removed-from-watchlist tickers, EC-11, revisited once EP-2/Sprint 3 lands)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-2.6 | `GET /api/stream/prices` SSE endpoint pushing the 5-field payload per ticker | PRD FR-4 |
| FR-2.7 | SSE reads from the single shared cache, serving all clients from one cache | PRD FR-5b |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-2.3 | SSE pushes at ~500ms cadence | PRD NFR-1 |
| NFR-2.4 | Design relies on native `EventSource` reconnection, no custom client reconnect logic | PRD NFR-7 |

**Story dependencies:** Sprint 1 (US-36); same-sprint sequencing after US-1 (cache writer must exist before stream reads it)

---

## Sprint 3 — Portfolio & Trading Engine (Days 5–7.5) [DONE]

**Goal:** Implement the trade-execution/validation engine and portfolio endpoints — the single shared validation path (Constitution Principle II) that Sprint 7's AI chat will later reuse, not duplicate.

**Dependencies:** Sprint 2
**Touches:** `backend/portfolio/**`, `backend/trading/**`, `app/main.py`
**Touches note:** `app/main.py`: one `app.include_router(portfolio_router)` line plus its import line (wording corrected after Sprint 3 review), user-approved 2026-10-09 as the only exception to Sprint 2's main.py ownership.
**Spec:** `planning/specs/sprint-3.md` (written in Step 10)

### US-6 — Buy/Sell Market Orders

*Epic: EP-2. As a trader, I want to buy or sell shares instantly at the current market price so I can practice without friction.*

**Story Points:** 5

**Acceptance criteria**
- [x] `POST /api/portfolio/trade` fills instantly at the ticker's current cached price, no fees, no confirmation
- [x] Buy with exactly enough cash succeeds, resulting cash_balance = 0.0 (EC-2)
- [x] Fractional-share quantities accepted (EC-4)
- [x] `GET /api/portfolio` returns current positions, cash balance, total portfolio value, and unrealized P&L per position (`(current_price - avg_cost) * quantity`)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-3.1 | Market orders only, instant fill at cached price, no fees/confirmation | PRD FR-6 |
| FR-3.1b | `GET /api/portfolio` returns positions, cash balance, total value, unrealized P&L per position (added — flagged by Coverage check as an unassigned PRD FR, 2026-10-09) | PRD FR-12 |

**Story dependencies:** Sprint 2

### US-7 — Average Cost Recalculation

*Epic: EP-2. As a trader, I want my average cost basis to update correctly on each buy so my unrealized P&L is accurate.*

**Story Points:** 3

**Acceptance criteria**
- [x] Buy into existing position: `avg_cost = (old_avg*old_qty + fill*buy_qty)/(old_qty+buy_qty)` exactly
- [x] Buy with no existing position sets `avg_cost` to fill price directly
- [x] Sell leaves remaining position's `avg_cost` bit-for-bit unchanged

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-3.2 | Weighted-average `avg_cost` recalculation on buy | PRD FR-8 |
| FR-3.3 | `avg_cost` unchanged on sell | PRD FR-9 |

**Story dependencies:** US-6 (same sprint)

### US-8 — No Short Selling / No Overspend (Shared Validation Path)

*Epic: EP-2. As a trader, I want to be blocked from selling more than I own or buying with insufficient cash so my simulated portfolio behaves realistically. **This story builds Constitution Principle II's load-bearing shared validation function — Sprint 7 reuses it, never duplicates it.***

**Story Points:** 7

**Acceptance criteria**
- [x] Sell qty > held qty → 400 `{"error": ...}`, identical for trade-bar and (future) LLM-issued trades
- [x] Sell qty == held qty succeeds, position deleted (not zeroed) at qty=0, next buy is a fresh INSERT (FR-10, EC-1, EC-5)
- [x] Validation failure (insufficient cash, over-sell, unknown ticker) → 400 `{"error": ...}`, no partial state change
- [x] **No-short-sell/no-overspend logic built as one reusable function/module, invoked identically by the manual endpoint and any future AI-initiated trade path — not duplicated per caller**
- [x] Each trade commits as a single atomic DB transaction (cash, position, trade-history, snapshot together) — no partial trade ever observable
- [x] `execute_trade` reports a validation failure to its caller through a dedicated typed exception that carries the exact `validate_trade` message, so a caller (the route now, Sprint 7's chat executor later) can tell a rejected trade from an unexpected error (user decision 2026-10-10)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-3.4 | Reject short selling: over-sell → 400, identical for trade-bar and LLM-issued trades | PRD FR-7 |
| FR-3.5 | Validation failure → 400 `{"error":...}`, no partial state change | PRD FR-14 |
| FR-3.6 | Uniform `{"error":...}` body across trade/watchlist/chat validation failures | PRD FR-35 |
| FR-3.7 | No-short-sell/no-overspend validation built as one reusable function, not duplicated | Constitution Principle II |

**Story dependencies:** US-6, US-7 (same sprint)

### US-9 — Portfolio Snapshots

*Epic: EP-2. As a trader, I want my total portfolio value recorded over time so I can see a P&L chart later (Sprint 6).*

**Story Points:** 3

**Acceptance criteria**
- [x] `GET /api/portfolio/history` returns `portfolio_snapshots`
- [x] Background task writes a snapshot every 30s, plus immediately after every trade
- [x] No pruning/retention — unbounded growth accepted

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-3.8 | `GET /api/portfolio/history`; 30s cadence + post-trade snapshot | PRD FR-13 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-3.4 | No automatic pruning/expiry of `portfolio_snapshots` | PRD NFR-6 |

**Story dependencies:** US-6 (same sprint)

### US-10 — Trade Commit Atomicity (Narrowed Scope)

*Epic: EP-2. As a trader, I want my trades to commit reliably so I never see a half-applied trade. **Scope narrowed by user decision 2026-10-09: this story covers DB-commit atomicity only — the full container-restart durability test is deferred to Sprint 10 (US-33).***

**Story Points:** 3

**Acceptance criteria**
- [x] Each trade execution (cash debit/credit, position upsert/delete, trade-history append, snapshot write) commits as a single atomic DB transaction
- [x] No partially applied trade is ever observable, even mid-transaction
- [x] Explicitly out of scope here: full container-restart E2E check (Sprint 10, US-33)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-3.9 | Trade execution commits as a single atomic transaction | Constitution Principle IV |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-3.5 | Covers commit atomicity only, explicitly NOT the cross-restart guarantee (that's Sprint 10 US-33 / PRD NFR-5) | PRD NFR-4; narrowed per user decision 2026-10-09 |

**Story dependencies:** US-6, US-8 (same sprint)

---

## Sprint 4 — Massive API Client & Watchlist Management (Days 5–7.5) [DONE]

**Goal:** Implement the real-market-data backend (Massive/Polygon REST client) conforming to Sprint 1's interface, plus watchlist add/remove endpoints with mode-dependent validation. **Dependency corrected 2026-10-09:** originally scheduled to depend only on Sprint 1 and run in parallel with the sprint above it, but a later-added factory-wiring responsibility requires the `cache` parameter that sprint adds to the shared factory function — see this sprint's spec for detail.

**Dependencies:** Sprint 2
**Touches:** `backend/market_data/massive/**`, `backend/watchlist/**`, `app/main.py`, `backend/market_data/factory.py`
**Touches note:** `app/main.py`: exactly one line, `app.include_router(watchlist_router)`, user-approved 2026-10-10 (same exception as Sprint 3's). `factory.py`: Massive branch only; writes the `MassiveMarketDataProvider(api_key, tier, cache)` construction call, the no-key/simulator branch is Sprint 2's.
**Spec:** `planning/specs/sprint-4.md` (approved — product-auditor PASS, round 5 final [round 3 orig. + 2 for factory-wiring addition], 2026-10-09)

### US-3 — Optional Massive API Key for Real Quotes

*Epic: EP-1. As a trader, I want to optionally supply a Massive API key so the assistant and I are working against real market quotes.*

**Story Points:** 7

**Acceptance criteria**
- [x] `MASSIVE_API_KEY` non-empty → Massive mode selected
- [x] Massive mode polls the union of watchlist + open-position tickers on a tier-governed interval (15s free / 2-15s paid)
- [x] Rate-limited poll/lookup call → skip that cycle, retry next scheduled poll, no error surfaced (resolved 2026-10-09)
- [x] Massive implementation writes into the same shared cache shape Sprint 2's simulator uses

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-4.1 | Massive selected when `MASSIVE_API_KEY` non-empty | PRD FR-1 |
| FR-4.2 | Tier-governed polling interval for union of tracked tickers | PRD FR-3 |
| FR-4.3 | Writes into the same shared cache structure as the simulator | PRD FR-5b |
| FR-4.4 | Behaviorally conformant to the Sprint 1 interface — no downstream changes on swap | ADR-007 |
| FR-4.5 | Rate-limited call → skip cycle, retry next poll, no error surfaced | EC-9; resolved 2026-10-09 |

**Story dependencies:** Sprint 1 (US-36). Note: this story itself needs only Sprint 1's interface contract; the sprint-level dependency on Sprint 2 (corrected 2026-10-09) comes from the factory-wiring addition below, not from US-3.

### US-4 — Add Any Ticker to Watchlist

*Epic: EP-1. As a trader, I want to add any ticker symbol to my watchlist, including ones not in the default ten, so I'm not limited to a fixed list.*

**Story Points:** 5

**Acceptance criteria**
- [x] Simulator mode: any ticker string accepted, random seed $50-300 if uncurated
- [x] Massive mode: ticker resolved via lookup call, 400 `{"error":...}` if unresolvable (EC-8)
- [x] Duplicate add (ticker already on watchlist) → 200 idempotent no-op, no duplicate row, **Massive lookup/validation skipped entirely** (resolved 2026-10-09, EC-6)
- [x] `GET /api/watchlist` returns the current watchlist tickers with their latest prices (idea.md section 8); a ticker that is only held as a position, not on the watchlist, is not listed (user decision 2026-10-10)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-4.6 | Mode-dependent ticker validation on add | PRD FR-5 |
| FR-4.7 | Duplicate add → 200 idempotent no-op, Massive validation skipped | PRD FR-5; resolved 2026-10-09 |
| FR-4.8 | Duplicate add in Massive mode specifically → 200, lookup skipped | EC-6 |
| FR-4.9 | Unresolvable symbol in Massive mode → 400, not added | EC-8 |

**Story dependencies:** Sprint 1 (US-36) only

### US-26 — Remove Watchlist Ticker

*Epic: EP-1. As a trader, I want to remove a ticker from my watchlist without affecting an open position in it.*

**Story Points:** 3

**Acceptance criteria**
- [x] `DELETE /api/watchlist/{ticker}` on an unknown ticker → 404
- [x] Removing a ticker with an open position leaves the position, its streaming, and portfolio totals unaffected (EC-7)
- [x] Watchlist membership and positions tracked independently per the DB design
- [x] The "ticker not found on watchlist" message text is defined once, on `WatchlistNotFoundError` (or a constant it exposes), and the DELETE route uses it; Sprint 7's chat executor reuses that text instead of keeping its own copy (user decision 2026-10-10)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-4.10 | `DELETE`/not-found lookup → 404 | PRD FR-34 |
| FR-4.11 | Watchlist/position independence | PRD FR-11 |
| FR-4.12 | Position with open position unaffected by watchlist removal | EC-7 |

**Story dependencies:** Sprint 1 (US-36) only

---

## Sprint 5 — Frontend Watchlist & Header UI (Days 7.5–10) [DONE]

**Goal:** Build the frontend's watchlist panel and header, consuming the SSE stream and portfolio endpoint.

**Dependencies:** Sprint 2, Sprint 3, Sprint 4
**Touches:** `frontend/components/watchlist/**`, `frontend/components/header/**`, `frontend/app/page.tsx`, `frontend/package.json`, `frontend/vitest.config.*`, `frontend/vitest.setup.*`
**Touches note:** `frontend/app/page.tsx`: wiring of the new components, user-approved 2026-10-10. `frontend/package.json` and the vitest config files: component-test tooling, user-approved 2026-10-10; Sprint 10 US-31 extends this suite.
**Spec:** `planning/specs/sprint-5.md` (written in Step 10)

> **Dependency correction (found during drafting):** this sprint was originally scoped to depend on Sprint 2 only. US-16's header requires `GET /api/portfolio` (FR-12) for total value/cash, which is Sprint 3's output — Sprint 3 is now a declared dependency.

### US-11 — Watchlist Panel with Flash/Sparkline

*Epic: EP-3. As a trader, I want a watchlist panel with flashing prices and sparklines so I can scan the market at a glance.*

**Story Points:** 7

**Acceptance criteria**
- [x] Per ticker: symbol, current price, daily change %, green/red flash fading ~500ms on change; daily change % is measured against the first price received since page load (the stream carries no day-open price; user decision 2026-10-10)
- [x] The panel lists only watchlist tickers, read from `GET /api/watchlist` (Sprint 4); a ticker removed from the watchlist disappears from the panel even while its position stays open
- [x] An add-ticker control calls `POST /api/watchlist` and shows the backend's 400 `{"error"}` text verbatim; a duplicate add (200) shows no error (user decision 2026-10-10: manual add/remove UI is in v1, in this sprint)
- [x] Each row has a remove control calling `DELETE /api/watchlist/{ticker}`; a 404 is shown as a failure notice
- [x] Client-accumulated sparkline since page load; resets empty on reload
- [x] Functional at tablet widths (not mobile-optimized) <!-- Partial: manual 768px check (TC-5.23) not performed; automated proxy TC-5.28 passes; a human glance at 768px is advised -->
- [x] Rapid successive updates restart the flash/fade rather than stacking/glitching

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-5.1 | Watchlist panel shows symbol/price/flash/change%/sparkline | PRD FR-15 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-5.1 | Flash fades over ~500ms | PRD NFR-2 |
| NFR-5.2 | Functional on tablet widths, not phone-optimized | PRD NFR-14 |

**Story dependencies:** Sprint 2 (SSE stream), Sprint 1 (US-38 frontend skeleton)

### US-16 — Header: Total Value, Cash, Connection Dot

*Epic: EP-3. As a trader, I want a header showing live total portfolio value, cash balance, and connection status so I always know where I stand.*

**Story Points:** 3

**Acceptance criteria**
- [x] Total portfolio value and cash balance sourced from `GET /api/portfolio`, matching its calculation exactly
- [x] Connection dot: green (connected) / yellow (reconnecting, via `EventSource` auto-retry) / red (disconnected: the `EventSource` is CLOSED, or it has been reconnecting for more than 10 seconds) / back to green on recovery (user decision 2026-10-10)
- [x] Total value and cash are re-fetched from `GET /api/portfolio` every 2 seconds (user decision 2026-10-10)
- [x] Functional at tablet widths <!-- Partial: manual 768px check (TC-5.23) not performed; automated proxy TC-5.28 passes; a human glance at 768px is advised -->

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-5.2 | Header shows total value/cash/connection dot | PRD FR-21 |
| FR-5.3 | Total value/cash sourced from `GET /api/portfolio` — this is why Sprint 3 is a dependency | PRD FR-12 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-5.3 | Dot reflects SSE state transitions in real time via native reconnect | PRD NFR-7 |
| NFR-5.2 | Functional on tablet widths (shared with US-11) | PRD NFR-14 |

**Story dependencies:** Sprint 2 (SSE for dot state), Sprint 3 (`GET /api/portfolio` for value/cash)

---

## Sprint 6 — Frontend Trading UI (Days 10–12.5) [DONE]

**Goal:** Build the main chart, portfolio heatmap, positions table, trade bar, P&L history chart, and the simulated-money disclaimer.

**Dependencies:** Sprint 3, Sprint 5
**Touches:** `frontend/components/chart/**`, `frontend/components/heatmap/**`, `frontend/components/positions/**`, `frontend/components/tradebar/**`, `frontend/components/disclaimer/**`, `frontend/components/pnlchart/**`, `frontend/app/page.tsx`, `frontend/package.json`, `frontend/package-lock.json`, `frontend/components/watchlist/WatchlistRow.tsx`, `frontend/app/globals.css`, `frontend/app/layout.js`, `frontend/tailwind.config.*`, `frontend/postcss.config.*`
**Touches note:** `frontend/app/page.tsx`: wiring of the new components only, user-approved 2026-10-10. `frontend/package.json` and `frontend/package-lock.json`: one charting library (Lightweight Charts or Recharts), user-approved 2026-10-10. `frontend/components/watchlist/WatchlistRow.tsx`: a minimal select-on-click (with stopPropagation on the remove control), user-approved 2026-10-10; the selected-row accent (`data-selected`, `bg-primary/15 border-l-2 border-primary`, UXD-18) is user-approved 2026-10-15. Trade bar ticker: trimmed and uppercased before sending (user decision 2026-10-10). **Styling (user decision 2026-10-15):** Sprint 6 adopts Tailwind/daisyUI per `planning/ux/` (dark `data-theme`, 12-column shell, contrast checks); `globals.css`, `layout.js` and the Tailwind/PostCSS config are added to Touches for that. The Sprint 6 spec (`planning/specs/sprint-6.md`) was revised and approved on 2026-10-15 (audit round 3 PASS).
**Spec:** `planning/specs/sprint-6.md` (written in Step 10)

### US-12 — Click Ticker to View Main Chart

*Epic: EP-3. As a trader, I want to click a ticker to see a larger chart so I can study its price action in detail.*

**Story Points:** 3

**Acceptance criteria**
- [x] Click selects ticker as main chart subject, at minimum price-over-time
- [x] Selecting a new ticker replaces the prior selection entirely
- [x] Canvas-based charting library (Lightweight Charts or Recharts) per idea.md §10 preference

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-6.1 | Click selects ticker as chart subject, replaces prior selection | PRD FR-16 |

**Story dependencies:** Sprint 5 (app shell/watchlist panel)

### US-13 — Portfolio Heatmap

*Epic: EP-3. As a trader, I want a portfolio heatmap sized by position weight and colored by P&L so I can see my risk concentration visually.*

**Story Points:** 5

**Acceptance criteria**
- [x] Rectangle area proportional to `(qty*price)/total_value`
- [x] Color: green = positive unrealized P&L, red = negative
- [x] Empty-portfolio state shown when no positions held

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-6.2 | Heatmap sized by weight, colored by P&L sign | PRD FR-17 |

**Story dependencies:** Sprint 3 (`GET /api/portfolio`)

### US-14 — Positions Table

*Epic: EP-3. As a trader, I want a positions table so I can review my holdings precisely.*

**Story Points:** 5

**Acceptance criteria**
- [x] Columns: ticker, quantity, avg cost, current price, unrealized P&L, % change
- [x] Unrealized P&L matches `(current_price - avg_cost) * quantity` from `GET /api/portfolio` exactly, no client-side recalculation drift
- [x] Full sell removes the row entirely (not a zero-quantity row)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-6.3 | Positions table with the 6 required columns | PRD FR-19 |
| FR-6.4 | Data sourced from `GET /api/portfolio` | PRD FR-12 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-6.1 | Table only renders atomically-committed state, no transient inconsistent read | Constitution Principle IV |

**Story dependencies:** Sprint 3

### US-15 — Trade Bar (Shared Validation Path, Manual Side)

*Epic: EP-3. As a trader, I want a simple trade bar so I can execute a trade in one step with no confirmation dialog. **Must call Sprint 3's shared validation function — never a parallel client-only validation path (Constitution Principle II).***

**Story Points:** 5

**Acceptance criteria**
- [x] Ticker + quantity input, separate Buy/Sell buttons, instant market order, no confirmation dialog
- [x] Failed trade (insufficient cash/over-sell/unknown ticker) surfaces the backend's 400 `{"error":...}` verbatim, no partial UI state
- [x] Double-click does not submit duplicate orders (debounced during in-flight request)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-6.5 | Trade bar: ticker+qty, buy/sell buttons, no confirmation | PRD FR-20 |
| FR-6.6 | Submits to `POST /api/portfolio/trade`, market order, instant fill | PRD FR-6 |
| FR-6.7 | Validation failure surfaces backend 400 error, no partial state | PRD FR-14 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-6.2 | Must invoke Sprint 3's identical shared validation function, not a duplicate | Constitution Principle II |

**Story dependencies:** Sprint 3, Sprint 5

### US-16b — Persistent Simulated-Money Disclaimer

*Epic: EP-3. As a user, I want a persistent but unobtrusive disclaimer that this is simulated money and not financial advice, so I'm never confused about the stakes. (Added during the PRD interview, not in the original idea doc — resolved 2026-10-09.)*

**Story Points:** 7

**Acceptance criteria**
- [x] Disclaimer visible on every load, not a one-time dismissible modal
- [x] Persists across all in-app interaction (no route changes exist in this SPA)
- [x] Unobtrusive — does not block or require dismissal before trading
- [x] Survives page refresh / container restart (static element, no backend state)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-6.8 | Persistent, unobtrusive simulated-money disclaimer | PRD FR-21b |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-6.3 | Persistently visible, non-blocking placement | PRD NFR-15; Constitution Principle III |

**Story dependencies:** Sprint 5 (app shell, likely co-located with header)

### US-16c — P&L History Chart

*Epic: EP-3. As a trader, I want a line chart showing total portfolio value over time so I can see my P&L trend. (Added during sprint drafting — FR-18 was part of EP-3's scope but had no story assigned in the original PRD epic breakdown; folded in here alongside the rest of the EP-3 visualization surface.)*

**Story Points:** 3

**Acceptance criteria**
- [x] Line chart plots `portfolio_snapshots.total_value` over time from `GET /api/portfolio/history`
- [x] Renders correctly against an unbounded, never-pruned snapshot series (no numeric cap specified — flag if performance becomes an issue)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-6.9 | P&L chart from `GET /api/portfolio/history` | PRD FR-18 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-6.4 | Must render correctly against unbounded, unpruned snapshot history | PRD NFR-6; traces to FR-13 |

**Story dependencies:** Sprint 3 (`GET /api/portfolio/history`)

---

## Sprint 7 — AI Chat Backend (Days 7.5–10, parallel to Sprint 5) [DONE]

**Goal:** Implement the LLM integration and chat endpoint, reusing Sprint 3's trade-validation and Sprint 4's watchlist-validation paths rather than reimplementing either (Constitution Principle II).

**Dependencies:** Sprint 3, Sprint 4
**Touches:** `backend/chat/**`, `backend/llm/**`, `app/main.py`
**Touches note:** `app/main.py`: exactly one line, `app.include_router(chat_router)`, user-approved 2026-10-10 (same exception as Sprints 3 and 4).
**Spec:** `planning/specs/sprint-7.md` (written in Step 10)

> **Dependency correction (found during drafting):** this sprint was originally scoped to depend on Sprint 3 only. US-40's watchlist-action reuse was actually built in Sprint 4 (not Sprint 3) — Sprint 4 is now a declared dependency.

### US-39 — LLM Call with Structured Output Schema

*Epic: EP-4. As a trader, I want the backend to call the LLM with my portfolio context and get back a structured response, so I can trust the AI's reply is machine-checkable.*

**Story Points:** 5

**Acceptance criteria**
- [x] Loads cash, positions with P&L, watchlist with live prices, total value, and last 10 `chat_messages` before the LLM call
- [x] Calls LiteLLM → OpenRouter → `openrouter/openai/gpt-oss-120b` (Cerebras inference), structured output `{message, trades?, watchlist_changes?}`
- [x] No token-level streaming — full JSON response only

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-7.1 | Load portfolio context + last 10 messages before LLM call | PRD FR-22 |
| FR-7.2 | LiteLLM/OpenRouter/Cerebras structured output call | PRD FR-23 |
| FR-7.3 | No token streaming | PRD FR-27 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-7.1 | Fast enough for a loading indicator; no numeric SLO exists or is invented | PRD NFR-3 (qualitative); constitution `TODO(NFR-3-SLO)` |

**Story dependencies:** Sprint 3 (context assembly needs `/api/portfolio`)

### US-40 — Action Execution Reusing Shared Validation Paths

*Epic: EP-4. As a trader, I want every AI-proposed trade or watchlist change checked by the exact same rules as a manual submission, so I can trust the AI never bypasses validation. **This is Constitution Principle II in direct effect — reuse Sprint 3's trade validation AND Sprint 4's watchlist validation, never a parallel copy.***

**Story Points:** 5

**Acceptance criteria**
- [x] Each proposed action attempted in order, independent success/failure, no blocking of subsequent actions
- [x] Trade actions call Sprint 3's identical validation function — same invalid trade via manual endpoint and chat produces byte-identical error text (FR-35)
- [x] Watchlist actions call Sprint 4's identical validation function (duplicate-add idempotency, 404-on-not-found)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-7.4 | Ordered, independent per-action execution | PRD FR-24 |
| FR-7.5 | Trade actions reuse Sprint 3's validation function | PRD FR-7 |
| FR-7.6 | Watchlist actions reuse **Sprint 4's** validation function (corrected from an earlier draft's mistaken "Sprint 3" citation) | PRD FR-5, FR-34 |
| FR-7.7 | Uniform `{"error":...}` body, identical text to manual endpoints | PRD FR-35 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-7.2 | Must call the same shared validation function/module — no parallel copy; a second implementation is a Constitution violation (Blocker in review) | Constitution Principle II |

**Story dependencies:** Sprint 3 (trade validation), Sprint 4 (watchlist validation)

### US-41 — Chat Response Envelope and Persistence

*Epic: EP-4. As a trader, I want the chat response to clearly separate what the AI said from what actually happened, with history surviving a refresh.*

**Story Points:** 5

**Acceptance criteria**
- [x] Envelope `{message, trades_executed[], watchlist_changes_applied[], errors[]}`; `errors` backend-authored, `message` is the LLM's text unmodified by failures
- [x] Each turn persisted to `chat_messages`, `actions` as inline JSON, null for user messages
- [x] `GET /api/chat` returns history ordered chronologically
- [x] Turn is durably persisted before the response is returned (persist-before-respond). Exception (user decision 2026-10-10): if the `chat_messages` write itself fails after actions already executed, the response is still HTTP 200 with the normal envelope plus one `errors[]` entry `{"type":"persistence","error":"Could not save the conversation"}`; nothing of the turn is stored and the executed trades stay

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-7.8 | Envelope shape, backend-authored errors, unmodified message | PRD FR-25 |
| FR-7.9 | Persist to `chat_messages`, inline JSON actions | PRD FR-26 |
| FR-7.10 | `GET /api/chat` history | PRD FR-28 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-7.3 | Persist-before-respond — no success response without durable persistence first; if persistence fails after actions executed, the response carries a `persistence` entry in `errors[]` (user decision 2026-10-10) | Constitution Principle IV |

**Story dependencies:** US-40 (same sprint)

### US-42 — LLM_MOCK Deterministic Test Mode

*Epic: EP-4. As a developer/tester, I want a deterministic mock LLM mode so CI/E2E tests run fast, free, and reproducibly.*

**Story Points:** 3

**Acceptance criteria**
- [x] `LLM_MOCK=true` substitutes only the LLM provider call — US-40/US-41 logic runs unchanged, unaware of the mock
- [x] Mocked overdraw-cash trade still passes through real validation, lands in `errors[]` (EC-15)
- [x] Mock response set covers every schema branch (message-only, trades, watchlist_changes, combination, malformed)
- [x] Works with no live API key configured

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-7.11 | Deterministic mock through the same execution/validation path | PRD FR-29 |
| FR-7.12 | Mocked overdraw still validated normally, lands in errors | PRD EC-15 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-7.4 | Deterministic, zero-cost, reproducible coverage of chat/trade path | Constitution Principle VI |

**Story dependencies:** US-39, US-40 (same sprint)

### US-43 — Malformed/Schema-Invalid LLM Output Handling

*Epic: EP-4. As a trader, I want the system to fail safely when the AI's response doesn't parse, so a broken output never silently executes an action. (Resolved during the PRD interview — FR-29b is not in the original idea doc.)*

**Story Points:** 3

**Acceptance criteria**
- [x] Parse/schema failure caught before any action execution — zero actions attempted
- [x] Generic assistant-style error returned (e.g., "Sorry, I couldn't process that — try rephrasing"); no raw parser output leaked
- [x] No automatic retry within the same turn
- [x] Turn (user message + generic error) still persisted, not silently dropped

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-7.13 | Catch malformed output, no actions, generic error, no retry, no silent drop | PRD FR-29b |
| FR-7.14 | Malformed-output case → generic error, zero actions | PRD EC-12 |

**Story dependencies:** US-39 (schema definition), US-41 (persistence)

---

## Sprint 8 — AI Chat Frontend (Days 12.5–15) [DONE]

**Goal:** Build the chat panel UI consuming Sprint 7's chat API, rendering the response envelope with inline confirmations and failure notices.

**Dependencies:** Sprint 6, Sprint 7
**Touches:** `frontend/components/chat/**`, `frontend/app/page.tsx`
**Touches note:** `frontend/app/page.tsx`: mounting the chat panel only, user-approved 2026-10-10. After an AI action the other panels are not refreshed; the trader reloads (user decision 2026-10-10).
**Spec:** `planning/specs/sprint-8.md` (written in Step 10)

### US-17 — AI Portfolio Analysis via Chat

*Epic: EP-4. As a trader, I want to ask the AI about my portfolio so I get insight without digging through tables myself.*

**Story Points:** 5

**Acceptance criteria**
- [x] Submits to `POST /api/chat`, loading indicator until the complete response returns
- [x] Renders `message` verbatim; chat history repopulates from `GET /api/chat` on load/refresh
- [x] A non-200 chat response (400 empty message, 500, 502 assistant unavailable) renders as a visible failure state in the chat panel, with the backend's `{"error"}` text, and the trader's typed text is kept so it can be resent (user decision 2026-10-10: provider failure returns 502 and stores nothing)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-8.1 | Consumes backend-assembled context, renders message | PRD FR-22 (consumption) |
| FR-8.2 | Loading indicator, no streaming | PRD FR-27 |
| FR-8.3 | History repopulation on load | PRD FR-28 |

**Story dependencies:** Sprint 6 (app shell), Sprint 7 (chat API)

### US-18 — AI Executes Trades on Request

*Epic: EP-4. As a trader, I want the AI to execute trades with no confirmation dialog, so the interaction feels genuinely agentic.*

**Story Points:** 3

**Acceptance criteria**
- [x] `trades_executed[]` entries render inline, no confirmation/cancel dialog
- [x] `message` renders verbatim even when `errors[]` is populated in the same turn (Risk R2 — frontend does not reconcile or suppress either field)
- [x] Multiple actions in one turn each render independently (NFR-8)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-8.4 | Render trades_executed/errors distinctly, message unmodified | PRD FR-25 |
| FR-8.5 | No confirmation dialog, consumes backend execution results | PRD FR-6, FR-24 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-8.1 | One action's failure doesn't block/hide others in the same turn | PRD NFR-8 |

**Story dependencies:** Sprint 6, Sprint 7

### US-19 — AI Adds/Removes Watchlist Tickers

*Epic: EP-4. As a trader, I want the AI to manage my watchlist through natural language.*

**Story Points:** 2

**Acceptance criteria**
- [x] `watchlist_changes_applied[]` entries render inline
- [x] Duplicate-add idempotent 200 renders as a normal applied change, not an error
- [x] Remove-not-found renders as a failure notice distinct from success

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-8.6 | Render watchlist changes, consuming backend per-action results | PRD FR-24 |
| FR-8.7 | Idempotent duplicate-add renders correctly | PRD FR-5 |
| FR-8.8 | Not-found remove renders correctly | PRD FR-34 |

**Story dependencies:** Sprint 6, Sprint 7

### US-20 — Inline Confirmations and Failure Notices, Distinct from Conversational Text

*Epic: EP-4. As a trader, I want inline confirmations/failures visually distinct from the AI's conversational text, so I can trust what actually happened. (This story defines the rendering contract US-17/18/19 all depend on.)*

**Story Points:** 5

**Acceptance criteria**
- [x] Successful actions render as structured confirmations, visually distinct from `message`
- [x] Failed actions render as structured failure notices, distinct from both `message` and success styling
- [x] `message` always renders in full regardless of `errors[]` content — never hidden, truncated, or merged
- [x] Loading indicator for the single complete response; no numeric spinner timeout invented
- [x] An `errors[]` entry of type `persistence` (it has no ticker, side or action) renders as a failure notice that says the turn was not saved, next to the executed-action confirmations (user decision 2026-10-10)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-8.9 | Distinct inline confirmation/failure rendering | PRD FR-25 |
| FR-8.10 | Rendering only after complete response, no partial/streamed outcome display | PRD FR-27 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-8.2 | Prompt rendering; no numeric latency SLO exists or is invented | PRD NFR-3 (qualitative) |

**Story dependencies:** Sprint 6, Sprint 7

---

## Sprint 9 — Docker Packaging & Deploy Scripts (Days 15–17.5) [DONE]

**Goal:** Upgrade Sprint 1's minimal skeleton to the full multi-stage Docker build with the complete frontend/backend baked in, plus cross-platform start/stop scripts.

**Dependencies:** Sprint 6, Sprint 7, Sprint 8
**Touches:** `Dockerfile`, `scripts/**`, `.dockerignore`, `app/main.py`, `backend/tests/test_snapshot_lifespan.py`
**Touches note:** `app/main.py`: two edits. (1) One conditional static-files mount registered last (only when `frontend/out` exists), user-approved 2026-10-10. (2) Start the periodic portfolio snapshot loop at app startup and stop it at shutdown (`ensure_snapshot_task` / `stop_snapshot_task` from `backend/portfolio/snapshots.py`), user-approved 2026-10-15; traces to PRD FR-13 (snapshot every 30 seconds via background task). No other edit. `.dockerignore`: root file excluding `node_modules`, `.next`, `.venv`, `__pycache__`, `db/`, user-approved 2026-10-10. `backend/tests/test_snapshot_lifespan.py`: new file holding the snapshot-loop lifespan tests, user-approved 2026-10-15.
**Spec:** `planning/specs/sprint-9.md` (written in Step 10)

### US-22 — One-Command Start Script

*Epic: EP-5. As a trader, I want to run one start script so I don't need Docker expertise.*

**Story Points:** 7

**Acceptance criteria**
- [x] Multi-stage build (Node 20 slim → Python 3.12 slim) replaces Sprint 1's single-stage skeleton entirely
- [x] Fresh machine, first run: script builds the image, starts the container with port+bind-mount, prints the access URL
- [x] Idempotent re-run: no error, no unnecessary rebuild
- [x] `--build` flag forces rebuild on demand

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-9.1 | Single container, single port, full multi-stage build | PRD FR-30; Constitution Technical Constraints |
| FR-9.2 | One-command launch, no manual Docker flag assembly | PRD §5 US-22; ADR-004 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-9.1 | Single image, single port, no external deps beyond OpenRouter/Massive | PRD NFR-9; ADR-004 |

**Story dependencies:** Sprint 6, Sprint 7, Sprint 8 (nothing to package until full frontend+backend+chat exist)

### US-23 — Database Bind Mount Verification

*Epic: EP-5. As a trader, I want my database file in a visible local folder so I can inspect, back up, or delete it myself.*

**Story Points:** 3

**Acceptance criteria**
- [x] Bind mount `./db:/app/db`, not a named volume
- [x] Lazy init (built Sprint 1) still works correctly against the full packaged image — regression check, not new logic
- [x] Data durable across stop/restart (via scripts, not `docker rm -v`)
- [x] File is directly inspectable/openable on the host outside Docker

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-9.3 | Bind mount, not named volume | PRD FR-30; Constitution Technical Constraints |
| FR-9.4 | Lazy init regression check against the full image | PRD FR-31 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-9.2 | Durable persistence across restarts, no inconsistent/non-durable state even temporarily | PRD NFR-5; Constitution Principle IV |

**Story dependencies:** US-22 (same sprint)

### US-24 — Health-Check Endpoint

*Epic: EP-5. As a deployment platform, I need a health-check endpoint to confirm the app is alive.*

**Story Points:** 1

**Acceptance criteria**
- [x] `GET /api/health` returns success while serving traffic normally, confirmed working in the real packaged image (single process, shared with static assets and all `/api/*` routes)
- [x] No auth required, consistent with v1's no-auth design

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-9.5 | `/api/health` success status for hosting-platform probes | PRD FR-33 |

**Story dependencies:** Sprint 7 (API routes complete), US-22 (packaged image)

### US-25 — Cross-Platform Start/Stop Scripts

*Epic: EP-5. As a trader, I want working start/stop scripts on macOS/Linux and Windows.*

**Story Points:** 5

**Acceptance criteria**
- [x] Stop script removes the container but leaves `db/` and its contents untouched
- [x] Windows (`start_windows.ps1`/`stop_windows.ps1`) parity with macOS/Linux scripts: build-if-needed, bind mount, port mapping, prints URL
- [x] Both start and stop are idempotent on repeated invocation

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-9.6 | Idempotent start/stop, bind-mount form, both platforms | PRD FR-32 |
| FR-9.7 | Stop MUST NOT remove `db/` data | PRD FR-32 |

**Story dependencies:** US-22, Sprint 6, Sprint 7, Sprint 8

---

## Sprint 10 — E2E Testing & Polish (Days 17.5–20) [NOT STARTED]

**Goal:** Exercise the full idea.md §12 test strategy end-to-end against the fully packaged app, closing out PRD §3's KR1.1-KR1.3 and KR3.1-KR3.3 guardrails — including the full container-restart durability test Sprint 3 deliberately deferred here.

**Dependencies:** Sprint 8, Sprint 9
**Touches:** `test/**`, `backend/tests/**`, `frontend/**/*.test.*`
**Spec:** `planning/specs/sprint-10.md` (written in Step 10)

> **ID renumbering (found during drafting):** this sprint's stories were originally drafted as US-26 through US-29, colliding with Sprint 4's US-26 (watchlist removal). Renumbered to US-30 through US-33.

### US-30 — Backend Pytest Suite (KR3.1–KR3.3)

*Epic: EP-5. Quality-gate story (filed under EP-5, Packaging, Deployment & Operations, per user decision 2026-10-14). As a developer validating the build, I want the full backend pytest suite passing so KR3.1-KR3.3's validation-path guarantees are provably met.*

**Acceptance criteria**
- [ ] Market-data (GBM math, Massive parsing, interface conformance), portfolio/trading (execution, P&L, edge cases), LLM (structured-output parsing, malformed-response handling), and API-route (status/shape) coverage per idea.md §12
- [ ] 100% of LLM-proposed actions execute through the identical validation path as manual endpoints (KR3.1)
- [ ] `LLM_MOCK=true` covers 100% of documented schema branches (KR3.2)
- [ ] Zero adversarial/malformed-output bypasses of trading-rule validation (KR3.3)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-10.1 | 100% of LLM-proposed actions use the identical validation path | PRD §3 KR3.1 |
| FR-10.2 | 100% schema-branch coverage under `LLM_MOCK=true` | PRD §3 KR3.2 |
| FR-10.3 | Zero validation bypasses under adversarial/malformed input | PRD §3 KR3.3 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-10.1 | Deterministic, zero-cost, reproducible via `LLM_MOCK=true` | Constitution Principle VI; PRD FR-29 |

**Story dependencies:** Sprint 8 (full chat feature), Sprint 3 (validation module), Sprint 7 (chat backend)

### US-31 — Frontend Component Test Suite

*Epic: EP-5. Quality-gate story (filed under EP-5 per user decision 2026-10-14). As a developer validating the build, I want the frontend component test suite passing so UI regressions are caught independent of the slower E2E suite.*

**Acceptance criteria**
- [ ] Price-flash animation, watchlist CRUD (including idempotent duplicate-add), portfolio display calculations, chat rendering/loading state per idea.md §12
- [ ] Chat envelope renders inline success/failure distinctly from `message`

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-10.4 | Watchlist panel component coverage | PRD FR-15 |
| FR-10.5 | Watchlist-add idempotency coverage | PRD FR-5 |
| FR-10.6 | Watchlist-remove 404 coverage | PRD FR-34 |
| FR-10.7 | Heatmap/positions-table calculation coverage | PRD FR-12, FR-17, FR-19 |
| FR-10.8 | Chat envelope rendering coverage | PRD FR-25, FR-27 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-10.2 | Component coverage of shared-validation-dependent UI required before done | Constitution Principle VI |

**Story dependencies:** Sprint 5, Sprint 6, Sprint 8

### US-32 — Full Playwright E2E Suite (KR1.1, KR1.2)

*Epic: EP-5. Quality-gate story (filed under EP-5 per user decision 2026-10-14). As a developer validating the build, I want the full E2E suite passing against the packaged container so KR1.1/KR1.2 are provably met.*

**Acceptance criteria**
- [ ] Fresh-start scenario: clone → one start script → default watchlist, $10k cash, live prices streaming, no manual intervention (KR1.1, 100% pass)
- [ ] The 6 named KR1.2 scenarios all pass (settled PRD text, not ambiguous): watchlist CRUD, buy, sell, heatmap/P&L render, AI chat trade, SSE reconnection (6/6)
- [ ] Runs against the Sprint 9 packaged container via `test/docker-compose.test.yml`, not dev servers
- [ ] `LLM_MOCK=true` for all chat-related scenarios

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-10.9 | Fresh-start E2E scenario, 100% pass | PRD §3 KR1.1 |
| FR-10.10 | 6 named core scenarios, 6/6 pass | PRD §3 KR1.2 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-10.3 | Deterministic via `LLM_MOCK=true` | Constitution Principle VI; PRD FR-29 |

**Story dependencies:** Sprint 8 (full AI chat), Sprint 9 (full packaging — runs against the real container)

### US-33 — Container-Restart Durability Test (KR1.3)

*Epic: EP-5. Quality-gate story (filed under EP-5 per user decision 2026-10-14). As a developer validating the build, I want an E2E test that executes trades, restarts the container, and verifies zero data corruption/loss — closing the restart-durability check Sprint 3's US-10 deliberately deferred here.*

**Acceptance criteria**
- [ ] Capture full portfolio state (cash, positions, trades, snapshots, watchlist) via the API as a baseline after trades + at least one 30s snapshot interval
- [ ] Restart via the real `scripts/start_*`/`stop_*` scripts (not raw `docker rm -v`) — bind mount must survive
- [ ] Post-restart state matches the baseline exactly, field-for-field — 0 incidents (KR1.3)
- [ ] Lazy-init does not re-seed on restart (EC-16)
- [ ] Scope boundary: tests restart-after-trade-completion, not a true mid-syscall kill (that's SQLite's own WAL/journal-mode responsibility, not re-proven at this layer)

**Functional requirements**

| ID | Requirement | Source |
|---|---|---|
| FR-10.11 | Zero data corruption/loss across restart, 0 incidents | PRD §3 KR1.3 |
| FR-10.12 | Bind-mounted file persists, lazy-init does not re-seed | PRD EC-16; FR-31 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-10.4 | Trade atomicity holds before/during/after restart | PRD NFR-4; Constitution Principle IV |
| NFR-10.5 | Durable persistence across restarts via bind mount, no inconsistent state even temporarily | PRD NFR-5; Constitution Principle IV |

**Story dependencies:** Sprint 9 (packaging, scripts), Sprint 3 (trade engine, snapshot writer, lazy-init — commit atomicity already unit-tested there)

---

## Summary Table

| Sprint | Days | Depends on | Focus | Key Output | Status |
|--------|------|-----------|-------|------------|--------|
| 1 | 1–2.5 | none | Shared contracts | Backend/frontend skeletons, DB schema, market-data interface, Docker skeleton | Done |
| 2 | 2.5–5 | Sprint 1 | Market data + SSE | GBM simulator, shared price cache, live SSE stream | Done |
| 3 | 5–7.5 | Sprint 2 | Portfolio engine | Trade execution, shared validation path, snapshots | Done |
| 4 | 5–7.5 (serialised with 3) | Sprint 2 | Real market data + watchlist | Massive client, watchlist add/remove | Done |
| 5 | 7.5–10 | Sprint 2, 3, 4 | Watchlist/header UI | Watchlist panel, header, connection dot | Done |
| 6 | 10–12.5 | Sprint 3, 5 | Trading UI | Chart, heatmap, positions table, trade bar, P&L chart, disclaimer | Done |
| 7 | 7.5–10 (parallel to 5) | Sprint 3, 4 | AI chat backend | LLM integration, shared-validation reuse, envelope, mock mode | Done |
| 8 | 12.5–15 | Sprint 6, 7 | AI chat frontend | Chat panel, inline confirmations/failures | Done |
| 9 | 15–17.5 | Sprint 6, 7, 8 | Packaging | Full multi-stage Docker build, start/stop scripts, snapshot loop at startup | Done |
| 10 | 17.5–20 | Sprint 8, 9 | E2E & polish | Full test suite, KR1.1-1.3/KR3.1-3.3 closed | Not Started |

**Critical path:** 1 → 2 → 3 → 5 → 6 → 8 → 9 → 10 (8 sprints, ~20 days). **Serial total:** 10 sprints (~25 days). **Widest parallel step:** 2 concurrent sprints ({5, 7} after Sprints 3 and 4; Sprints 3 and 4 run one after the other because both edit `app/main.py`).

**Constitution principles and the sprints they shape:**
- Principle I (Fixed v1 Scope) — governs every sprint's Out of Scope sections; no sprint adds anything beyond the audited PRD.
- Principle II (One Shared Validation Path) — built in Sprint 3 (US-8), reused (not duplicated) in Sprint 6 (US-15) and Sprint 7 (US-40).
- Principle III (Simulated Money, Honest Framing) — Sprint 6 (US-16b disclaimer).
- Principle IV (Data Integrity Over Features) — Sprint 3 (US-10 atomicity), Sprint 9 (US-23 durability), Sprint 10 (US-33 full restart proof).
- Principle V (Single-User Simplicity by Design) — implicit constraint across all sprints; no sprint introduces auth/multi-tenancy scaffolding.
- Principle VI (Test-Gated Delivery) — Sprint 7 (US-42 mock mode), Sprint 10 (US-30/31/32 full test suite).
- Principle VII (Process Fit for a Solo Build) — reflected in this plan's lack of velocity tracking, team-scale ceremony, or imposed estimates.

## Deferred to v2

| Feature | Rationale |
|---------|-----------|
| Multi-tenancy / user accounts / login & auth | v1 is explicitly single-user, no login, by design — confirmed v2 direction |
| Hosted multi-user deployment | Depends on auth; SQLite single-file design assumes single-user |
| Limit orders / other order types | Excluded by ADR-006 |
| Short selling | Excluded by PRD §7 Trading Rules |
| AWS App Runner / Terraform cloud deployment | idea.md §11 names this a stretch goal only |
| Analytics / usage-metrics instrumentation | v1 success is functional completeness, not KPIs |

## Non-blocking Review Backlog

This section collects non-blocking feedback from sprint reviews. Questions need human answers (edit inline). Improvements accumulate until triaged into a sprint.

### Plan findings
Defects in the plan, not the code. Each names the sprint it will break and must be resolved **before that sprint starts** — these do not wait for a cleanup sprint.

- [x] **(raised in Sprint 3 → affects Sprint 7)** `planning/specs/sprint-7.md` TC-7.44 references `backend.watchlist.service` (Sprint 4 module), the same `backend.` import-alias problem resolved for `trading.validation` in Sprint 3 (user-approved amendment 2026-10-14: the repo imports from the `backend/` root, and a `backend.` alias creates a second module copy). Fix the path in the spec before Sprint 7 starts. — _Resolved in Sprint 4 (PR #19): TC-7.44 now reads `watchlist.service`._

- [ ] **(raised in Sprint 4 → affects Sprint 5/6)** Position-only tickers acquired through trades are never `track()`ed in Massive mode at runtime, and a ticker sold to zero is never untracked, so real quotes for held-but-unwatched tickers can go stale/missing. Needs a spec line (and ties to the no-quote `avg_cost` fallback) before Sprint 5/6 rely on portfolio valuation in Massive mode.

- [x] **(raised in Sprint 5 → affects Sprint 6)** Design conformance gap: `planning/ux/` is written in Tailwind/daisyUI vocabulary (dark theme via `data-theme`, 12-column shell, contrast targets), but Sprint 5 shipped hand-written CSS modules because the spec mandates CSS modules and Tailwind/daisyUI are outside its `Touches:`. The dark theme is not applied, the 12-column shell is not built, contrast is unverified, and in light mode the dark panels sit on a white page (`globals.css`). Sprint 6 (chart, heatmap, positions, trade bar, disclaimer) builds on this shell: decide before it starts whether it adopts Tailwind/daisyUI (widen its `Touches:` to `frontend/package.json`, `frontend/app/globals.css`, `frontend/app/layout.js`) or restyles to the CSS-module approach. — _User decision 2026-10-15: Sprint 6 adopts Tailwind/daisyUI; Touches widened above. Spec revised and approved 2026-10-15 (audit round 3 PASS)._
- [x] **(raised in Sprint 5 → affects Sprint 6)** `Touches:` amendments for what Sprint 5 had to change: `frontend/tsconfig.json` added; `frontend/jsconfig.json`, `frontend/app/page.js`, `frontend/app/page.module.css` removed in the TypeScript move. `frontend/app/layout.js` still has the "Create Next App" title/metadata (outside Sprint 5's Touches): assign it to Sprint 6. — _Sprint 6 Touches now include `frontend/app/layout.js`; the removed files are recorded here (no further action)._

- [x] **(raised in Sprint 7 → affects Sprint 9)** The periodic portfolio snapshot loop is only started lazily by `ensure_snapshot_task` in the manual trade route (`backend/portfolio`); nothing in `app/main.py` starts it, and the chat trade path (Sprint 7, spec 3.4) does not call it. A session that only trades through chat never starts periodic snapshots (the per-trade snapshot inside `execute_trade` still happens, so Constitution IV holds). Decide before Sprint 9 (which owns `app/main.py`) whether to start the loop at app startup; needs a spec/PRD line, not a Sprint 7 code change. User decision 2026-10-15: backlog as a plan finding. — _User decision 2026-10-15 (option 1): Sprint 9 starts the loop at app startup and stops it at shutdown; Sprint 9 Touches note widened, spec revision and audit pending._

### Questions
Items needing human judgment. Answer inline by replacing the `_awaiting answer_` text, then check the box.

- [x] **(Sprint 3)** What should `GET /api/portfolio` and snapshots do for a held position whose ticker has no cached quote? Sprint 3 deferred the policy to Sprint 4; the Sprint 4 spec is silent. — User decision 2026-10-14: fall back to the position's `avg_cost`. This is new behavior with no PRD line, so it needs a PRD/spec requirement (Constitution I) before anyone implements it; see the Improvement below.

### Improvements
Concrete items with clear implementation direction. Will be triaged into a cleanup sprint periodically.

- [ ] **(Sprint 2)** `backend/stream/routes.py`'s `_current_watchlist_tickers()` opens and closes a brand-new SQLite connection on every ~500ms SSE tick, for every open connection, forever — no pooling, no cap, no reuse. Combined with the simulator's own 500ms writer touching the same file, this is a real resource-contention risk (`sqlite3.OperationalError: database is locked`) once more than a handful of concurrent streams are open. Security audit rated this Medium. Fix: reuse a pooled/long-lived read connection, or cap concurrent SSE connections.
- [ ] **(Sprint 2)** `GET /api/stream/prices` has no rate limit or connection cap, amplifying the SQLite-contention risk above. Low severity given the single-user, self-hosted deployment model, but should be addressed alongside the fix above.
- [ ] **(Sprint 2)** Neither `_event_stream` nor `_current_watchlist_tickers` in `backend/stream/routes.py` wraps its DB read in try/except. A transient DB error (e.g. triggered by the contention above) propagates out of the async generator; `StreamingResponse` catches it and silently terminates only that one client's connection with no logging. Add a try/except around the DB read with a logged warning so a failure is observable.
- [ ] **(Sprint 2)** `backend/stream/routes.py::stream_prices` (the `@router.get`-decorated function itself) has no test that positively asserts `/api/stream/prices` is registered and returns `text/event-stream` — `test_health.py`'s route-listing test only exempts it from a forbidden-prefix list, it never asserts the route exists. Add a cheap test using a bounded read from httpx2's `.stream()` context manager (a few chunks, not unbounded) to close this gap.
- [ ] **(Sprint 2)** `test_market_data_factory.py`'s TC-2.22 (`test_resolution_not_reevaluated_per_call`) is tautological as written — it never calls `get_market_data_provider()` a second time, so it cannot fail regardless of correctness. Rewrite it to actually call the factory twice (once before, once after mutating `os.environ`) and assert the same provider instance is returned.
- [ ] **(Sprint 2)** EC-2.2's second clause (an uncurated, later-`track()`-ed ticker is treated as a correlation singleton) is implemented correctly but has no dedicated test — `test_gbm_engine.py`/`test_simulator_provider.py` only cover the random-seed-price half of EC-2.2. Add an assertion for the singleton-correlation behavior.
- [x] **(Sprint 3)** `stop_snapshot_task` in `backend/portfolio/snapshots.py` exists but is not wired to app shutdown (Sprint 3 could not edit `app/main.py` beyond the router line; teardown currently relies on event-loop teardown, spec D4). Wire it to a shutdown hook in whichever later sprint owns `app/main.py`. — _Resolved in Sprint 9 plan (2026-10-15): wired to shutdown together with the startup of the snapshot loop._
- [ ] **(Sprint 3)** TC-3.22 timing-adjacent tests (snapshot loop vs open transaction, 0.05s busy timeout) and TC-3.21 threads that may not truly race could flake on slow CI. Revisit during Sprint 10's backend suite (US-30).
- [ ] **(Sprint 4)** Implement the no-quote fallback decided 2026-10-14 (value a held position at `avg_cost` when no cached quote exists, in `GET /api/portfolio` and snapshots). First add the requirement to the PRD/spec via `sprintkit-plan` (Constitution I); not traceable today.
- [ ] **(Sprint 4)** The Massive REST base URL (`https://api.massive.com`), snapshot paths and field names are not pinned by the PRD/spec and were verified only against fakes. Do one manual run with a real `MASSIVE_API_KEY` and pin them in the spec.
- [ ] **(Sprint 4)** `_lookup` in `backend/market_data/massive/client.py` returns the same "could not be resolved" for 5xx, network, 401/403 (only 429 is mandated by FR-4.9a); real cause is now logged only. Consider distinct user-facing handling, plus a ticker length/charset cap on `POST /api/watchlist`.
- [ ] **(Sprint 4)** Stale `backend.`-prefixed imports remain in `planning/specs/sprint-2.md` (`backend.market_data.*`) and `planning/specs/sprint-7.md` (`backend.db.connection`, `backend.chat.store`); fix them (backend-root form, user decision 2026-10-14) before those specs are used.
- [ ] **(Sprint 5)** Run the manual 768px visual check (TC-5.23). `globals.css` sets `overflow-x: hidden`, which would mask a horizontal overflow, so verify by eye before relying on tablet-width support.
- [ ] **(Sprint 5)** `npm audit` reports 5 high findings, all in the dev-only `eslint-config-next` > `braces` chain (`npm audit --omit=dev` reports 0). Bump the dev dependency when convenient.
- [ ] **(Sprint 5)** Watchlist history is copied per SSE event and every row re-renders (O(n)); fine at v1 scale. Revisit with the Sprint 6 charts. Also React StrictMode opens a second `EventSource` in dev only; production unaffected.
- [ ] **(Sprint 6)** At viewports of 1024 to about 1150px the Sprint 5 watchlist row has a 324px minimum width but the 4-column panel is about 289px, so the remove "x" overhangs the panel border by about 22px and overlaps the main-stage card edge by about 6px (still clickable). Fixing it needs a Sprint 5 CSS change (`watchlist.module.css` `.row`, outside Sprint 6 per D18/FR-6.38) or a different column split (FR-6.35). User decision 2026-10-15: backlog follow-up, not fixed in Sprint 6.
- [ ] **(Sprint 6)** The `shell-footer` grid cell is empty and adds a 16px gap row at every width (footer height 0).
- [ ] **(Sprint 6)** Heights other than 900px and real-device rendering were not covered by the TC-6.36 check, which was run as an automated headless Chromium substitute (user-approved 2026-10-15), not by a human. A person has not judged that Sprint 5 components "look unchanged"; do a quick manual glance (also covers the open TC-5.23 768px check).
- [ ] **(Sprint 6)** The TC-6.33 test cannot detect removal of the `alive.current` guard in `PortfolioDataProvider.refresh` (React 19 makes setState after unmount a no-op, so the mutant is behaviourally equivalent); consider dropping the guard or accepting it as defensive.
- [ ] **(Sprint 6)** No Playwright E2E for the manual trade flow (spec scoped Sprint 6 to component tests); cover it in the Sprint 10 suite. Accepted: a selected ticker is not cleared when removed from the watchlist (EC-6.12), and watchlist rows are not keyboard-selectable (out of scope per spec section 8; needs a scope decision if wanted).
- [ ] **(Sprint 7)** `chat/service.py` runs synchronous DB and provider work inside the `async def` handler (spec D2 sanctions it; sibling routes use a threadpool), which blocks the event loop during a chat turn and weakens the TC-7.42 concurrency test. Move the blocking work to a threadpool when convenient.
- [ ] **(Sprint 7)** An exception while building the portfolio context before the LLM call (provider or DB error) escapes as the framework's plain 500, not the uniform `{"error": ...}` body; the spec only pins a 502 for `LLMProviderError` and says unexpected exceptions propagate. User decision 2026-10-15: accept the plain 500 for v1; a uniform body would need a spec line (status and message text).
- [ ] **(Sprint 7)** No live-provider check: the strict `json_schema` response format via OpenRouter to Cerebras (spec A8) was only tested with patched `litellm.acompletion`. Run one manual smoke test with a real `OPENROUTER_API_KEY` before the Sprint 10 E2E suite relies on live mode.
- [ ] **(Sprint 7)** `backend/pyproject.toml` pins `litellm>=1.105.1` with an open upper bound and a large transitive lock (`uv.lock` +1715 lines); no vulnerability scanner (pip-audit, trivy, semgrep) ran in review. Scan and consider pinning before deployment (Sprint 9).
- [ ] **(Sprint 7)** No chat message-length cap and no LLM call timeout (spec A10/A14 accept both for v1); revisit if long inputs or a hung provider become a problem. Deployment needs `OPENROUTER_API_KEY` for live mode and `LLM_MOCK=true` for E2E (note for Sprint 9 packaging).
- [ ] **(Sprint 7)** `planning/specs/sprint-7.md` (D2, section 3.5, TC-7.37) still says `backend.db.connection` / `backend.chat.store._now_iso`; the code correctly uses `db.connection` / `chat.store`. Correct the spec text (same fix as the open Sprint 4 item for sprint-2/7 specs) so a future reader does not recreate a `backend.` alias.
- [x] **(Sprint 8)** Sprint 6's TC-6.41 (`frontend/components/chart/__tests__/package-deps.test.ts`) fails on `main` with no Sprint 8 change (`frontend/package.json` untouched), so the Sprint 8 gate TC-8.34 ("every Sprint 5/6 suite passes") is not literally met: the frontend suite is 162 of 163. The test checks a stale devDependencies baseline; fix or retire it (needs an owner). Also keeps Sprint 10's full-suite gate red until resolved. — _Resolved: the failure came from a stale local `main` (pre-Sprint 5) being picked as the baseline, not from Sprint 8. PR #31 removes the git-ref baseline diff so the test no longer depends on local refs._
- [ ] **(Sprint 8)** TC-8.33 (static-export test) builds in an isolated copy of `frontend/` instead of deleting `frontend/out` and building in place, because an in-place build raced the Sprint 5 TC-5.21 test. The reviewer accepted it as equivalent proof; revisit if the two tests are ever serialised.
- [ ] **(Sprint 8)** The 768px tablet-width check (FR-8.21) of the chat panel was not done; only jsdom and build checks ran, nothing in a real browser. The fixed 24rem dock overlays page content by design (A13). Do it with the Sprint 5 TC-5.23 and Sprint 6 TC-6.36 manual glance. Chat styling is provisional (hand-written `chat.module.css`, no `planning/ux` chat spec, contrast unverified): add a chat panel to `planning/ux/` or accept as is.
- [ ] **(Sprint 8)** Sprint 8 test ids use an `ai-` prefix because Sprint 6's shell test asserts no test id matches /chat/i; Sprint 10 Playwright selectors for the chat panel must use the `ai-` ids. After an AI action the other panels are not refreshed until reload (user decision 2026-10-10), which Sprint 10 E2E should expect.
- [ ] **(Sprint 9)** TC-9.31 uses `origin/main:backend/app/main.py` as its baseline and silently skips when that ref is unreadable (for example a shallow CI clone), so the "only two permitted `app/main.py` edits" guard does nothing there. Make it fail loudly or use a fixed baseline. User decision 2026-10-15: backlog.
- [ ] **(Sprint 9)** Windows scripts (`start_windows.ps1`/`stop_windows.ps1`) were verified statically only (pwsh parse, assumption A6) and native-Linux `--user` through a shim (A5); run both once on a real Windows host and a native Linux Docker host. Docker tests skip if an image or container named `trade-digital-assistant` already exists on the host; deleting and recreating the `db/` bind-mount source between runs breaks the next start on Docker Desktop (tests empty it instead).
- [ ] **(Sprint 9)** Security Low notes, spec-mandated and accepted for v1: `-p 8000:8000` publishes the unauthenticated API on all host interfaces (NFR-10); base images and `uv` are unpinned and the Node 20 tag is past end of life. Pin tags and move off Node 20 when the spec is next revisited. The Sprint 7 litellm vulnerability scan was not part of this review; run pip-audit/trivy before any hosted deployment.
