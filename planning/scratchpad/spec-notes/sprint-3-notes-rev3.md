Constitution: v1.0.0 read




Checker: `check_spec.py` returned OK on this exact text. No file was created or modified.

How each finding was handled
- S3-F9 (P0): `avg_cost_cents` no longer appears anywhere in the spec. TC-3.1 expects `avg_cost_e8` 10000000000; TC-3.23(b) and EC-3.18 expect 10000666667. "Stored data", D7, A7 and the weighted-average paragraph now name `avg_cost_e8` (and `avg_cost TEXT` under a Decimal ADR). Old D17 is deleted; the D-numbering skips 17 on purpose, so no other ID moved. Quantity is shown as 100000 in 10^-4 share units in TC-3.1 to match Sprint 1. The weighted-average numerator is stated as computed outside SQLite (Sprint 1 FR-1.32).
- S3-F10 (USER, open): D11 is kept as an agent decision, marked "PENDING USER CONFIRMATION", with a new open question Q3 in section 9. Status is `draft`. EC-3.24, TC-3.11 and the TradeTicket text still say "pending user confirmation, Q3".
- S3-F11: the "user-confirmed 2026-10-04" tags were removed from A10 (refined part only; its first sentence stays user-confirmed as an accepted default), A12, FR-3.25, FR-3.54, FR-3.55, FR-3.56 and FR-3.57. They are now agent decisions D18 (ticks argument, FR-3.25), D19 (P&L marker from the unrounded sign, FR-3.54/55, A10 second sentence), D20 (quantity message order, FR-3.57, A12) and D21 (ticker error mapping, FR-3.56). The Sources line now lists as user-confirmed only S3-F2 (Touches), S3-F4 (tradable only with a live price) and the accepted defaults A1 to A9 and A11. The old header "Confirmed assumptions" is now "Assumptions", saying which are confirmed. I left Q1 and Q2 (FR-3.51 to FR-3.53) as user-confirmed because they were not in your list; say so if they should be relabelled too.
- S3-F12 (P2): new FR-3.59 and D23, AC-3.32, EC-3.40, TC-3.57. Section 3, usePortfolio (it now reacts to `lastEvent` from `usePriceStreamContext()`), TradeTicket, the page mounting (inside Sprint 2's single provider, no second one), the "Depends on" line, TC-3.18 and TC-3.25 were changed. The section 6 preamble says every component test renders inside `PriceStreamProvider` with the Sprint 2 `FakeEventSource`, because the hook throws outside it.
- S3-F13 (P3): NFR-3.11 is added to the changed-rows list in the section 2 preamble. The "all NFR rows are as in sprint.md" sentence now reads "All other NFR rows".
- Sprint 2 round-2 alignment: the tracked set comes from `compute_tracked(conn)` in `backend/app/market/tracked.py` (D14). New FR-3.58 and D22: `execute_trade` calls `market.set_tracked(compute_tracked(conn))` after every committed trade (so `ai_confirmed` trades are covered), and a failure of that call is logged and swallowed. The execution order in section 3 now ends with commit, `_fault_hook("after_commit")`, `set_tracked`, return. `app.state.db_path`, `app.state.settings` (Sprint 1) and `app.state.market_source` (Sprint 2) are named in section 3 and D15. Tests inject `create_app(tmp_db, tmp_static, market_source=stub)`. D15's "Sprint 3 adds the line if absent" is gone.
- New test and criteria rows for the "sell last share of an unwatched ticker, then buy immediately: 400 price is stale" case: TC-3.55 (with AC-3.31 and EC-3.38), plus TC-3.56 and EC-3.39 for a failing `set_tracked`. The `TrackedMarket` fixture now implements `set_tracked` and returns ticks only for the last set it was given. `StubMarket` also implements `set_tracked`, because `execute_trade` now calls it.

Other alignment fix beyond the brief
- The old spec said the trade connection sets `PRAGMA busy_timeout`. Sprint 1 FR-1.35 says `connect()` keeps the sqlite3 default 5 s and no other timeout is set. Section 3 now follows Sprint 1.

New IDs: FR-3.58, FR-3.59, AC-3.31, AC-3.32, EC-3.38 to EC-3.40, TC-3.55 to TC-3.57, Q3, D18 to D23. Every existing ID is kept.

## Gaps (remaining)
- Q3 (USER): D11, Buy and Sell disabled while a request is in flight, has no PRD source. Recommended answer A: keep it as an implementation detail, not a PRD requirement. Status stays `draft` until answered. When the user answers: A keeps everything and lets Status go to `ready`; B also needs a PRD change; C removes the disabled state, EC-3.24 and the double-click step of TC-3.11.
- Not user-confirmed, so they stay agent decisions in section 9: D18 to D23 (and the second sentence of A10, and A12). The caller may ask the user about them; none blocks `ready`, because they are D-items and not Q or C items.
- Sprint 2 round-2 decisions D14, D15 and D17 are themselves marked "not yet confirmed" in sprint-2.md. FR-3.58, FR-3.59, D14 and D15 here depend on them. If the user changes them, those rows and TC-3.55 to TC-3.57 change with them.

Decisions:

## US-8 (execute function) | D22 set_tracked after commit | decided by agent
Title: Shared trade function refreshes the tracked set after every commit
Decided by: agent, assumption, not yet confirmed
Context: Sprint 2 now provides `compute_tracked(conn)` and says Sprint 3 should call `set_tracked` right after a committed trade, so a ticker whose last share was just sold and which is not on the watchlist leaves `latest()` at once. Without that call, the old price would still be available for up to one refresh, and an immediate buy would fill on it.
Decision: `execute_trade` calls `market.set_tracked(compute_tracked(conn))` after every committed trade, whether manual or `ai_confirmed`. A rejected trade does not call it. If the call raises after the commit, it is logged without secrets and swallowed, and the response stays 200 with the trade kept.
Example: The learner holds 1 share of ZZZ and has not watched it. They sell it (200, cash +$50.00), and at once try to buy ZZZ 1. The sell removed ZZZ from the tracked set, so the buy returns 400 "price is stale" and cash stays as it was after the sell. If `set_tracked` had raised, the sell would still be 200 and the trade would still be in the log.
Why: The rule from Sprint 2 and PRD FR-4 is that an unwatched, unheld ticker is not tradable. Putting the call in the shared function covers Sprint 5 Confirm without extra work. The trade is already durable, so a helper failure must not turn it into an error the learner might retry (which could create a second trade).
Rejected: Calling it in the route only (Sprint 5 Confirm would miss it). Letting the failure surface as a 500 (the learner could retry and trade twice). Waiting for Sprint 2's 0.5 s refresh (leaves a window where a remembered price is used).
Impact: FR-3.58, AC-3.31, EC-3.38, EC-3.39, TC-3.55, TC-3.56, TC-3.21 step 4; US-12/2 (S3-US12/2), US-9/4 (S3-US9/4).
Dependencies: Sprint 2 FR-2.51, D14; FR-3.30 and A4 (user-confirmed S3-F4); Sprint 5 Confirm reuses `execute_trade`.

## US-8 (positions column) | avg_cost_e8 naming | decided by agent
Title: Average cost is read and written as `avg_cost_e8` only
Decided by: agent, assumption, not yet confirmed (follows Sprint 1 FR-1.31 and its ADR; the ADR itself is pending Sprint 1)
Context: Sprint 3's earlier text expected a column `avg_cost_cents`, while Sprint 1 now defines `avg_cost_e8 INTEGER NOT NULL` and says `avg_cost_cents` must not exist. The old D17 (write both columns) contradicted that.
Decision: All Sprint 3 text and tests use `positions.avg_cost_e8` (dollars x 10^8). Under a Decimal money ADR the column would be `avg_cost TEXT`. D17 is deleted. The weighted average is computed in Python integers or Decimal, outside SQLite.
Example: Buy 1 @ $100.00 then 2 @ $100.01. The stored `avg_cost_e8` is 10000666667 (100.00666667), the API shows avg_cost "100.01", and P&L at $101.00 for 3 shares is $2.98. After the first buy alone, TC-3.1 expects `avg_cost_e8` 10000000000.
Why: Sprint 1 owns the schema and has fixed the column name; one name means the engineer's tests and Sprint 2's fixtures (which already insert `avg_cost_e8`) agree.
Rejected: Keeping a second `avg_cost_cents` column (Sprint 1 forbids it and it drops 6 decimals). Storing the average as a float (breaks Constitution IV).
Impact: TC-3.1, TC-3.23, EC-3.18, A7, "Stored data", "Weighted average on buy", D7, section 8; FR-3.3, FR-3.32, NFR-3.1.
Dependencies: Sprint 1 FR-1.31, FR-1.32, D9; Sprint 2 TC-2.18 and TC-2.46 fixtures; Constitution IV.

## US-10 (shared stream) | D23 one price stream for the page | decided by agent
Title: Trade ticket and positions table share the page's single price stream
Decided by: agent, assumption, not yet confirmed
Context: Sprint 2 now exports `PriceStreamProvider` and `usePriceStreamContext()` and mounts the provider once in the page, so the page has one `EventSource`. The Sprint 3 text still said the ticket used `usePriceStream` and the positions table "listens to a price event".
Decision: `TradeTicket`, `PositionsTable` and `usePortfolio` read `ticks` and `lastEvent` only through `usePriceStreamContext()` and never call `usePriceStream` or open an `EventSource`. The page mounts them inside the existing provider and adds no second one.
Example: With the table and the ticket both open, one `FakeEventSource` exists. An AAPL event updates `lastEvent`, and the positions table refetches `/api/portfolio`, while the ticket shows "no price" only for a ticker missing from `ticks`. Rendering either component outside the provider throws an error naming `PriceStreamProvider`.
Why: One stream means the table, the ticket and the watchlist all show the same price, and the learner never sees two prices for the same ticker.
Rejected: Each component opening its own stream (extra connections, possible disagreement). Passing ticks through props from the page (more wiring for no benefit).
Impact: FR-3.59, AC-3.32, EC-3.40, TC-3.18, TC-3.25, TC-3.57; US-10/2 (S3-US10/2), US-9/4 (S3-US9/4).
Dependencies: Sprint 2 FR-2.54, FR-2.55, D17; FR-3.34, NFR-3.10.

## US-9 (agent decisions that had been labelled user-confirmed) | D18 to D21 | decided by agent
Title: Four wording and ordering choices relabelled as agent decisions
Decided by: agent, assumption, not yet confirmed
Context: Round 2 of the audit found that the tags "user-confirmed 2026-10-04" on the `ticks` argument of `is_price_usable`, the P&L marker basis, the quantity message order and the ticker error mapping were not backed by a user answer.
Decision: These are now agent decisions: D18 (`is_price_usable(ticker, ticks)` called once per request that passes format and quantity checks, false only with no tick), D19 (marker from the unrounded P&L sign; a figure that only rounds to zero shows unsigned), D20 (quantity message order: required, number, finite, greater than 0, at most 1,000,000, at most 4 decimal places), D21 (any `validate_ticker` error and a non-string ticker become a 400 naming the ticker). The safe reading is kept in each case. The Sources line keeps only S3-F2, S3-F4 and the accepted defaults as user-confirmed.
Example: A quantity of 1000000.00001 breaks the maximum and the 4-decimal rule; under D20 the learner sees the "at most 1,000,000" message. A position of 0.0001 shares at $100.00 average and $101.00 price shows "$0.00", "+1.00%" and "Up" under D19.
Why: Labelling an agent choice as user-confirmed hides that nobody has approved it, so the user must be able to see what is still open.
Rejected: Leaving the tags and trusting the earlier round. Turning them into Q items now (they have safe defaults and do not block the build; the caller can still ask the user).
Impact: FR-3.25, FR-3.54, FR-3.55, FR-3.56, FR-3.57, A10, A12, TC-3.17, TC-3.48, TC-3.49, TC-3.50, TC-3.51, TC-3.52, EC-3.36; US-9/3, US-9/5, US-10/1.
Dependencies: D4, D9, A3; Sprint 2 FR-2.13 to FR-2.15 and FR-2.39.

## US-8 (double click) | D11 and Q3 | decided by agent
Title: Disabling Buy and Sell while a request is in flight is an unconfirmed implementation choice
Decided by: agent, assumption, not yet confirmed (Q3 is open; recommended answer A)
Context: Manual trades have no confirm step (PRD Q-4), so a double click could send two requests. The PRD does not mention disabling the buttons, so D11 had no source.
Decision: D11 stays as an agent decision marked "pending user confirmation" and is listed as the open question Q3, so the spec Status is `draft`. Recommended answer: keep it as an implementation detail, not a PRD requirement.
Example: The learner double-clicks Buy for 10 AAPL. With D11 the second click does nothing and one trade is recorded. If the user drops it, two requests are sent and, with enough cash, two trades of 10 are recorded.
Why: The safe behaviour stays in the spec so the build is not blocked, but the user decides whether it becomes a requirement.
Rejected: Treating it as confirmed (no source). Removing it now (it protects against double trades).
Impact: EC-3.24, TC-3.11, TradeTicket text; US-8/7 (S3-US8/7), FR-3.15.
Dependencies: PRD Q-4; Constitution V; D3 (the server also stays race-safe whatever the UI does).