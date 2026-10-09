## US-16-1 | US-16 | technical-product-manager | 2026-10-09
Title: Add Sprint 3 as a dependency for the header's portfolio data
Decided by: agent
Supersedes: none
Posted: not posted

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
Posted: not posted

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
Posted: not posted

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
Posted: not posted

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
Posted: not posted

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
Posted: not posted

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
Posted: not posted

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
Posted: not posted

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
Posted: not posted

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
