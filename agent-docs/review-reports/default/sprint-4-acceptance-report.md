---
sprint: 4
track: default
review_iteration: 2
generated_at: 2026-10-14
pr: 19
author: product-manager (sprintkit-review board)
---
# Sprint 4 Acceptance Report (PR #19)

Constitution: v1.0.0

## Verdict: Accept with conditions (rework of one test requested)

## Spec amendments (D6 / D17)
Consistent. sprint-4.md: all `backend.X` imports now `X`; no `backend.` dotted import remains in sprint-4.md. sprint-7.md: FR-7.5, TC-7.26, TC-7.44, section 3 and D10 now use `trading.validation` / `watchlist.service` / `trading` / `watchlist`. Remaining `backend.db.connection` and `backend.chat.store` in sprint-7 are acknowledged in D17 as out of scope. Cosmetic: D16/D17 were appended after the section-10 Coverage heading in sprint-7.md rather than in section 9 (non-blocking). Note for sprintkit-sync: the sprint.md Plan finding for TC-7.44 is now resolved and can be ticked.

## Acceptance
FR-4.1..4.21 / AC-4.* implemented and tested. Files stay within Touches. app/main.py: exactly one added line vs origin/main (`app.include_router(watchlist_router)`) plus its import. No second validation path.

## Constitution notes
- II: add_ticker/remove_ticker are the only mutation entry points; routes call them. `_resolve_provider` lazily imports `app.main` inside the function, so no import cycle at load (app.main -> watchlist.routes -> watchlist.service). Not a second code path. Caveat N2.
- IV: delete + position check in one transaction. V: no auth scaffolding. I: no unscoped features (optional `provider=` kwarg and `set_provider()` are engineering plumbing).

## Non-blocking concerns
- N1 Race (peer-review major 2, still partly open): add_ticker inserts the row, awaits, then calls `p.track()`; a concurrent `remove_ticker` that runs between them deletes the row and calls untrack (no-op), then add's track() leaves an orphan tracked ticker that Massive polls until restart. No data corruption; costs API quota only. Also `track()` failure is swallowed after commit while `untrack()` failure is not guarded.
- N2 `_resolve_provider` prefers module-global `_provider` (set by each route call) over `app.state`; a stale global from a previous app instance (tests, reload) would win over the live provider for Sprint 7 chat calls. Prefer app.state first, or have Sprint 7 pass `provider=` explicitly.
- N3 Service depends on the concrete `MassiveMarketDataProvider` and its private `_lookup` (spec-mandated, but an `isinstance` switch on a Protocol).
- N4 Massive endpoints (https://api.massive.com, `/v2/snapshot/locale/us/markets/stocks/tickers[/{t}]`, `apiKey` param, `lastTrade.p`/`day.c`/`prevDay.c` fields) are an unpinned assumption; PRD/spec say only "Massive REST API" and idea.md names Polygon.io. Verified only against fakes: do one manual run with a real key before relying on it. Not a blocker: spec leaves it to the engineer.
- N5 Lookup maps 5xx/network/401/403 to "could not be resolved" (only 429 mandated); no ticker length cap (security S1/S3).
- N6 Position-only tickers that become held via a trade (Sprint 3 path) are never `track()`ed in Massive mode, and a ticker sold to zero after watchlist removal is never untracked. Out of Sprint 4's Touches: plan finding for the sprint that owns trade-to-provider wiring (log in Non-blocking Review Backlog).
- N7 No-quote held-position policy: correctly left as an open question (C1).

## Blocking
- B1 TC-4.11 has no test carrying its ID/spec input (see test report).

## Iteration 2 (re-review of 26df0db)

Verdict: Accept. B1 resolved: TC-4.10 matches its spec steps; `test_tc_4_11_position_only_ticker_stays_tracked` matches TC-4.11 (positions row, no watchlist row, tracked set keeps AAPL), plus a remove_ticker-driven variant. N1-N4, N7 verified in code. Left open by agreement: N5 (unpinned Massive endpoints) and N6 (plan finding, sprint backlog).
