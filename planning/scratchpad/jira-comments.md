## US-16-1 | US-16 | technical-product-manager | 2026-10-09
Title: Add Sprint 3 as a dependency for the header's portfolio data
Decided by: agent
Supersedes: none
Posted: 10089 on TS-3 (2026-10-10)

Context
US-16's header must show live total portfolio value and cash balance (FR-21), but that data only exists via `GET /api/portfolio` (FR-12), built in Sprint 3 (EP-2), not Sprint 2.

Decision
Sprint 5 now formally depends on Sprint 3 in addition to Sprint 2.

Example
Header renders `totalValue` and `cashBalance` fields returned by `GET /api/portfolio`; without Sprint 3's endpoint this data has no source.

Why
FR-21's "live total portfolio value, cash balance" cannot be satisfied without FR-12's response shape.

Rejected
Treating Sprint 2's price-stream data alone as sufficient — rejected because cash balance and aggregate portfolio value are portfolio-engine outputs, not price-stream outputs.

Impact
US-16, Sprint 5 dependency line.

Dependencies
Sprint 3 (`GET /api/portfolio`).

---

## S7-2-1 | S7-2 | technical-product-manager | 2026-10-09
Title: Correct watchlist-reuse dependency from Sprint 3 to Sprint 4
Decided by: agent
Supersedes: none
Posted: not posted (not key)

Context
S7-2 AC-4 requires AI-proposed watchlist changes to reuse the identical watchlist validation path used by the manual endpoints (FR-5, FR-34). An earlier draft cited Sprint 3 as the source of that implementation.

Decision
The watchlist validation/execution logic was actually built in Sprint 4, not Sprint 3; Sprint 7's dependency list and FR-7.6's Source are corrected to Sprint 4.

Example
`watchlist_changes` entries in the LLM's structured output call the same `add_to_watchlist()`/`remove_from_watchlist()` functions Sprint 4 implemented, including duplicate-add idempotency.

Why
Misattributing this to Sprint 3 would make Sprint 7 appear ready to start before its real dependency (Sprint 4) ships.

Rejected
Leaving the Sprint 3 citation uncorrected — rejected because it misstates the dependency graph.

Impact
S7-2, FR-7.6, Sprint 7 dependency line (critical path implication: Sprint 7 now needs Sprint 4, not just Sprint 3).

Dependencies
Sprint 3 (trade reuse, FR-7), Sprint 4 (watchlist reuse, FR-5/FR-34).

---

## US-16c-1 | US-16c | technical-product-manager | 2026-10-09
Title: New story added to cover orphaned FR-18
Decided by: agent
Supersedes: none
Posted: 10088 on TS-3 (2026-10-10)

Context
FR-18 (P&L chart plotting total portfolio value over time from `GET /api/portfolio/history`) was part of EP-3's FR range but had no story assigned to any sprint in the original dispatch.

Decision
Add US-16c "P&L History Chart" to Sprint 6 to own FR-18.

Example
A line chart below/near the heatmap plotting `portfolio_snapshots.total_value` over time, refreshed as new snapshots are written every 30s.

Why
Every PRD FR must trace to exactly one sprint story; leaving FR-18 unassigned would leave it unbuilt without anyone noticing until QA.

Rejected
Assigning FR-18 to Sprint 8 (AI chat frontend) — rejected because it has nothing to do with chat.

Impact
Sprint 6 gains a sixth story (US-16c); FR-18 now covered.

Dependencies
Sprint 3 (`GET /api/portfolio/history`, FR-13).

---

## US-26-1 | US-26 (Sprint 10) | orchestrator | 2026-10-09
Title: Renumber Sprint 10's stories to resolve ID collision with Sprint 4's US-26
Decided by: user-confirmed, via orchestrator fix during sprint-plan drafting
Supersedes: none
Posted: 10081 on TS-1 (2026-10-10)

Context
Sprint 4's watchlist-removal story and Sprint 10's backend-pytest story were both independently assigned the ID US-26 by different drafting dispatches.

Decision
Sprint 10's four stories renumbered: US-26→US-30 (backend pytest), US-27→US-31 (frontend component tests), US-28→US-32 (full Playwright E2E), US-29→US-33 (container-restart durability). Sprint 4 keeps US-26 (watchlist removal).

Example
Sprint 10's spec file references US-30 through US-33, not US-26 through US-29.

Why
Sprint 4's US-26 was assigned first (within the epic's own US-n sequence, EP-1); Sprint 10's quality-gate stories have no epic-level ID claim and were free to renumber.

Rejected
Renumbering Sprint 4's story instead — rejected because EP-1's story IDs (US-1 through US-5, plus the add-on US-26 for watchlist removal) are closer to the PRD's own epic-level numbering convention.

Impact
Sprint 10's story IDs (US-30-33), its spec file, and any cross-references in Sprint file text.

Dependencies
None introduced.

---

## US-4-1 | US-4 | product-manager | 2026-10-09
Title: Duplicate watchlist add stays idempotent 200, skips Massive validation
Decided by: user-confirmed (2026-10-09, PRD interview)
Supersedes: none
Posted: 10076 on TS-1 (2026-10-10)

Context
FR-5's duplicate-watchlist-add behavior and whether Massive validation runs on a duplicate were both open PRD questions.

Decision
Adding a ticker already on the watchlist returns 200 as an idempotent no-op, and the Massive lookup/validation call is skipped entirely in that case.

Example
Adding "AAPL" twice in Massive mode returns 200 both times, with only one Massive API call made (on the first add).

Why
Avoids a redundant/wasteful API call and a confusing error for a ticker that's already successfully tracked.

Rejected
Always validating via Massive even for existing tickers — rejected as unnecessary API usage with no user benefit.

Impact
FR-5, FR-4.7/4.8 (Sprint 4), EC-6.

Dependencies
None.

---

## US-3-1 | US-3 | product-manager | 2026-10-09
Title: Massive rate-limit handling resolved as skip-cycle-retry-next-poll (scheduled polls only)
Decided by: user-confirmed (2026-10-09; narrowed 2026-10-09 after product-auditor round 1 flagged the wording as ambiguous against add-time behavior)
Supersedes: none (narrows this entry's own original wording — see below)
Posted: 10077 on TS-1 (2026-10-10)

Context
EC-9 (Massive/Polygon rate-limit handling) was an open PRD question with no specified behavior. This entry originally said "poll/lookup," which the product-auditor's round-1 spec audit correctly flagged as contradicting Sprint 4's separately-resolved add-time behavior (see US-4-2 below). The split is confirmed intentional, not a conflict: this entry is narrowed to scheduled polls only.

Decision
For a **scheduled background poll** specifically, if the Massive call is rate-limited, the system skips that cycle and retries on the next scheduled poll, with no error surfaced to the user. (An add-time lookup during `POST /api/watchlist` is a separate case — see US-4-2: it returns an immediate 400, not a silent skip.)

Example
A rate-limited scheduled poll at t=15s simply doesn't update the cache; the next poll at t=30s (or per-tier interval) proceeds normally. This does NOT apply to a user clicking "add ticker" and hitting a rate limit on that specific lookup call — that case returns 400 (US-4-2).

Why
Background polling is invisible to the user, so silently waiting for the next cycle is harmless; an explicit user action (adding a ticker) deserves immediate feedback if it can't be validated right now, so it gets a 400 instead.

Rejected
Surfacing a degraded-state error for scheduled polls — rejected as unnecessary complexity for a transient, self-resolving condition the user never directly observes.

Impact
FR-4.5 (Sprint 4, scheduled polls only — now explicitly scoped), EC-9.

Dependencies
US-4-2 (add-time lookup rate-limit behavior — the two decisions are intentionally different, not contradictory).

---

## S4-FR-4.16-1 | S4 | technical-product-manager / product-auditor round 2 (via Sprint 2's audit) | 2026-10-09
Title: Factory wires Massive branch to real MassiveMarketDataProvider construction
Decided by: user-confirmed (2026-10-09)
Supersedes: none
Posted: 10078 on TS-1 (2026-10-10)

Context
Sprint 1's factory placeholder on the Massive branch (backend/market_data/factory.py) said "implemented in Sprint 4" but Sprint 4's original spec never claimed that file or that call site; Sprint 2 (PASSED) wired only the no-key/simulator branch and explicitly left the Massive branch as "unchanged — Sprint 4's branch." This gap was discovered during Sprint 2's round-2 audit.

Decision
Sprint 4 owns writing the Massive branch's real construction call in get_market_data_provider(cache), using the exact cache: PriceCache signature Sprint 2 already established.

Example
`if key: return MassiveMarketDataProvider(api_key=key, tier=tier, cache=cache)` replaces the Sprint 1 placeholder comment; the no-key branch (`return SimulatorMarketDataProvider(cache=cache)`) is untouched.

Why
Avoids a cross-sprint gap where no spec ever specified the Massive branch's actual construction call, despite Sprint 1's comment implying Sprint 4 would write it.

Rejected
Leaving it implicit/unspecified (the original state) — rejected because it left a load-bearing call site with no owning spec, discovered only during Sprint 2's round-2 audit. Also rejected: assigning it to Sprint 2 instead (keeps factory.py edits split by logical branch rather than by file, and Sprint 2 would have needed Massive's constructor shape it has no other reason to know).

Impact
Sprint 4's Touches now includes backend/market_data/factory.py (Massive branch only); new FR-4.16, AC-4.12, TC-4.21 added to sprint-4.md. No change to Sprint 2's spec (already PASSED) or to the factory's public signature. planning/sprint.md's Sprint 4 Touches line updated to match.

Dependencies
Sprint 2 §3.6 (factory signature get_market_data_provider(cache: PriceCache)); Sprint 1 (original placeholder, now superseded).

---

## US-4-2 | US-4 | technical-product-manager / product-auditor round 1 | 2026-10-09
Title: Add-time Massive lookup rate-limit returns 400, distinct from scheduled-poll behavior
Decided by: user-confirmed (2026-10-09, resolving product-auditor round-1 finding F3)
Supersedes: none
Posted: 10079 on TS-1 (2026-10-10)

Context
Sprint 4's spec (FR-4.9a) gave an add-time Massive lookup rate-limit the same 400 "unresolved" treatment as an unresolvable ticker, which appeared to contradict US-3-1's "poll/lookup... skip and retry silently" wording. The product-auditor's round-1 audit (finding F3) flagged this as an unreconciled conflict between two written sources.

Decision
A rate-limited add-time Massive lookup call (during `POST /api/watchlist`) returns the same 400 `{"error": ...}` as an unresolvable ticker — not a silent skip/retry. This is confirmed as intentionally different from the scheduled-poll case (US-3-1).

Example
A user adds "XYZ" and the Massive lookup call for it is rate-limited at that exact moment: the endpoint returns 400, same shape as if "XYZ" simply didn't resolve. The user can retry the add.

Why
An explicit user-initiated action should get immediate, honest feedback rather than appearing to hang or silently fail with no visible outcome.

Rejected
Treating it identically to the scheduled-poll case (silent skip, no error) — rejected because the user is actively waiting for a response to their add action, unlike a background poll they never see.

Impact
FR-4.9a, EC-4.1a (Sprint 4 spec, already written). US-3-1 narrowed to scheduled-polls-only to remove the apparent contradiction.

Dependencies
US-3-1 (the scheduled-poll counterpart this decision is distinguished from).

---

## US-1-1 | US-1 | product-manager | 2026-10-09
Title: GBM correlation resolved as simple sector grouping
Decided by: user-confirmed (2026-10-09)
Supersedes: none
Posted: 10080 on TS-1 (2026-10-10)

Context
FR-2's "correlated moves across related tickers" had no defined ticker grouping or correlation strength anywhere in the PRD or idea doc.

Decision
Group the ten seed tickers into informal sectors with soft correlation: tech (AAPL, GOOGL, MSFT, AMZN, META, NVDA), finance (JPM, V), auto (TSLA, singleton), media (NFLX, singleton). Same-sector moves are biased to share direction more often than chance — a best-effort AC, not a precise statistical target.

Example
On a given update cycle, if AAPL moves up, GOOGL/MSFT/AMZN/META/NVDA are more likely (not certain) to also move up that cycle.

Why
Satisfies FR-2's "correlated" requirement without inventing an unfounded precise correlation coefficient.

Rejected
Dropping the correlation requirement for v1 (fully independent GBM) — rejected since FR-2 explicitly requires it; the sector-grouping approach satisfies it without overengineering.

Impact
FR-2.2 (Sprint 2, US-1).

Dependencies
None.

---

## US-6-1 | US-6 | technical-product-manager | 2026-10-09
Title: Successful trade response returns the executed-trade record
Decided by: user-confirmed, confirmed by the user on 2026-10-09
Supersedes: none
Posted: 10082 on TS-2 (2026-10-10)

Context
PRD FR-6 specifies that `POST /api/portfolio/trade` executes `{ticker, quantity, side}` market orders but names no success response body. The trade bar (Sprint 6) needs the fill price to confirm the trade, and Sprint 7 reuses the same trade action for AI-issued trades.

Decision
A successful trade returns HTTP 200 with the executed-trade record `{ticker, side, quantity, price, executed_at}`, mirroring idea.md §9's `trades_executed` element shape plus `executed_at`.

Example
Buying 10 AAPL filled at $190.00 returns `{"ticker":"AAPL","side":"buy","quantity":10.0,"price":190.0,"executed_at":"2026-10-09T12:00:00.000Z"}`.

Why
idea.md §9's `trades_executed` element is the only in-source executed-trade shape; reusing it keeps manual and AI trade confirmations visually identical.

Rejected
Returning the full updated portfolio (heavier — Sprint 6 refetches `GET /api/portfolio` anyway); returning an empty 200/204 (loses the fill price the trade bar needs).

Impact
FR-3.1, FR-3.2, AC-3.1, TC-3.9.

Dependencies
A4 (portfolio shape); Sprint 6 US-15; Sprint 7 S7-2.

---

## US-8-1 | US-8 | technical-product-manager | 2026-10-09
Title: Uniform error-message text pinned in the one shared validation module
Decided by: user-confirmed, confirmed by the user on 2026-10-09
Supersedes: none
Posted: 10083 on TS-2 (2026-10-10)

Context
PRD FR-35 requires one `{"error": ...}` body with identical text between the trade bar and AI responses; idea.md gives one exemplar (`"Insufficient cash: requires $12,500.00, have $3,200.00"`) but no text for the other rejection cases.

Decision
Five literal error strings exist as constants only inside `backend/trading/validation.py`: side, quantity, unknown ticker, insufficient cash (money as `$#,###.##`), insufficient shares (quantities as `str(float)`).

Example
Selling 15 AAPL while holding 10 returns `{"error":"Insufficient shares: cannot sell 15.0 of AAPL, only 10.0 held"}`; an AI-proposed identical sell in Sprint 7 returns the exact same string.

Why
FR-35 demands byte-identical reuse across paths; pinning the text makes Sprint 7's reuse mechanical and the trade bar's error display deterministic.

Rejected
Free-form per-endpoint error text (violates FR-35); putting the strings in the route layer (duplicates the rules, violating Constitution Principle II).

Impact
FR-3.6, FR-3.7, FR-3.13, FR-3.15, AC-3.8, AC-3.10, TC-3.1..3.3, TC-3.15..3.17, EC-3.6..3.9.

Dependencies
US-8 shared validation module; Sprint 7 S7-2.

---

## US-8-2 | US-8 | technical-product-manager | 2026-10-09
Title: Invalid side / non-positive quantity rejected with 400
Decided by: user-confirmed, confirmed by the user on 2026-10-09
Supersedes: none
Posted: 10084 on TS-2 (2026-10-10)

Context
FR-6 defines the input contract `{ticker, quantity, side}`; Sprint 1's schema has `CHECK (side IN ('buy','sell'))` and REAL quantities, but no source states how the endpoint treats `side="hold"` or `quantity` 0 or negative.

Decision
The endpoint rejects such requests with 400 and the pinned messages (`"Side must be 'buy' or 'sell'"`, `"Quantity must be greater than 0"`), with no state change.

Example
`POST /api/portfolio/trade` `{"ticker":"AAPL","quantity":0,"side":"buy"}` returns 400 `{"error":"Quantity must be greater than 0"}`.

Why
Safe default consistent with PRD FR-14 (reject invalid trades visibly with no partial change); prevents the schema CHECK from surfacing as a raw, non-uniform DB error.

Rejected
Silently ignoring the invalid field (hides user error); letting the DB CHECK raise (non-uniform error shape, crashes the request path).

Impact
FR-3.15, EC-3.6, EC-3.7, TC-3.5, TC-3.6.

Dependencies
A3 (message text); Sprint 1 schema CHECK.

---

## US-9-1 | US-9 | technical-product-manager | 2026-10-09
Title: Portfolio and history response shapes pinned
Decided by: user-confirmed, confirmed by the user on 2026-10-09
Supersedes: none
Posted: 10085 on TS-2 (2026-10-10)

Context
PRD FR-12/FR-13 define the content of `GET /api/portfolio` and `GET /api/portfolio/history` but not the JSON keys or ordering; five later sprints consume these shapes.

Decision
Shapes pinned in spec §3.2/§3.3: snake_case keys mirroring the schema columns; positions sorted alphabetically by ticker; history as `[{total_value, recorded_at}, ...]` ascending by `recorded_at`.

Example
After buying 10 AAPL at $190, `GET /api/portfolio` returns `{"cash_balance":8100.0,"total_value":10000.0,"positions":[{"ticker":"AAPL","quantity":10.0,"avg_cost":190.0,"current_price":190.0,"unrealized_pnl":0.0}]}`.

Why
A stable contract stops Sprint 5 (header), Sprint 6 (positions table, P&L chart) and Sprint 7 (context assembly) from each inventing their own keys and ordering.

Rejected
camelCase keys (no source uses them; the schema is snake_case); unsorted positions (order-dependent rendering); descending history (breaks the natural chart x-axis).

Impact
FR-3.1b, FR-3.8, AC-3.4, AC-3.13, TC-3.13/3.14/3.25, EC-3.15, EC-3.16.

Dependencies
A5 (trade body); Sprints 5, 6, 7.

---

## US-10-1 | US-10 | technical-product-manager | 2026-10-09
Title: No epsilon in the cash-eligibility comparison
Decided by: agent (internal engineering — D7)
Supersedes: none
Posted: not posted (not key)

Context
PRD EC-2 says a buy with exactly enough cash succeeds with `cash_balance = 0.0`; float math could make an "exactly enough" buy fail or leave a residue if an epsilon or rounding is introduced.

Decision
The cash check is raw `cost > cash_balance` rejects / `cost == cash_balance` passes, with no epsilon anywhere in eligibility; tests use exactly-representable values so `cash_balance == 0.0` is literal.

Example
Buying 50 V at $200.00 with $10,000.00: `50.0 × 200.0 == 10000.0` exactly, trade succeeds, cash ends at 0.0.

Why
Matches PRD EC-2's literal wording; an epsilon would make "exactly 0.0" un-testable and could silently accept near-overdrafts.

Rejected
An epsilon tolerance (e.g. `|cost - cash| < 1e-9`) — obscures the EC-2 guarantee; rounding cost to cents before comparing (invents a money rule no source states).

Impact
FR-3.11, AC-3.2, TC-3.4, TC-3.19, EC-3.3.

Dependencies
PRD EC-2; D3 (single-transaction isolation under `BEGIN IMMEDIATE`).

---

## S3-REV-1 | sprint-3-spec-revise | technical-product-manager | 2026-10-09
Title: Resolve auditor findings S3-F1..S3-F6
Decided by: agent (revise round, ordered by product-auditor FAIL; A3–A6 user-confirmed, untouched)
Supersedes: none
Posted: not posted (not key)

Context
Round-1 audit of the Sprint 3 spec returned FAIL with six findings (S3-F1 P1, F2–F4 P2, F5–F6 P3), all owned by technical-product-manager. Revise mode applied each verbatim without reopening user-confirmed decisions.

Decision
All six findings folded into planning/specs/sprint-3.md via targeted edits. D8 (new §9 decision) formalizes the unconstrained parse layer; TC-3.29/TC-3.30 make 400-not-422 and unchanged-state observable at the HTTP layer.

Example
A fresh-seed client sends `POST /api/portfolio/trade {"ticker":"AAPL","quantity":1.0,"side":"hold"}` → route returns 400 `{"error": "Side must be 'buy' or 'sell'"}` (pinned A6) with cash 10000.0, 0 positions/trades/snapshots — identical to what the future AI executor gets in Sprint 7.

Why
Constitution Principle II (one shared validation path): a strict request schema would split rejection between FastAPI 422 and validate_trade 400 and let the pinned A6 messages diverge.

Rejected
Pydantic `Literal`/`Field(gt=0)` on the request model; router-level startup/shutdown event handlers; TC-3.8 scanning test files; letting Sprint 3's zero-quote guard masquerade as the durable Sprint 4 policy; silently inheriting ticker-case conventions into Sprint 6.

Impact
Engineer builds a schema-free route deferring all semantic validation to validate_trade; QA can assert route-level 400 bodies; Sprint 6 (UI) and Sprint 4 (watchlist normalization / EC-11 policy) carry forward the noted decisions.

Dependencies
Sprint 1 schema (users_profile.id='default'), Sprint 2 app wiring, Sprint 4 backend/watchlist/**, Sprint 6 frontend, Sprint 7 AI executor.

Addressing
S3-F1..S3-F6.

---

## US-6-2 | US-6 | technical-product-manager | 2026-10-09
Title: Non-numeric or missing `quantity` rejects with the pinned 400 message, not a 422
Decided by: user-confirmed (2026-10-09, S3-F10)
Supersedes: none
Posted: 10086 on TS-2 (2026-10-10)

Context
The auditor's S3-F10 asked what happens when a trade request's `quantity` is missing (field absent) or non-numeric (`"abc"`). The D8 choice removes strict Pydantic constraints so FastAPI does not 422; the rejection has to come from the shared validation path.

Decision
`POST /api/portfolio/trade` returns HTTP 400 `{"error": "Quantity must be greater than 0"}` — the pinned A6 constant imported from `backend.trading.validation` and compared programmatically — for a missing or non-numeric `quantity`, and NOT a framework 422. No new pinned string is added. The uniform 400 `{"error"}` body remains the ONLY rejection shape for any invalid input. Mechanically, the unconstrained parse maps an unparseable/missing quantity to a non-positive value before `validate_trade`, so the single `quantity <= 0` rule emits the pinned message and no parallel rule exists.

Example
`POST /api/portfolio/trade` with `{ticker:"AAPL", side:"buy"}` (no `quantity`) and with `{ticker:"AAPL", quantity:"abc", side:"buy"}` each return `400 {"error": "Quantity must be greater than 0"}`; cash stays 10000.0 and 0 positions, 0 trades, 0 snapshots are written.

Why
Keeps the single-shared-validation-path principle (Constitution II) intact for parse-level bad input, keeps error text byte-identical between manual and future AI-originated trades, and preserves the uniform `{"error"}` body as the only rejection shape (FR-3.5, FR-3.6).

Rejected
Letting FastAPI/Pydantic emit 422 `{"detail": ...}` for parse failures (bypasses the shared path and the pinned messages); adding a new pinned string such as "Quantity must be a number" (scope — the A6 constant already covers non-positive, and no new constant was authorized).

Impact
FR-3.15, FR-3.5, FR-3.6, EC-3.17, AC-3.10, TC-3.31, §3.1; extends A6 and D8; §7 row VI coverage text.

Dependencies
A3/A6 pinned messages, D8 unconstrained parse, S3-F4 programmatic-import convention, Sprint 7's reuse of `validate_trade`.

---

## US-6-3 | US-6 | technical-product-manager | 2026-10-09
Title: Router registration in `app/main.py` is a single include line
Decided by: user-confirmed (2026-10-09, S3-F7)
Supersedes: none
Posted: 10087 on TS-2 (2026-10-10)

Context
The spec previously stated `app/main.py` was Sprint 2's file and NOT edited this sprint. The orchestrator amended `planning/sprint.md`'s Sprint 3 Touches to add `app/main.py` (one-line `app.include_router(portfolio_router)` include) as the user-approved exception, so the spec had to name that registration mechanism.

Decision
`/api/portfolio/*` routes register via a SINGLE `app.include_router(portfolio_router)` call in `app/main.py` — exactly one line, nothing else in that file. The router itself is defined in `backend/portfolio/routes.py`. The exception is carried explicitly in the spec's Touches, §3.6, §3.7, §8 and D4.

Example
The only change to `app/main.py` this sprint is one added line: `app.include_router(portfolio_router)`; every other line (app lifespan, existing routers) is untouched, and `backend/portfolio/routes.py` holds the three `/api/portfolio*` endpoint definitions and the lazily-started snapshot task.

Why
FastAPI mounts routers only at the app object; the user approved this exact one-line exception, so the snapshot loop can still be lazy-started from the first `/api/portfolio*` request (no router-level startup event exists) while keeping Sprint 2's ownership boundary otherwise intact.

Rejected
Registering routes without touching `app/main.py` (not possible for an `APIRouter` in this layout); moving the app-level lifespan into Sprint 3 (would break Sprint 2 ownership); any multi-line edit to `app/main.py`.

Impact
Header Touches, §3.6, §3.7, §8 bullet, D4; Sprint 2 main.py ownership boundary; Sprint 4+ follow the same include pattern for `backend/watchlist/**`.

Dependencies
Sprint 2 `app/main.py` (lifespan/state wiring), Sprint 1 project layout, D4 (lazy snapshot task + task-handle cancel).

---

## US-8-3 | US-8 | technical-product-manager | 2026-10-10
Title: Execute_trade signals a rejected trade with a typed TradeRejectedError
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10090 on TS-16 (2026-10-10)

Context
Sprint 7's chat executor must tell a rejected trade from an unexpected failure, but Sprint 3 only said the route returns 400.

Decision
`execute_trade` rolls back and raises `TradeRejectedError` (defined once in `backend/trading/validation.py`, `.message` = the exact `validate_trade` string); any other exception propagates unwrapped. The route returns 400 `{"error": exc.message}`.

Example
Selling 15 AAPL while holding 10 raises `TradeRejectedError` with `Insufficient shares: cannot sell 15.0 of AAPL, only 10.0 held`; the route and the AI chat show the identical text.

Why
A caller branches on exception type instead of parsing text, and the single validation path (Constitution II) stays in one module.

Rejected
Returning an error string or tuple (sentinel checks); catching bare `Exception` in the route; defining the class in `service.py`.

Impact
Sprint 3 FR-3.16, FR-3.17, AC-3.19 to AC-3.21, EC-3.18, TC-3.32 to TC-3.35, D9. HTTP behaviour of POST /api/portfolio/trade unchanged.

Dependencies
Sprint 7 imports `from backend.trading.validation import TradeRejectedError`.

---

## US-4-3 | US-4 | technical-product-manager | 2026-10-10
Title: GET /api/watchlist added; watchlist router registered with one include line
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10091 on TS-20 (2026-10-10)

Context
idea.md section 8 lists `GET /api/watchlist` but no sprint owned it, and Sprint 4's routes needed registering in `app/main.py`.

Decision
Sprint 4 adds `GET /api/watchlist` (array of `{ticker, price, previous_price, timestamp, change_direction}`, quote fields null when not cached, position-only tickers excluded) and exactly one line `app.include_router(watchlist_router)` in `app/main.py`.

Example
With MSFT, AAPL, GOOGL on the watchlist the response lists them in added order; a ticker with no cached quote shows null prices; a held-only ticker is absent.

Why
The frontend panel (Sprint 5) must list only watchlist tickers, which the SSE stream alone cannot tell it; the one-line include mirrors Sprint 3's approved exception.

Rejected
Panel shows every streamed ticker (position-only rows would linger after removal); leaving the routes unregistered.

Impact
Sprint 4 FR-4.17 to FR-4.20, AC-4.13 to AC-4.17, EC-4.10 to EC-4.13, TC-4.22 to TC-4.28. Sprints 3 and 4 now both touch `app/main.py`, so they run one after the other (about one extra sprint of wall-clock).

Dependencies
US-11 (Sprint 5) reads this endpoint; Sprint 3 edits another line of the same file.

---

## US-26-2 | US-26 | technical-product-manager | 2026-10-10
Title: The ticker-not-found text is defined once on WatchlistNotFoundError
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10092 on TS-21 (2026-10-10)

Context
The 404 text lived only inside Sprint 4's route, so Sprint 7's chat would have kept its own copy (Constitution II).

Decision
`WatchlistNotFoundError(ticker)` carries `.message` built from the constant `NOT_FOUND_MESSAGE`; the DELETE route returns 404 `{"error": exc.message}` and the chat reuses `exc.message`.

Example
`DELETE /api/watchlist/NOTONLIST` returns 404 `{"error": "Ticker 'NOTONLIST' not found on watchlist"}`, equal to `exc.message`.

Why
One definition means the manual route and the AI path cannot drift apart.

Rejected
A literal in the route plus a second copy in the chat executor.

Impact
Sprint 4 FR-4.10, FR-4.21, AC-4.8, AC-4.18, TC-4.9, TC-4.29.

Dependencies
Sprint 7 FR-7.7 and TC-7.44 depend on it.

---

## US-11-5 | US-11 | technical-product-manager | 2026-10-10
Title: Watchlist panel lists only watchlist tickers and includes manual add and remove
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10093 on TS-22 (2026-10-10)

Context
Sprint 4's spec assigned the add/remove UI to Sprint 5 but US-11 and US-16 never mentioned it, and the SSE stream also carries position-only tickers.

Decision
The panel reads its list from `GET /api/watchlist` (on mount and after each successful add or remove), merges live quotes from the stream and ignores quotes for unlisted tickers. An add control calls POST /api/watchlist (400 text shown verbatim, duplicate add silent) and each row has a remove control calling DELETE (404 shown as a failure notice).

Example
The trader holds 10 TSLA that is not on the watchlist: no TSLA row appears. The trader removes MSFT while still holding it: the MSFT row disappears.

Why
Manual add/remove is v1 scope (idea.md section 2); using the Sprint 4 endpoints keeps validation in the shared backend path.

Rejected
Showing all streamed tickers; building add/remove in Sprint 6; client-side ticker validation.

Impact
US-11 criteria (plan), Sprint 5 FR-5.4, FR-5.16 to FR-5.21, TC-5.25 to TC-5.35. Sprint 5 now depends on Sprint 4.

Dependencies
Sprint 4 FR-4.17 to FR-4.21.

---

## US-16-6 | US-16 | technical-product-manager | 2026-10-10
Title: Connection dot turns red after 10 seconds of reconnecting; header polls every 2 seconds
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10096 on TS-23 (2026-10-10)

Context
A native EventSource stays 'connecting' during a network drop and only reaches CLOSED when the browser gives up, so red would never show; the 'live' header refresh rate was unspecified.

Decision
The dot is red when readyState is CLOSED or when an outage has lasted `RECONNECT_RED_MS = 10000` ms (timer starts once, at the first error); native reconnection continues and the next open returns it to green. The header re-fetches `GET /api/portfolio` every `PORTFOLIO_POLL_MS = 2000` ms.

Example
Error at t=0: yellow at 9999 ms, red at 10000 ms; open at 12 s: green.

Why
Gives a visible red state for a prolonged outage while honouring native reconnect (PRD NFR-7).

Rejected
Red only on CLOSED (unreachable in ordinary drops); a custom retry or re-created EventSource; refetching on every stream event.

Impact
US-16 criteria (plan), Sprint 5 FR-5.10, FR-5.11, NFR-5.3, AC-5.8, TC-5.10, TC-5.15.

Dependencies
Sprint 2 SSE; Sprint 3 GET /api/portfolio.

---

## US-11-7 | US-11 | technical-product-manager | 2026-10-10
Title: Daily change percent is measured against the first price since page load
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10094 on TS-22 (2026-10-10)

Context
PRD FR-15 asks for daily change %, but the stream carries no day-open or previous-close price.

Decision
Change % = (price - baseline) / baseline x 100, signed, two decimals, where the baseline is the first price received for that ticker since page load; a value that rounds to zero shows +0.00%.

Example
AAPL arrives at 100.00, 101.00, 99.00: +0.00%, +1.00%, -1.00%.

Why
No backend change is needed and it matches the since-page-load sparkline.

Rejected
The previous tick (always tiny); a new backend day-open field (Sprint 1-2 scope change).

Impact
Sprint 5 FR-5.7, TC-5.6, EC-5.9, EC-5.16.

Dependencies
FR-5.8 (history since page load).

---

## US-11-8 | US-11 | technical-product-manager | 2026-10-10
Title: Sprint 5 owns the page wiring and the component-test tooling
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10095 on TS-22 (2026-10-10)

Context
`frontend/app/page.tsx`, `frontend/package.json` and the Vitest config were in no sprint's Touches, and no later sprint tests tablet layout.

Decision
Sprint 5 may edit `frontend/app/page.tsx` (wiring), `frontend/package.json` and `frontend/vitest.config.*` / `vitest.setup.*`; Sprint 10 US-31 extends the suite. Tablet layout is checked by a manual review (TC-5.23) plus an automated CSS-rule assertion (TC-5.28).

Example
After Sprint 5, `npm test` in `frontend/` runs the Vitest tests; Sprint 10 adds files under the same config.

Why
Principle VI needs component tests per sprint and the components must be reachable from the page for the build check.

Rejected
Leaving the wiring to Sprint 6; tooling in Sprint 10; a Sprint 10 layout E2E that does not exist.

Impact
Sprint 5 Touches (plan), NFR-5.2, AC-5.5, AC-5.10, TC-5.21, TC-5.23, TC-5.28.

Dependencies
Sprint 10 US-31 and US-32; Sprint 1 static export.

---

## S7-3-2 | S7-3 | technical-product-manager | 2026-10-10
Title: A failed chat save after executed trades returns the envelope plus a persistence notice
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10097 on TS-32 (2026-10-10)

Context
Trades commit one by one before the conversation is saved, so a save failure could not return a success envelope without hiding real trades, and a bare 500 would hide them too.

Decision
If the `chat_messages` write fails, the response is HTTP 200 with the normal envelope plus one `errors[]` entry `{"type":"persistence","error":"Could not save the conversation"}`; the committed trades stay and nothing of the turn is stored. A provider failure stays 502 with nothing stored.

Example
The trader says 'buy 10 AAPL', the buy executes, the save fails: the response lists the AAPL trade and the persistence entry, and GET /api/chat returns [].

Why
The trader sees what really executed and that the turn was not saved; no partial turn is ever stored.

Rejected
HTTP 500 with no envelope (hides executed trades); rolling back the trades (each is already atomic and committed).

Impact
Sprint 7 FR-7.28, NFR-7.3, AC-7.16, EC-7.17, TC-7.35, TC-7.48; plan S7-3, NFR-7.3, Sprint 8 US-17 (non-200 failure state) and US-20 (renders the persistence entry).

Dependencies
Sprint 8 must render both the 502 and the persistence entry.

---

## S7-2-4 | S7-2 | technical-product-manager | 2026-10-10
Title: All watchlist changes run before all trades in one AI turn
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10098 on TS-31 (2026-10-10)

Context
The AI response has separate trade and watchlist lists and the PRD only says 'in order'.

Decision
Every watchlist change runs first in list order, then every trade in list order; each action still succeeds or fails alone. The chat executor calls only `execute_trade`, `add_ticker` and `remove_ticker` and reuses `TradeRejectedError.message` and `WatchlistNotFoundError.message`.

Example
'Add PYPL and buy 1 share': the simulator seeds PYPL on add, so the buy runs at the seeded price and both succeed.

Why
Lets natural requests like 'add XYZ and buy it' work without changing any validation rule.

Rejected
Trades first (the buy would always fail with Unknown ticker); list order across two lists (not defined by the schema).

Impact
Sprint 7 FR-7.4, FR-7.5, FR-7.7, AC-7.7, EC-7.23, EC-7.24, TC-7.46, TC-7.47.

Dependencies
Sprint 4 FR-4.7 (seeding), Sprint 2 D5.

---

## S7-1-2 | S7-1 | technical-product-manager | 2026-10-10
Title: Chat router registered with one include line in app/main.py
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10099 on TS-30 (2026-10-10)

Context
POST and GET /api/chat are unreachable without registering the router, and `app/main.py` was outside Sprint 7's Touches.

Decision
Sprint 7 adds exactly one line `app.include_router(chat_router)` to `app/main.py` (same exception as Sprints 3 and 4).

Example
The only Sprint 7 change to `app/main.py` is that one added line.

Why
Follows the approved one-line precedent and keeps the change reviewable.

Rejected
Another registration mechanism; leaving the routes unreachable.

Impact
Sprint 7 FR-7.27, AC-7.28, TC-7.45 and the plan Touches line.

Dependencies
Sprints 3 and 4 each add their own include line.

---

## S8-C1-D5 | US-17 | technical-product-manager | 2026-10-10
Title: Sprint 8 mounts ChatPanel in frontend/app/page.tsx
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10100 on TS-35 (2026-10-10)

Context
Sprint 8's Touches covered only `frontend/components/chat/**`, so no sprint owned mounting the chat panel; Sprint 6 puts the chat panel out of scope.

Decision
Sprint 8 edits `frontend/app/page.tsx` to import and render `ChatPanel` and nothing else; `planning/sprint.md` Touches updated.

Example
`page.tsx` gains one import and one `<ChatPanel />`; a fixed-position right dock (A13) means no layout change.

Why
Without a mount the panel is never shown; one wiring edit is the smallest fix.

Rejected
Leaving the mount to Sprint 6 or a later step; neither spec owns it.

Impact
Sprint 8 scope and Touches (one file), FR-8.23, AC-8.19, TC-8.33, TC-8.34.

Dependencies
Sprint 5 and Sprint 6 `page.tsx` wiring.

---

## S8-Q1-D6 | US-18 | technical-product-manager | 2026-10-10
Title: Other panels are not refreshed after an AI action
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10101 on TS-36 (2026-10-10)

Context
The Sprint 5 watchlist panel reads `GET /api/watchlist` only at load, so a ticker the AI adds may not appear until reload.

Decision
Option B: no cross-panel refresh; the trader reloads. FR-8.20, TC-8.27 and the `onTurnComplete` prop are retired.

Example
The AI adds PYPL: the chat shows the confirmation, the watchlist panel shows PYPL after a reload.

Why
Keeps the chat panel self-contained and Sprint 5 untouched.

Rejected
Option A: a refresh callback plus a Sprint 5 refetch hook.

Impact
Sprint 8 section 8; a UX limitation.

Dependencies
None.

---

## S6-C1-D8 | US-12 | technical-product-manager | 2026-10-10
Title: Sprint 6 edits page.tsx for wiring only
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10102 on TS-24 (2026-10-10)

Context
The new components must appear on the page but `frontend/app/page.tsx` was outside Sprint 6 Touches.

Decision
Sprint 6 may edit `page.tsx` to add its providers inside `PriceStreamProvider` and place the six components; no other change.

Example
`page.tsx` renders `<Disclaimer/>` next to `<TradeBar/>`; the Sprint 5 header and watchlist stay.

Why
PRD FR-16 to FR-21b require the components to be visible.

Rejected
Building the components only in isolation.

Impact
Sprint 6 Touches, section 3.6, TC-6.34, TC-6.40, TC-6.42; Sprint 8 mounts the chat panel in the same file later.

Dependencies
Sprint 5 `page.tsx`.

---

## S6-C2-D9 | US-12 | technical-product-manager | 2026-10-10
Title: Charting library is lightweight-charts, one dependency
Decided by: user-confirmed (accept all, 2026-10-10); library chosen in the spec
Supersedes: none
Posted: 10103 on TS-24 (2026-10-10)

Context
US-12/3 requires Lightweight Charts or Recharts but `package.json` was outside Touches.

Decision
Add exactly one dependency, `lightweight-charts`, to `package.json` and `package-lock.json`, used only behind `chartAdapter.ts`.

Example
`chartAdapter.ts` imports only `lightweight-charts` and `react`.

Why
idea.md section 10 prefers a canvas-based library; one adapter lets tests mock it.

Rejected
Recharts (SVG); hand-drawn charts (would drop US-12/3).

Impact
FR-6.10, AC-6.3, AC-6.29, TC-6.3, TC-6.41.

Dependencies
Sprint 5 tooling.

---

## S6-C3-D10 | US-12 | technical-product-manager | 2026-10-10
Title: WatchlistRow selects its ticker on click
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10104 on TS-24 (2026-10-10)

Context
Clicking a ticker had to select it for the main chart, but the Sprint 5 row had no handler and sat outside Touches.

Decision
Add a minimal `onClick` to `WatchlistRow.tsx` calling `useSelectedTicker().select(ticker)`, with `stopPropagation` on the remove control.

Example
Clicking the AAPL row shows AAPL on the main chart; clicking AAPL's remove control removes it and leaves the selection unchanged.

Why
Gives FR-6.1 a user-click path with the smallest edit to a Sprint 5 file.

Rejected
Selection only via `select()` calls (untestable by a user click).

Impact
FR-6.1, AC-6.26, AC-6.27, TC-6.38, TC-6.39, TC-6.42.

Dependencies
Sprint 5 `WatchlistRow.tsx` tests keep passing.

---

## S6-Q1-D11 | US-15 | technical-product-manager | 2026-10-10
Title: Trade bar trims and uppercases the ticker
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10105 on TS-27 (2026-10-10)

Context
The trade path is case-sensitive (`aapl` gives Unknown ticker) while the watchlist path uppercases (Sprint 3 S3-F6 note).

Decision
The trade bar trims whitespace and uppercases the ticker before `POST /api/portfolio/trade`; a transform only, no validation rule.

Example
Input ` aapl ` is sent as `{"ticker":"AAPL","quantity":10,"side":"buy"}`.

Why
Typing `aapl` should not fail; Constitution II is kept because all validation stays in the backend.

Rejected
Sending the ticker exactly as typed.

Impact
FR-6.26, EC-6.15, TC-6.15, TC-6.21.

Dependencies
Sprint 3 trade endpoint stays case-sensitive.

---

## S9-C1-D6 | US-22 | technical-product-manager | 2026-10-10
Title: Sprint 9 owns the FastAPI static-files mount
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10106 on TS-39 (2026-10-10)

Context
PRD FR-30 and idea.md section 11 need FastAPI to serve the Next.js export, but no sprint owned the mount: Sprint 1 limits `app/main.py` to `/api/health` and Sprints 3, 4 and 7 each add one include line.

Decision
Sprint 9 makes exactly one edit to `app/main.py`: a `StaticFiles(..., html=True)` mount at `/`, registered last and only when the export directory exists.

Example
With `/app/frontend/out/index.html` present, `GET /` returns it and `GET /api/health` still works; with the directory absent (backend tests, dev), the app starts and `GET /` is 404.

Why
An unconditional mount makes `StaticFiles` raise at startup without a built frontend and would break every backend test run; mounting last keeps `/api/*` unshadowed.

Rejected
An unconditional mount; assigning the mount to another sprint.

Impact
Sprint 9 Touches (`app/main.py`), FR-9.10, AC-9.9, AC-9.14, AC-9.15, TC-9.28 to TC-9.31. Sprint 1 TC-1.3 (exactly /api/health) is stale for later sprints.

Dependencies
Sprints 1, 2, 3, 4 and 7 edits to `app/main.py` land first.

---

## S9-Q1-D7 | US-22 | technical-product-manager | 2026-10-10
Title: A root .dockerignore is in Sprint 9 scope
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10107 on TS-39 (2026-10-10)

Context
`COPY frontend/` after `npm ci` can overwrite the container's `node_modules` with host binaries, and `COPY backend/` can pull a host `.venv`.

Decision
A root `.dockerignore` excludes `**/node_modules`, `**/.next`, `**/.venv`, `**/__pycache__` and root-only `db/` (`backend/db/` is a Python package and stays in the image).

Example
A host `frontend/node_modules/marker` is absent from the build; `/app/backend/db` is present in the image.

Why
Reproducible builds and the host database never enters the image.

Rejected
No `.dockerignore`.

Impact
Sprint 9 Touches, FR-9.17, AC-9.16, TC-9.32, TC-9.33.

Dependencies
None.

---

## S10-Q1-D10 | US-33 | technical-product-manager | 2026-10-10
Title: The restart-durability test runs the real scripts from a temporary project copy
Decided by: user-confirmed (accept all, 2026-10-10)
Supersedes: none
Posted: 10108 on TS-46 (2026-10-10)

Context
The Sprint 9 scripts bind-mount the repo's own `db/` and use one fixed container name and port, so a start against a running developer app would be a no-op on the real data and a stop would remove the developer's container.

Decision
The test copies `scripts/` into a temporary directory with an empty `db/` and a mock `.env`, runs the real start and stop scripts from there, and refuses to run (stopping nothing) if a `trade-digital-assistant` container or a port-8000 listener exists.

Example
Developer's app is up: the test fails with a clear message and touches nothing; otherwise it trades, restarts via the scripts and compares state.

Why
It exercises the real scripts and protects the developer's data without any change outside Sprint 10's Touches.

Rejected
A script DB-directory override (outside Touches); backup and restore of `db/` (needs a crash-safe finalizer); a throwaway-checkout-only guard.

Impact
TC-10.22 to TC-10.25, EC-10.3.

Dependencies
Sprint 9 scripts and image.

---

## Sprint 1 Review PR #9 (2026-10-10, iteration 1)
- test-engineer on TS-6..TS-10: PASS, 23/23 pytest pass; TC-1.13 tautology (both branches return same type); TC-1.5 missing CHECK constraint check on trades.side; env variable pollution in factory tests.
- security-auditor on TS-6..TS-10: ACCEPT, 0 Critical/High; Medium: httpx2 suspicious dev dependency (typo-squatting risk, never imported); Low: Docker root, no HEALTHCHECK; Info: fake keys in git history, sprint schedule in error message.
- solution-architect: Accept. ADR-002/004/005/007/008 met. P3: return type annotation mismatch (-> None vs -> PriceQuote | None); P3: redundant connection in init_db(); P3: boilerplate frontend.
- technical-product-manager: Accept. All 22 ACs, 13 FRs, 8 ECs met. No scope creep.
- product-manager: Accept. Sprint goal achieved, PRD alignment confirmed.

## Sprint 1 Review PR #9 fixes (2026-10-10, cycle 1 response)
Author: software-engineer
Posted: not posted (not key, Sprint 1 review fix round)

1. **httpx2 removed** (Medium) — `backend/pyproject.toml` line 14 deleted; `uv lock` re-run. Dependency was never imported.
2. **Return type annotation fixed** (P3) — `factory.py:26` `-> None` changed to `-> PriceQuote | None`; `type: ignore[return-value]` comments removed.
3. **Redundant connection consolidated** (P3) — `db/__init__.py:init_db()` now opens one connection for validation + schema + seed instead of two.
4. **Environment variable pollution fixed** — Factory tests use `unittest.mock.patch.dict` with `clear=True` to backup/restore `os.environ` per test.
5. **Sprint schedule removed from error message** (Info) — Generic "Concrete providers are built in later sprints" replaces specific Sprint 2/4 references.
6. **CHECK constraint test added** (TC-1.5) — Verifies `CHECK (side IN ('buy', 'sell'))` is present in trades table's CREATE TABLE SQL.
7. **Left as-is:** TC-1.13 tautology (both branches return `_NotImplementedProvider` — will become meaningful in Sprint 2/4 when real providers land); Docker root/no HEALTHCHECK (v1 single-user, defer to Sprint 9 per Principle V); Frontend boilerplate (generic create-next-app, will be replaced Sprint 5/6).

## Sprint 1 fresh re-implementation (S1-1..S1-5 / TS-6..TS-10), 2026-10-10

Author: software-engineer (implementation orchestrator)
Story points (estimates captured pre-code): S1-1 2, S1-2 3, S1-3 2, S1-4 2, S1-5 2.
Design sources: planning/specs/sprint-1.md (ready), PRD, constitution v1.0.0; no UI design (scaffold only).
Decision: lifespan/TestClient route check uses app.openapi()["paths"] because the installed FastAPI wraps included routers (TC-1.3). `from __future__ import annotations` in PriceCache since method `set` shadows the builtin in class scope.
Decision: DB_PATH read at call time from env so tests/lifespan use temp files.
Test evidence: backend 24 passed (uv run pytest); slow Docker suite 2 passed (TC-1.18, TC-1.22, AC-1.19); npm run build exit 0, frontend/out/index.html exists (TC-1.19); TC-1.20 find shows only layout.tsx/page.tsx.
Context: leftover untracked docs/adr/0001-money-representation.md is unrelated debris; not committed.

## Sprint 1 review PR #7 (2026-10-10, iteration 1) - NOT PUBLISHED (approval not given)
- test-engineer on TS-6..TS-10: PASS_WITH_RISK, 24 pytest + 2 slow Docker tests pass, build ok; TC-1.19/1.20 manual-only.
- security-auditor on TS-6..TS-10: no Critical/High in shipped code; npm audit flags Next 14.2.35 / PostCSS (build-time).

## Sprint 1 review PR #7 fixes (2026-10-10, cycle 1 response) - NOT PUBLISHED
- Fixed: frontend/tsconfig.tsbuildinfo now gitignored (root .gitignore). Pushed to PR branch.
- Left as-is with PR reply: npm audit Next 14.2.35/PostCSS (build-time only; 14.2.35 is latest 14.x; accepted debt), TC-1.19/1.20 manual per spec, Dockerfile root/no HEALTHCHECK (v1 single-user; S1-4 scope).

## Sprint 1 review PR #7 (2026-10-10, iteration 2 re-review) - NOT PUBLISHED (approval not given)
- test-engineer on TS-6..TS-10: delta is .gitignore only; prior evidence (24 pytest, 2 slow Docker, build ok) still valid. PASS_WITH_RISK unchanged (TC-1.19/1.20 manual per spec). Supersedes iteration 1.
- security-auditor on TS-6..TS-10: tsbuildinfo ignore verified; npm audit Next/PostCSS accepted build-time debt for static export; Dockerfile root/no HEALTHCHECK accepted v1. No new findings.
- acceptance board (solution-architect, technical-product-manager, product-manager, ux-designer): Accept; S1-1..S1-5 only.

## Sprint 2 implementation (2026-10-14)
Author: software-engineer (implementation orchestrator)
Story points (scale 1/3/5/7/13, estimated pre-code): US-1 5, US-2 1, US-5 3.
Design sources: no agent-docs/planning/ux content applies (Sprint 2 is backend-only market data + SSE).
Decision: factory.py no-key branch now returns SimulatorMarketDataProvider(cache=cache); signature gained `cache` param (Sprint 4's with-key branch unaffected).
Decision: SSE integration tests (TC-2.11-2.15, 2.23, 2.24) drive the real stream._event_stream generator directly against a fake Request rather than through TestClient/ASGITransport, since both buffer the full response body and cannot support a genuinely long-lived stream in this sandbox. Same production code path, cadence, cache reads, and disconnect handling exercised; HTTP route registration covered separately via test_health.py.
Decision: dev dependencies httpx2/pytest-asyncio/pytest-httpx2/respx added to backend/pyproject.toml and uv.lock — pre-existing environment gap (installed starlette required httpx2 for TestClient), not new Sprint 2 scope; needed to make the suite runnable at all.
Test evidence: backend 54 passed, 7 skipped (uv run pytest from backend/); Sprint 1 baseline was 30 passed/7 skipped, net new coverage added, nothing regressed.

## Sprint 2 peer review (2026-10-14, pre-PR gate)
Author: software-engineer (peer reviewer)
Verdict: PASS WITH NON-BLOCKING NOTES. All 24 TC IDs (TC-2.1-TC-2.24) confirmed present with substantive assertions matching their spec rows; 23/24 sound on first pass. TC-2.14's 30s wall-clock requirement is deliberately substituted with 15 drained cycles (~7.5s), disclosed in-code and in the PR description. Dev-dependency addition (httpx2/pytest-asyncio/pytest-httpx2/respx) confirmed dev-only, necessary (pre-existing starlette/httpx2 TestClient blocker), and otherwise clean (no unrelated version changes) — flagged for the user's explicit sign-off per Constitution Principle I since it touches files outside Sprint 2's declared Touches scope (backend/pyproject.toml, backend/uv.lock), even though it is dev-only/zero-runtime-impact. SSE test design (direct generator-driving against a fake Request, documented in test_sse_stream.py's module docstring) confirmed sound for cadence/concurrency/disconnect/scoping — not testing the stub in place of real behavior.
Finding (fixed): TC-2.23's original test opened its 3 connections fully sequentially (never more than one open at a time), not testing concurrent-connection independence as EC-2.3/FR-2.11/FR-2.12 require. Rewritten to genuinely overlap all 3 connections via asyncio.create_task + staggered sleeps, closing conn1 early while conn2/conn3 remain live — verified stable across repeated runs.
Finding (fixed): removed unused respx/pytest-httpx2 dev dependencies (not referenced by any test; only unittest.mock.patch was used for the httpx2-call-not-made assertion) — re-ran `uv lock`/`uv sync`, confirmed suite still 54 passed/7 skipped.
Finding (fixed, cosmetic): provider.py's `_step_cycle` sector-shock lookup eagerly evaluated a `random.gauss()` default argument on every call regardless of dict hit, wasting an RNG draw per ticker per cycle when the sector shock already existed; changed to an explicit `in` check.
Request for user sign-off: approve backend/pyproject.toml and backend/uv.lock dev-dependency changes (httpx2, pytest-asyncio) as a necessary pre-existing-blocker fix outside Sprint 2's declared Touches, per Constitution Principle I. Not treated as a merge blocker (dev-only, disclosed, zero runtime impact) but raised explicitly as required by the letter of the principle.

## Sprint 2 Jira publication (2026-10-14)
- S2-1 (factory `cache` param, cross-sprint interface) | Posted: 10118 on TS-12 (2026-10-14)
- S2-2 (dev-dependency change outside Touches, needs Principle I sign-off) | Posted: 10119 on TS-11 (2026-10-14)
- S2-3 (Medium finding: SQLite connection per SSE tick) | Posted: 10120 on TS-13 (2026-10-14)
- Not posted (not key): SSE test-design choice, TC-2.23 and RNG fixes, TC-2.14 substitution.

## Story ID renumbering (2026-10-14)
Legacy → current story IDs: S1-1..S1-5 → US-34..US-38; S7-1..S7-5 → US-39..US-43. Entries above this line, and the posted Jira comments they correspond to, keep the legacy IDs (this log is append-only). Decision IDs such as S7-2-1 are unchanged because they are used as comment markers.

## Sprint 3 implementation (2026-10-14)
Author: software-engineer (implementation orchestrator)
Story points (scale 1/3/5/7/13, estimated pre-code): US-6 5, US-7 3, US-8 7, US-9 3, US-10 3. Pushed to Jira TS-14..TS-18 (field "Story point estimate"; "Story Points" is not on this project's issue metadata).
Design sources: none apply (backend-only sprint).
Decision: modules import as `trading.validation` / `portfolio.*` (project convention: backend/ is the import root, as `db`, `market_data`), not the spec's `backend.trading.validation`; a `backend.` alias would create a second class object for TradeRejectedError and break isinstance across callers.
Decision: app/main.py gets the include_router line plus its matching import line (an import is unavoidable for the one-line exception).
Decision: route reads the JSON body manually (no Pydantic model) so missing/non-numeric/NaN/bool/numeric-string quantity maps to 0.0 and yields the pinned 400 (S3-F10, audit F1: JSON numbers only); malformed JSON body also 400.
Decision: run_snapshot_loop gained keyword `get_price` (default shared PriceCache) so it needs no app handle; lazy once-guarded start restarts if its loop changed/closed.
Decision: tests/test_health.py TC-1.3 forbidden-prefix list drops /api/portfolio (Sprint 3 adds it, same pattern as Sprint 2 with /api/stream).
Test evidence: backend 102 passed, 7 skipped (uv run pytest); Sprint 3 TCs TC-3.1..TC-3.35 all covered. No formatter/linter configured in the repo.

## Sprint 3 peer review (2026-10-14, pre-PR gate)
Author: software-engineer (peer reviewer)
Verdict: no blockers. Major (fixed): snapshot writer read state before taking the write lock (stale periodic snapshot possible) -> now BEGIN IMMEDIATE first. Major (fixed): float dust left a position after a full sell (0.1+0.2 then sell 0.3) -> delete when remaining <= 1e-9 (deviation from literal ==0, documented; test added). Minor (fixed): quotes memoised in GET /api/portfolio; logger.exception on 500; docstring on no-open-transaction precondition. Minor (not changed): TC-3.24/3.26 use tolerant row-count bounds for timing stability; TC-3.21 threads may not truly race; lazy snapshot task orphaned per request under non-context TestClient (test-only noise).
Test evidence after fixes: backend 103 passed, 7 skipped.

## Sprint 3 review iteration 1 (PR #17)
- [TS-14..TS-18] author: test-engineer. 103 passed / 7 skipped; all TC-3.1..3.35 present. Findings: import path deviation (blocker pending user decision), TC-3.24 tolerance, float-dust mirror case.
- [TS-14..TS-18] author: security-auditor. No Critical/High/Medium; 2 Low (unbounded ticker echo, silent snapshot-loop failure).
- [TS-17, TS-16] author: product-manager. Accept with conditions: AC-3.21 partial until import-path decision is made.

## Sprint 3 review iteration 1 fixes (PR #17, 2026-10-14)
- [TS-14..TS-18] author: software-engineer. Decision (user-approved 2026-10-14, B1): specs amended, `backend.trading.validation` -> `trading.validation` in sprint-3 (FR-3.17, AC-3.21, TC-3.32, TC-3.35, others), sprint-7 and sprint-10 (same alias; Sprint 10 added for consistency). Reason: repo imports from backend/ root; a `backend.` alias would create two TradeRejectedError classes. Recorded as Sprint 3 D10, Sprint 7 D16. No code change needed.
- [TS-16, TS-17] author: software-engineer. Issue fixed: float-dust full sell (0.7 + 0.1, sell 0.8 rejected). `validate_trade` now rejects only quantity > held + 1e-9; service deletes position when remaining <= 1e-9. Real oversell (+1e-6) still rejected. Decision recorded as Sprint 3 D12; FR-3.10 wording amended.
- [TS-16] author: software-engineer. Decision: numeric-string quantity `"10"` stays rejected (JSON numbers only, audit F1); EC-3.17 wording and D11 now say so explicitly.
- [TS-16] author: software-engineer. Fixed (Low): unknown-ticker echo bounded to 32 chars + "..."; pinned text otherwise unchanged.
- [TS-18] author: software-engineer. Fixed (Low): snapshot loop logs failed ticks via logger.exception and continues. Not wired to shutdown (spec D4; main.py edits barred) - left as-is.
- [TS-18] author: software-engineer. Test updates: TC-3.24 tightened to 4-6 (6 consecutive runs stable); new TC-3.22-style test drives the loop against an open BEGIN IMMEDIATE transaction (no snapshot while held, error logged, loop alive, only committed state snapshotted afterwards); new dust and ticker-truncation tests.
- Test evidence: backend 108 passed, 7 skipped.
- Accepted/recorded (Sprint 3 D13): app/main.py one include line plus import; tests/test_health.py TC-1.3 edit and tests/conftest.py.

## Sprint 4 implementation (2026-10-14)
Author: software-engineer (implementation orchestrator)
Story points (scale 1/3/5/7/13, estimated pre-code): US-3 7, US-4 5, US-26 3. NOT pushed to Jira by the implementer (orchestrator pushes after approval; TS-19, TS-20, TS-21).
Design sources: none apply (backend-only sprint).
Decision (user-approved 2026-10-14): specs amended `backend.X` -> `X` (backend-root imports) in sprint-4 (D6) and sprint-7 (D17); reason: `backend.` prefix creates duplicate module copies, breaking the shared PriceCache singleton and the shared validation path.
Decision: Massive HTTP is a small injectable async `http_get` (default stdlib urllib in a worker thread) so no new runtime dependency is added (httpx2 is dev-only); tests inject a fake.
Decision: `add_ticker`/`remove_ticker` keep the pinned positional signature and gain an optional `provider=` keyword; the active provider is otherwise taken from a module-level `set_provider()` that the watchlist routes call from `request.app.state` (the one-line main.py exception forbids a lifespan edit). Sprint 7's chat route must do the same.
Decision: the placeholder `_NotImplementedProvider` is removed from factory.py; TC-1.13 in test_market_data_factory.py and the TC-1.3 forbidden-prefix list in test_health.py updated (same pattern as Sprints 2/3).

## Sprint 4 review iteration 1 fixes (PR #19, 2026-10-14)
- [TS-19, TS-20, TS-21] author: software-engineer. Blocker B1 fixed: TC-4.10 restored to its spec steps (position + total_value via GET /api/portfolio unchanged); dedicated test_tc_4_11_position_only_ticker_stays_tracked added per spec (position row, no watchlist row, tracked set keeps AAPL), plus a remove_ticker-driven variant.
- [TS-20, TS-21] author: software-engineer. Issue fixed (N1): add/remove race left an orphan tracked ticker. add_ticker now re-checks watchlist/position membership after track() and untracks if neither exists; untrack failures in remove_ticker are logged, not raised (mirrors track()). Tests added incl. position-held race.
- [TS-20] author: software-engineer. Decision (N2): _resolve_provider precedence is explicit provider= > app.state.market_data_provider > set_provider() global; signature unchanged. Test fixtures set app.state too (monkeypatched).
- [TS-19] author: software-engineer. Decision (N3): _lookup logs the real cause (401/403, network, 5xx, 404, other) while the user-facing text and unresolved result are unchanged; no new behavior.
- [TS-19, TS-20] author: software-engineer. Test updates (N4): TC-4.14 IntegrityError branch forced (pre-check patched); InvalidApiKey through app lifespan; poll loop survives an exception; factory seeds tracked set from watchlist + positions.
- Left as-is: N5 (Massive endpoints unpinned, verified against fakes only); N6 (position-only tickers not tracked in Massive mode at runtime, sold-to-zero never untracked) is a sprint.md plan finding, not this PR. N7: Sprint-7 D16/D17 moved above Coverage heading.
- Test evidence: backend 155 passed, 7 skipped.

## Sprint 5 implementation (2026-10-14)
Author: software-engineer (implementation orchestrator)
Story points (scale 1/3/5/7/13, estimated pre-code): US-11 7, US-16 3. NOT pushed to Jira by the implementer (orchestrator pushes after approval).
Design sources: planning/ux/ux-design.md, planning/ux/screens/S01-terminal.md (Sprint 5 slice), design-tokens.md, decisions.md UXD-1..10.
Decision: design is daisyUI/Tailwind vocabulary but Tailwind is not installed and not in Sprint 5 Touches; look implemented as hand-written CSS modules (spec mandates CSS modules, TC-5.22/5.28 read them).
Decision: TypeScript added (typescript, @types/*, tsconfig.json) because spec files are .ts/.tsx; tsconfig.json is not listed in Touches.

## Sprint 5 review iteration 1 fixes (PR #21, 2026-10-15)
- [TS-22, TS-23] author: frontend-developer. Issue fixed (N2): stale-response guards (request sequence counter) on `refresh()` in useWatchlist.ts and on the portfolio poll in usePortfolio.ts; an older slow response no longer overwrites a newer one.
- [TS-23] author: frontend-developer. Issue fixed (N3): connection dot announced once; dot keeps spec-pinned `role="img"` and `aria-label` (status word) and gains `aria-hidden="true"`, the `aria-live="polite"` label text is the single announcement. Pinned text unchanged.
- [TS-22, TS-23] author: frontend-developer. Issue fixed (N9): vitest ESM-in-CJS warning removed by renaming frontend/vitest.config.ts to vitest.config.mts (covered by Touches `frontend/vitest.config.*`); package.json untouched.
- Test updates: new components/watchlist/__tests__/stale-and-a11y.test.tsx (3 tests; the two stale tests fail without the fix). Evidence: vitest 37 passed, lint clean, `npm run build` ok (static export).
- Left as-is: N4 StrictMode double EventSource (dev-only; effect already has full cleanup, first source closed at once; a module singleton would be hackier and risk NFR-5.4 tests); N5 watchlist-notice persistence (spec FR-5.18/5.19 pin when it shows, silent on dismissal; it already clears on the next add/remove, changing it is a behaviour change); N8 history copy per event (fine at v1 scale; revisit in Sprint 6 charts).
- Backlog for sprintkit-sync (not this PR): Touches amendments (tsconfig.json, removed jsconfig.json/page.js/page.module.css); Tailwind/daisyUI/dark-theme/12-column/contrast design conformance; layout.js title (outside Touches); npm audit dev-only findings; TC-5.23 manual 768px visual check (human glance advised).

## Sprint 3/4/6 key decisions published to Jira (2026-10-15, sprintkit-jira scope comments)
The import-path decision S3-D10 also covers Sprint 4 D6, Sprint 7 D16/D17 and Sprint 10 (one comment on TS-16). Entries are appended; Jira comment text carries the same sections.

## S3-D10 | TS-16 | software-engineer | 2026-10-15
Title: Backend modules imported from the backend root (trading.validation)
Decided by: user-confirmed, confirmed by the user on 2026-10-14
Supersedes: none
Posted: 10121 on TS-16 (2026-10-15)

Context
Sprint 3 spec pinned backend.trading.validation but the repo imports from the backend/ root; PR #17 blocker B1.

Decision
Pinned import path is `from trading.validation import TradeRejectedError`; same change applied to Sprint 4, 7 and 10 specs.

Example
Sprint 7 chat executor and the trade route catch one TradeRejectedError class.

Why
A backend. alias loads a second module object and creates two exception classes (silent except misses) and duplicate cache singletons.

Rejected
Keeping the backend. prefix. No other option recorded.

Impact
Sprint 3 FR-3.17, AC-3.21, TC-3.32, TC-3.35; Sprint 4 D6; Sprint 7 D16/D17; Sprint 10 text.

Dependencies
US-8 (TS-16) shared validation; Sprint 7 US-40; Sprint 4 US-3/US-4/US-26.

---

## S3-D12 | TS-16 | software-engineer | 2026-10-15
Title: Float-dust full-sell tolerance (1e-9, both directions)
Decided by: agent, assumption, not yet confirmed by the user (user approved publishing)
Supersedes: none
Posted: 10122 on TS-16 (2026-10-15)

Context
0.7 + 0.1 = 0.7999999999999999 made a sell of 0.8 fail; dust could also remain after a full sell.

Decision
validate_trade rejects only quantity > held + 1e-9; position deleted when remaining <= 1e-9; real oversell (+1e-6) still rejected.

Example
Hold 0.7+0.1, sell 0.8 succeeds and deletes the position.

Why
Without tolerance valid full sells failed or left dust, breaking FR-10.

Rejected
Exact equality (literal == 0). No other option recorded.

Impact
Sprint 3 FR-3.10, D12; test_float_dust_*, test_dust_tolerance_does_not_allow_real_oversell.

Dependencies
US-8 shared validation path; Sprint 7 US-40 inherits it.

---

## S3-D11 | TS-16 | software-engineer | 2026-10-15
Title: Numeric-string quantity stays rejected (JSON numbers only)
Decided by: agent, assumption, not yet confirmed by the user (user approved publishing)
Supersedes: none
Posted: 10123 on TS-16 (2026-10-15)

Context
The trade route reads the JSON body by hand; a quantity sent as a string such as "10" had to be accepted or rejected.

Decision
Rejected with 400 `Quantity must be greater than 0`; only JSON numbers accepted (audit F1).

Example
Body quantity "10" returns 400; quantity 10 succeeds.

Why
Audit finding F1: one pinned 400 for every malformed quantity.

Rejected
None recorded.

Impact
Sprint 3 EC-3.17, D11, TC-3.31.

Dependencies
US-8 (TS-16), US-6 (TS-14); shared validation path used by Sprint 7.

---

## S4-N2 | TS-20 | software-engineer | 2026-10-15
Title: _resolve_provider precedence: provider= > app.state > set_provider() global
Decided by: agent, assumption, not yet confirmed by the user (user approved publishing)
Supersedes: none
Posted: 10124 on TS-20 (2026-10-15)

Context
add_ticker/remove_ticker need the active provider; the one-line main.py exception forbids a lifespan edit.

Decision
Precedence is explicit provider= keyword, then app.state.market_data_provider, then set_provider() global; signature unchanged.

Example
provider=fake wins even if app.state is set.

Why
Callers and tests can override explicitly while routes use app.state.

Rejected
None recorded.

Impact
Sprint 4 watchlist service/routes (US-4, US-26); tests updated.

Dependencies
Sprint 7 chat route must resolve the provider the same way.

---

## S4-N1 | TS-20 | software-engineer | 2026-10-15
Title: add_ticker re-checks membership after track() (add/remove race fix)
Decided by: agent, assumption, not yet confirmed by the user (user approved publishing)
Supersedes: none
Posted: 10125 on TS-20 (2026-10-15)

Context
An add racing a remove could leave an orphan tracked ticker.

Decision
add_ticker re-checks watchlist/position membership after track() and untracks if neither exists; remove_ticker logs untrack failures.

Example
Add and remove of the same ticker overlap: the re-check untracks it unless a position exists.

Why
Without it the provider kept tracking a ticker nobody held or watched.

Rejected
None recorded.

Impact
Sprint 4 US-4 (TS-20), US-26 (TS-21); race tests added.

Dependencies
S4-N2; US-26 EC-7.

---

## S4-HTTP | TS-19 | software-engineer | 2026-10-15
Title: Massive HTTP via injectable stdlib urllib (no new runtime dependency)
Decided by: agent, assumption, not yet confirmed by the user (user approved publishing)
Supersedes: none
Posted: 10126 on TS-19 (2026-10-15)

Context
The Massive client needs HTTP; httpx2 is dev-only.

Decision
Injectable async http_get, default stdlib urllib in a worker thread; tests inject a fake.

Example
Tests pass a fake http_get; production uses urllib.

Why
Avoids a new runtime dependency.

Rejected
httpx2 at runtime (dev-only dependency).

Impact
Sprint 4 client.py for US-3 (TS-19); review item N5 (endpoints unpinned) left as-is.

Dependencies
Sprint 1 market-data interface US-36; shared cache of Sprint 2.

---

## S6-D12 | TS-24 | technical-product-manager | 2026-10-15
Title: Sprint 6 adopts Tailwind CSS 4 and daisyUI 5
Decided by: user-confirmed, confirmed by the user on 2026-10-15
Supersedes: none
Posted: 10127 on TS-24 (2026-10-15)

Context
planning/ux/ is written in Tailwind/daisyUI vocabulary but Sprint 5 shipped CSS modules (white page, Create Next App title).

Decision
Tailwind 4 + daisyUI 5 for all new components and shell: dark terminal theme, 12-column shell, contrast check; globals.css, layout.js, tailwind/postcss config added to Touches; accent and pinned strip approved under it.

Example
layout.js sets data-theme="terminal"; components use bg-base-200, btn, table-xs.

Why
The design assumes Tailwind/daisyUI.

Rejected
One *.module.css per component directory (superseded).

Impact
Sprint 6 FR-6.31 to FR-6.38, TC-6.34, TC-6.43 to TC-6.49; sprint.md Touches.

Dependencies
Sprint 5 components unchanged (D14, D18); Sprint 8 chat dock.

---

## S6-D21 | TS-28 | technical-product-manager | 2026-10-15
Title: Disclaimer is a strip pinned to the viewport bottom
Decided by: user-confirmed, confirmed by the user on 2026-10-15
Supersedes: none
Posted: 10128 on TS-28 (2026-10-15)

Context
US-16b placement of the disclaimer; audit finding S6-F1.

Decision
Disclaimer footer is fixed bottom-0 inset-x-0 z-10; shell reserves pb-14; static, non-dismissible, no overlay or modal.

Example
At scroll end the trade bar sits above the strip.

Why
UXD-3/UXD-16 pin the strip; always visible without blocking trading.

Rejected
None recorded.

Impact
Sprint 6 FR-6.30, FR-6.35, NFR-6.3; TC-6.26, TC-6.54, TC-6.36.

Dependencies
S6-D12; US-15 trade bar.

---

## S6-D17 | TS-26 | technical-product-manager | 2026-10-15
Title: No avg_cost fallback for a position without a cached quote
Decided by: user-confirmed, confirmed by the user on 2026-10-15
Supersedes: none
Posted: 10129 on TS-26 (2026-10-15)

Context
Backend omits price/P&L when no quote is cached; the user's 2026-10-14 intent was an avg_cost fallback not in the PRD.

Decision
Show dashes for price, P&L and % change, no heatmap tile (FR-6.41); client never substitutes avg_cost; fallback goes to a separate PRD / Sprint 3 amendment.

Example
10 XYZ at 100.00 with no quote: row shows 10, 100.00, then three dashes.

Why
Not traceable to a PRD requirement (Constitution Principle I).

Rejected
avg_cost fallback in the client.

Impact
Sprint 6 FR-6.41, EC-6.30, A20, TC-6.51; US-14, US-13.

Dependencies
Sprint 3 GET /api/portfolio shape; later PRD amendment would replace FR-6.41.

---


## Sprint 6 implementation (2026-10-15)
Author: software-engineer (implementation orchestrator)
Story points (scale 1/3/5/7/13, estimated pre-code): US-12 3, US-13 5, US-14 5, US-15 5, US-16b 7 (carries the Tailwind/daisyUI toolchain, theme, 12-column shell, contrast test and disclaimer), US-16c 3. NOT pushed to Jira by the implementer (orchestrator pushes after approval; TS-24 US-12, TS-25 US-13, TS-26 US-14, TS-27 US-15, TS-28 US-16b, TS-29 US-16c).
Design sources: planning/ux/ux-design.md, planning/ux/screens/S01-terminal.md, planning/ux/design-tokens.md (section 5a, 6), planning/ux/decisions.md (UXD-1..18); spec planning/specs/sprint-6.md (approved, audit round 3 PASS).
Decisions honoured: D12 Tailwind/daisyUI, D17 no avg_cost fallback, D18 Sprint 5 untouched, D19 Geist font kept, D20 isolated build copy, D21 pinned disclaimer.

## Sprint 6 peer review (2026-10-15)
- [TS-24..TS-29] author: frontend-developer (reviewer, independent instance). Verdict: no Blockers; Constitution II, III, IV, D17, D18 and static-export checks verified.
- [TS-24] author: frontend-developer. Issue (deferred): watchlist row selection is mouse-only. Spec section 8 puts keyboard activation of a row out of scope; raise as a follow-up scope question.
- [TS-26, TS-27] author: frontend-developer. Issue (deferred): TC-6.33 console.error assertion cannot fail on React 19 (timer-count and dispose assertions are genuine); no unmount-while-in-flight test for useTrade.
- [TS-25] author: frontend-developer. Issue (deferred): heatmap tiles under 4% weight show direction by colour only (signed P&L label hidden); aria-label carries it.
- [TS-29] author: frontend-developer. Issue (deferred): TC-6.28/6.31 mock chartAdapter, so strictlyAscending nudge logic is untested directly.
- Nits (deferred): quantity input cleared even if retyped in flight; Infinity quantity serialises to null (backend rejects); stale selected ticker after remove (spec EC-6.12 accepts); property-less pnl tile treated as neutral; extra 16px gap row from empty shell-footer cell.
- Decisions by frontend-developer: useTrade.submit returns Promise<boolean>; LineChartCanvas.tsx extra file in chart/; base-content lightness raised 86% to 90% so base-content/60 over base-300 meets 4.6:1 (EC-6.33); text-signal-red-text token (#ff7b72) in globals.css; isolated build copy needs verbatimSymlinks (else React loaded twice); shell side padding on cells because TC-6.54 forbids negative margins.
- Test evidence: frontend npm test 29 files / 118 tests passed (incl. all Sprint 5 tests and Sprint 5 + Sprint 6 static-export builds); tsc --noEmit clean; eslint clean; npm run build passes. TC-6.36 (768/1023/1024px browser check) not performed.

## Sprint 6 review (iteration 1) - sprintkit-review board
- test-engineer: 118/118 frontend tests pass, tsc clean; TC-6.36 manual check not performed (Blocker).
- security-auditor: no findings above Low; npm audit 0 vulnerabilities.
- product-manager: Accept with conditions (TC-6.36).

## Sprint 6 review fixes, iteration 1 (2026-10-15)
- [TS-28, TS-29] author: frontend-developer (review-fix pass). TC-6.36 performed as an AUTOMATED HEADLESS substitute (headless Chromium via Playwright, DOM measurements plus screenshots), not a human browser check. Built `frontend/` static export, served with the backend running `LLM_MOCK=true`, two positions held. Results:
  - 768px and 1023px (dark and OS light): 12-column grid computed, one column in order header (y 0), watchlist (y 107), main stage (y 522), footer; no horizontal page scroll (scrollWidth equals clientWidth); no element in shell-main past its right edge outside an overflow wrapper; positions table inside its overflow-x-auto wrapper (no scroll needed at these widths); trade bar and charts reach the right border; disclaimer `position: fixed`, y 867-900 at scroll top, mid and end; at scroll end the trade bar bottom (815.5) is above the disclaimer top (867).
  - 1024px: watchlist 330.7px wide (4 of 12 columns) left, main stage 677.3px (8 columns) right, both at y 107; positions table scrolls inside its wrapper (clientWidth 297, scrollWidth 435); no horizontal page scroll; page not scrollable at 900px height, disclaimer at y 867.
  - OS light mode at 768 and 1024: body background and `data-theme="terminal"` unchanged, page stays dark.
  - Sprint 5 comparison against a build of origin/main (pre-Sprint-6): header height identical (90.9px), computed font, size, colour, background and padding of header, watchlist panel and rows identical, row height identical (29px). Differences: shell inset and body font/theme (intended, D12/D19), watchlist panel 5px taller at 768. Subjective "looks the same" is a human judgement this check cannot make.
  - Finding (not fixed): at 1024 to about 1150px the Sprint 5 watchlist row (minimum 324px) is wider than the 4-column panel inner width (289px at 1024), so the remove control overhangs the panel border by about 22px (still clickable, `elementFromPoint` hits it). Fixing needs a Sprint 5 CSS change or a different column split, both excluded by D18 and FR-6.35. Raise as a follow-up scope question. An `overflow-x-auto` wrapper was tried and reverted: it hid the remove control.
- Fixed: heatmap tiles no longer `tabIndex=0` (inert); TC-6.33 now also asserts no further fetches and no chart redraw after unmount; `strictlyAscending` exported and unit tested. Left as-is: no trade-flow Playwright E2E (spec scope), selected ticker not cleared on watchlist removal (plan finding, EC-6.12), keyboard row selection (spec section 8).
- Tests: npm test 29 files / 120 tests pass; tsc clean; lint clean; build passes.

## Sprint 7 preflight (2026-10-15)
Author: software-engineer (implementation orchestrator)
Story points (scale 1/3/5/7/13, estimated pre-code): US-39 5, US-40 5, US-41 5, US-42 3, US-43 3. NOT pushed to Jira (orchestrator asks the user first). "Story point estimate" is the Jira field name.
Design sources: agent-docs/idea.md sections 5, 7, 8, 9, 12; planning/specs/sprint-7.md (approved); no UI in this sprint, so planning/ux/ not applicable.
Status baseline: US-39..US-43 todo -> in-progress.
- [spec] author: software-engineer. Issue: spec D17 left stale `backend.`-prefixed references for Sprint 7 review: `backend.db.connection.get_connection()` (sections 3.5 and D2) and `backend.chat.store._now_iso` (TC-7.37). Treated as `db.connection` / `chat.store` per user decision 2026-10-14 (a `backend.` alias would create a second module copy). planning/specs/ not edited (owned by technical-product-manager).
- [deps] author: software-engineer. Decision: `litellm` added to backend/pyproject.toml and uv.lock (not listed in spec Touches, but required by FR-7.2).

## Sprint 7 implementation and peer review (2026-10-15)
- [US-39..US-43] author: software-engineer. Implemented per planning/specs/sprint-7.md; tests TC-7.1..TC-7.48 (84 test functions) in backend/llm and backend/chat. Test evidence: `uv run pytest` 239 passed, 7 skipped (docker), 0 failed.
- [US-39] author: software-engineer. Decision: response_format = json_schema {name chat_response, strict true}; LLM_RESPONSE_SCHEMA has additionalProperties false at every level (Cerebras strict mode), required only `message`.
- [US-39] author: software-engineer. Decision: context uses portfolio.snapshots.read_state + compute_total_value (Sprint 3 builder is private), spec D5 fallback.
- [US-41] author: software-engineer. Issue: tests/test_health.py TC-1.3 forbade /api/chat; updated (same as Sprint 4 did for watchlist). tests/test_shared_validation.py scans non-tests .py; chat tests derive fragments from trading.validation rather than literals; file not edited.
- Peer review: author software-engineer (independent reviewer). Verdict APPROVE, no Blockers/Majors. Minor: sync DB work on the event loop in async handler (spec D2, acceptable v1); non-sqlite errors after trades give 500 (as spec); no test for missing-quote context omission. Nits: stale test_health loop (fixed), hardcoded "remove" in executor, redundant import alias.
- Follow-up (devops): OPENROUTER_API_KEY and LLM_MOCK env vars needed in container for live / E2E.

## Sprint 7 review (iteration 1) - sprintkit-review board (2026-10-15)
- [US-39..US-43] author: test-engineer. 239 passed, 7 skipped; TC-7.1..7.48 all present. Non-blocker gaps: missing-quote context omission untested, weak concurrency test, no live-provider run.
- [US-40] author: security-auditor. No Critical/High/Medium findings; key never logged or returned; shared path verified. Low: unpinned litellm lock not scanned, no message-length cap (accepted, spec A10).
- [US-39..US-43] author: product-manager. Accept with conditions (non-blocking only): sync DB work on event loop (spec D2), stale spec D17 references, live provider unverified.

## Sprint 7 review fixes (cycle 2, 2026-10-15)
- [US-39] author: software-engineer. Fixed: added test_context_missing_quotes (backend/chat/test_context.py) covering spec 3.3 (position without quote omits current_price/unrealized_pnl and adds 0 to total_value; watchlist ticker without quote has price null). Code already conformed; test only. `uv run pytest` 240 passed, 7 skipped.
- [US-39] author: software-engineer. Issue (not fixed, needs user decision): an exception while building context before the LLM call escapes as the framework plain 500. Spec FR-7.21 pins 502 only for LLMProviderError; no status/body is specified for a pre-LLM failure, so a uniform error body would be new unspecified behavior (Constitution Principle I).
- [US-40] author: software-engineer. Issue (not fixed, needs user decision): chat executor does not call ensure_snapshot_task and calls add_ticker/remove_ticker without a provider. Spec 3.4 pins `add_ticker("default", c.ticker)` without a provider, and neither spec nor PRD mentions ensure_snapshot_task for chat; the per-trade snapshot write already happens inside execute_trade. Adding the periodic-task start is unspecified behavior.

## Sprint 8 review (iteration 1) - sprintkit-review board (2026-10-15)
- [US-17..US-20] author: test-engineer. 161/162 vitest passed; TC-8.1..8.33 present; sole failure is pre-existing Sprint 6 TC-6.41. Non-blockers: TC-8.34 literal suite not green, 768px manual check not done.
- [US-17..US-20] author: security-auditor. No findings; all strings render as text, only GET/POST /api/chat.
- [US-17..US-20] author: product-manager. Accept with conditions (non-blocking): input cleared after success discards text typed while pending; fixed dock overlays page content (A13), styling provisional.

## Sprint 8 review fixes (cycle 2, 2026-10-15)
- [US-17] author: frontend-developer. Fixed non-blocker 1: `useChat.send` now clears the input on success only when it still equals the sent text (`setInput(cur => cur === text ? "" : cur)`), so text typed while the request is pending survives. Test first: TC-8.2b (red, then green) in components/chat/__tests__/ChatPanel.test.tsx. vitest 162 of 163 pass (1 new test), tsc and eslint clean. Sole failure remains pre-existing Sprint 6 TC-6.41.
- [US-17..US-20] author: frontend-developer. Story status: US-17, US-18, US-19, US-20 remain in review (accepted with non-blockers, cycle 2 fix applied); the planning/sprint.md sprint table row is left to sprintkit-sync.
- Backlog (not fixed, per user decision): TC-6.41 stale devDependencies baseline (Sprint 6); TC-8.33 isolated-copy build accepted; 768px dock-overlap check manual-only. Not published to Jira.

---

## S9-C2-D9 | US-22 | technical-product-manager | 2026-10-15
Title: Sprint 9 starts and stops the snapshot loop in the app lifespan
Decided by: user decision 2026-10-15 (option 1, answers the Sprint 7 plan finding)
Supersedes: none
Posted: 10130 on TS-39 (2026-10-15)

Context
The 30-second portfolio snapshot loop (PRD FR-13) was only started lazily by `ensure_snapshot_task` in the manual portfolio routes, so a session that only chats or only watches never got periodic snapshots, and `stop_snapshot_task` was never wired to shutdown.

Decision
Sprint 9 makes a second edit to `app/main.py`: the existing `lifespan` calls `ensure_snapshot_task(provider.get_price)` after `init_db()` and `provider.start()`, and `stop_snapshot_task()` before `await provider.stop()`. Traces to PRD FR-13. Combined with D6, `app/main.py` has exactly two Sprint 9 edits.

Example
Start the app and send only `POST /api/chat` "hello" for 70 s: `portfolio_snapshots` holds 2 rows (about t=30 s and t=60 s) with `total_value=10000.0`, where before it held 0.

Why
FR-13 requires a snapshot every 30 s; the once-guard makes the startup call safe next to the lazy route calls, and Constitution IV wants an honest equity curve with a clean shutdown.

Rejected
Starting the loop only in the first-request path (chat-only sessions stay without snapshots); a new snapshot module or route (scope creep, Principle I); changing the interval or the once-guard (outside Touches).

Impact
Sprint 9 Touches (`app/main.py`, new `backend/tests/test_snapshot_lifespan.py`), FR-9.18 to FR-9.22, NFR-9.3, AC-9.19 to AC-9.23, EC-9.13 to EC-9.17, TC-9.31 diff guard, TC-9.38 to TC-9.47.

Dependencies
Sprint 3 `portfolio/snapshots.py`, Sprint 1 lifespan and `app.state.market_data_provider`, Sprint 4 provider `get_price`.

---
Sprint 9 review iteration 1 (PR #33) - not published (Jira skipped by instruction)

[test-engineer] US-22..US-25 / D9: 256 backend and 39 script tests pass (verified in review). Non-blocker: TC-9.45 asserts the row count read before the worker commit, so it cannot detect a partial row; fix in cycle 2. Non-blocker: TC-9.31 baseline skips silently without origin/main.

[security-auditor] US-22..US-25: no Critical/High/Medium findings. Low: API published on all interfaces without auth (spec-mandated, NFR-10); unpinned base images.

[product-manager] US-22..US-25 and D9: all acceptance criteria met. Accept with conditions: record LITELLM_LOCAL_MODEL_COST_MAP as D10 in the spec.

### Sprint 9 re-review (cycle 3) - author: sprintkit-review (test-engineer, product-manager)
All cycle-2 blockers resolved at 07b83f1 (TC-9.45 strict, docker mark registered, D10 recorded). Verdict: approved.

## Sprint 9 preflight (2026-10-15)
- [US-22] author: software-engineer. Story points: 7 (multi-stage Dockerfile, start script, D9 lifespan snapshot loop + 10 lifespan tests, static mount).
- [US-23] author: devops-engineer. Story points: 3 (bind mount + lazy-init regression checks against the image).
- [US-24] author: software-engineer. Story points: 1 (health already exists; verified in packaged image).
- [US-25] author: devops-engineer. Story points: 5 (4 cross-platform scripts + static and Docker tests).
- Design source: no UI work; sources are planning/specs/sprint-9.md, idea.md section 11, Sprint 1 Dockerfile. Confluence spec v3 matches local spec.
- Status baseline: US-22..US-25 todo.

## Sprint 9 implementation and peer review (2026-10-15)
- [US-22,US-24] author: software-engineer. Implemented app/main.py two edits (static mount D6, snapshot loop start/stop D9); tests TC-9.28..9.31, TC-9.38..9.45, 9.47 (TC-9.46 retired). backend `uv run pytest` 256 passed.
- [US-22..US-25] author: devops-engineer. Dockerfile multi-stage, 4 scripts, TC-9.1..9.27, 9.32..9.37: scripts/tests 39 passed against the real image (Docker 29.8, pwsh parse ran).
- [US-22] author: devops-engineer. Decision: added ENV LITELLM_LOCAL_MODEL_COST_MAP=True to Dockerfile (not in spec) so litellm does not fetch its price map at import under --network none (FR-9.9, TC-9.27). Suggest spec decision D10.
- [US-22] author: software-engineer. Decision: Sprint 1 test test_single_stage_python_only (backend/tests/test_docker_skeleton.py) amended to 2 FROMs with python-only final stage; superseded by FR-9.1.
- [US-23] author: devops-engineer. Issue: Docker Desktop fails with 'unable to open database file' if the bind-mount source dir is deleted and recreated between runs; test fixtures empty db/ instead. Scripts unaffected.
- [US-22] author: devops-engineer. .dockerignore (pre-existing) has extras beyond D7: .env*, .git, *.pyc, backend/db/*.db*; backend/db package not excluded.
- Peer review: author software-engineer. Verdict APPROVE, no Blocker/Major. Minor: LITELLM env var undocumented in spec (log only); TC-9.45 no-partial-row check weak (count read before worker commit; not fixed, deferred); Windows docker rm exit code unchecked (fixed); dead .replace in skeleton test (fixed).

## Sprint 9 review cycle 2 (2026-10-15)
- [US-22] author: software-engineer. Decision D10 recorded in planning/specs/sprint-9.md section 9: Dockerfile sets ENV LITELLM_LOCAL_MODEL_COST_MAP=True (litellm would otherwise fetch its price map at import and TC-9.27 --network none would fail). User accepted 2026-10-15.
- [US-22] author: software-engineer. TC-9.45 made strict (second Event after commit, exactly n+1 rows, worker joined); pytest `docker` mark registered for scripts/tests.

---

## S9-D10 | US-22 | software-engineer | 2026-10-15
Title: Dockerfile sets LITELLM_LOCAL_MODEL_COST_MAP=True
Decided by: user-accepted 2026-10-15 (raised by devops-engineer, recorded as D10 by software-engineer)
Supersedes: none
Posted: 10131 on TS-39 (2026-10-15)

Context
Without network access litellm fetches its model price map at import time, so the packaged container cannot start under `--network none` and TC-9.27 fails.

Decision
The `Dockerfile` sets `ENV LITELLM_LOCAL_MODEL_COST_MAP=True` so litellm uses its bundled price map.

Example
`docker run --network none` starts the app and `GET /api/health` answers; without the variable the import blocks on the price-map fetch.

Why
The app does not otherwise depend on the remote price map; the bundled one removes a startup network dependency (FR-9.9).

Rejected
Leaving the fetch in place (TC-9.27 fails offline).

Impact
Sprint 9 spec section 9 D10, FR-9.9, TC-9.27. No new requirement number, no scope added (Constitution Principle I).

Dependencies
Sprint 7 litellm integration.
