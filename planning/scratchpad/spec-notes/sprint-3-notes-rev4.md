Constitution: v1.0.0 read




Checker: `check_spec.py - --plan planning/sprint.md --sprint 3` returned OK on the edited text. I applied the edits to the saved file's content in memory only and created no file. The final text above also carries the TC-3.55 sleep wording and the TC-3.53 and TC-3.54 rewrites, which differ slightly from the checked text in wording only. No ID was added, removed or renumbered.

Fixes made:
- S3-F14: TC-3.54 now uses StubMarket AAPL 100.00 and cash $5,000,000,000.00. The six buys cost $1,000.00, $1,000.00, $150.00, $1,000.00, $0.01 and $100,000,000.00, each well inside the cash left. 0.0001 x $100.00 = $0.01 passes FR-3.51. Tokens are unchanged (10, 10, 1.5, 10, 0.0001, 1000000). I listed the amount and cash after each buy. Total spend is $100,003,150.01, ending cash $4,899,996,849.99.
- S3-F15: TC-3.53 now has four numbered steps with the shares held at each (2, then 1, then 0). The steps are buy 2, unwatch, sell 1 (200 and a fill within one step), sell the last 1, wait two cycles, then buy 1. The buy is rejected with 400 "price is stale" while a `prices` row is still present.
- S3-F16:
  - (1) Section 3 says the route or `execute_trade` sets `conn.isolation_level = None` on its own connection, because Sprint 1's `connect()` does not set it and `backend/app/db/**` is not edited.
  - (2) Section 6 intro and TC-3.55 say tests overwrite `app.state.sleep` after entering the lifespan.
  - (3) A real D17 now sits in section 9 between D16 and D18, so numbering is continuous with no ID changed.
  - (4) Section 8 says the ADR price ceiling ($1,000,000.00) is not reachable in Sprint 3 and Sprint 4 enforces it.
- Lock line: section 3 and the execution order say the post-commit `set_tracked(compute_tracked(conn))` runs under the same lock as the Sprint 2 refresh task, or on the same event-loop thread if Sprint 2 documents that instead (recorded as D17).

Gaps:
- Q3 (D11, disabling Buy and Sell while a request is in flight) is still open with the user. Status stays `draft`.
- Sprint 2 gap: I could not find the S2-F15 rule in `planning/specs/sprint-2.md` as it is now saved. FR-2.51 and the app-wiring text show the refresh task calling `set_tracked(compute_tracked(conn))` with no lock named. The spec therefore says "same lock the Sprint 2 refresh task uses, or the same event-loop thread". The caller should confirm that Sprint 2 documents a lock or that assumption, otherwise D17's lock wording does not match Sprint 2.

Decisions:
- D17 (new). Title: trade-side connection mode and `set_tracked` serialisation. Decided by: agent, not user-confirmed.
  - Context: Sprint 1's `connect()` leaves `isolation_level` at the default, Sprint 3 must not edit `backend/app/db/**`, and Sprint 2's refresh task also calls `set_tracked(compute_tracked(conn))` every 0.5 s.
  - Decision: the route or `execute_trade` sets `conn.isolation_level = None` on its own connection, and the post-commit tracked-set call runs under the same lock as the Sprint 2 refresh task (or on the same event-loop thread if that is Sprint 2's documented assumption).
  - Example: a refresh computes {AAPL, ZZZ} from the DB, a sell of the last ZZZ share commits and calls `set_tracked({AAPL})`, then the stale refresh applies {AAPL, ZZZ}, so ZZZ is tradable again on an old tick. The lock prevents this ordering.
  - Why: manual `BEGIN IMMEDIATE` needs autocommit mode, and a stale refresh must not overwrite the trade's newer set.
  - Rejected: editing `connect()` (outside Touches) and relying on the 0.5 s refresh to correct the set (leaves a window for a trade on a remembered price).
  - Impact: FR-3.58, TC-3.55 and the execution order in section 3.
  - Dependencies: Sprint 2 FR-2.51, FR-2.52, S2-F15 and Sprint 1 FR-1.35.