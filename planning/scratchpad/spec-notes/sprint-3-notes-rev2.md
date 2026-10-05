Constitution: v1.0.0 read




Checker: `check_spec.py - --plan planning/sprint.md --sprint 3` printed `OK` on this exact text. Process note: I saved a copy of the draft to the session scratchpad (/private/tmp/claude-501/-Users-admin-Developer-projects-trade-digital-assistant/837660f0-87a6-4ca4-8e2b-2dfc43a2b7f8/scratchpad/s3.md) so I could pipe it to the checker. No project file was created or changed.

Findings handled: S3-F1 (Sprint 1 and 2 names, `latest()`, wiring through app.state, formatter inside Touches, section 3, TC-3.1, TC-3.4, TC-3.23 rewritten), S3-F2 (Touches widened; tests moved to backend/tests and frontend/tests; e2e relabelled component), S3-F3 (preamble lists FR-3.13, 3.25, 3.27, 3.30, 3.33, 3.36 and the spec-only FR-3.51 to 3.57), S3-F4 (FR-3.30, A4, TC-3.21, new TC-3.53, AC-3.30, EC-3.35), S3-F5 (FR-3.54, 3.55, AC-3.29, EC-3.33, 3.34, TC-3.51, 3.52), S3-F6 (FR-3.13, A5, TC-3.9, TC-3.54), S3-F7 (D16, TC-3.9), S3-F8 (TC-3.20(e), FR-3.57 and A12, TC-3.48, TC-3.49, TC-3.50, D11 marked pending).

Remaining Gaps (none is a Q or C, so Status stays ready):
1. D11 (buttons disabled while a request is in flight) has no PRD source. It is marked a decision pending user confirmation. Please relay: "Disable Buy and Sell while a trade request is in flight?" Default is yes. If the user says no, remove D11, EC-3.24 and the double-click step in TC-3.11.
2. Sprint 2 does not say that `MarketDataSource.latest()` holds ticks only for the tracked set (watchlist plus open positions), nor does it name `app.state.market_source` or `app.state.db_path`. Sprint 3 relies on the first (D14) and assumes the names (D15). TC-3.21 and TC-3.53 will fail if the Simulator keeps a removed ticker's last tick. Suggest adding one sentence and a test to Sprint 2 so Sprint 3 is not blocked.
3. Sprint 1 (written, before its round-1 revision) lists only `avg_cost_cents`. Sprint 3 references "the average-cost column defined by Sprint 1 (8 dp)" and D17 keeps `avg_cost_cents` consistent with it. If Sprint 1's revision names the column or drops `avg_cost_cents`, update D17 and TC-3.1.
4. `FR-3.25` now has signature `is_price_usable(ticker, ticks)`, while planning/sprint.md still says `is_price_usable(ticker)`. Sprint 4 should be told to extend the same function with the `ticks` argument. I did not edit planning/sprint.md.

**Decisions**

Entry 1
- Story or epic ID: US-8 (also US-9 and US-12 by effect)
- Title: A ticker is tradable only while it has a live price
- Decided by: user-confirmed, confirmed by the user on 2026-10-04 (S3-F4, defaults accepted)
- Context: PRD Q-13 left open whether a ticker with a remembered price but not on the watchlist can be traded. The earlier spec said yes, using the cached price. Sprint 2 persists last prices in a `prices` table even for removed tickers, so a stub cache could hide the difference.
- Decision: A ticker is tradable only while it has a live price, meaning it is watched or held (the Sprint 2 tracked set). A ticker removed from the watchlist that is not held is rejected with 400 "price is stale". A held ticker stays priced after unwatching. The trade code reads prices only from `MarketDataSource.latest()` and never from the `prices` table.
- Example: ZZZ was watched and then unwatched, and the learner holds nothing in it. A buy of ZZZ returns 400 "price is stale" even though the `prices` table still has ZZZ at $50.00. If the learner holds ZZZ and unwatches it, a sell still returns 200 at the live price.
- Why: A remembered price is not a live price, and the constitution blocks trades on missing or stale prices. It also removes the need for a new rule about which cache entries count.
- Rejected: Allow trades on any cached price (earlier A4). It lets a learner trade on a price that is no longer updated. Reading the `prices` table was rejected for the same reason.
- Impact: Changed FR-3.30, A4, TC-3.21, TC-3.16 and the section 1 alternates. Added AC-3.30, EC-3.35, TC-3.53, D14. Supersedes Entry 5 of the earlier Sprint 3 decisions.
- Dependencies: Relies on the Sprint 2 tracked set and on `latest()` holding ticks only for it (see Gap 2). Sprint 4 adds the stale check in `is_price_usable`.

Entry 2
- Story or epic ID: US-8
- Title: Prices and the database reach the trade code through the market source and app.state
- Decided by: agent
- Context: Sprint 1 and 2 are now written. The earlier spec assumed `get_price` and did not say how `is_price_usable` gets a price.
- Decision: `execute_trade(conn, market, ...)` calls `market.latest()` once inside the transaction and passes the resulting `ticks` mapping to `is_price_usable(ticker, ticks)`. The route reads `request.app.state.market_source` and `request.app.state.db_path`. Names follow the code if they differ.
- Example: A buy of AAPL calls `latest()` once and sees 10000 cents. A price that moves to 10100 a moment later does not change the fill price.
- Why: One snapshot per request keeps the usable check and the fill price consistent, needs no global, and lets Sprint 4 add the stale check inside `is_price_usable` using `tick.timestamp`.
- Rejected: A module-level global source (hidden state, hard to reset in tests). A `get_price(ticker)` call (not in Sprint 2).
- Impact: Changed FR-3.25, section 3, TC-3.4, TC-3.17. Added D4 wording, D15.
- Dependencies: Sprint 2 `MarketDataSource.latest()`; Sprint 4 extends `price_check.py`.

Entry 3
- Story or epic ID: US-10
- Title: Up, Down and Flat come from the unrounded P&L; zero figures never carry a sign
- Decided by: user-confirmed, confirmed by the user on 2026-10-04 (S3-F5, defaults accepted)
- Context: A tiny position can have a P&L of $0.0001, which rounds to $0.00, while the percentage is +1.00%. A percentage can also round to -0.00%, which Sprint 2 forbids.
- Decision: The marker is set from the sign of the unrounded P&L and returned by the API as `direction`. A $ or % figure that rounds to zero shows unsigned ("$0.00", "0.00%"). The two figures round independently.
- Example: 0.0001 shares at average $100.00 and price $101.00 reads "$0.00", "+1.00%" and "Up". 10 shares at $300.00 average and $299.99 reads "-$0.10", "0.00%" and "Down".
- Why: The marker must not flip because of rounding, and the UI must never show a negative zero.
- Rejected: Deriving the marker from the displayed figure (it would show Flat for a real gain). Showing "-$0.00".
- Impact: Added FR-3.54, FR-3.55, AC-3.29, EC-3.33, EC-3.34, TC-3.51, TC-3.52. Changed FR-3.33, A10, TC-3.22, TC-3.23, TC-3.24, TC-3.26, TC-3.27, D13.
- Dependencies: Sprint 2 FR-2.39 (no "-0.00%").

Entry 4
- Story or epic ID: US-9
- Title: Quantity message order, ticker error mapping and the zero-call rule
- Decided by: user-confirmed, confirmed by the user on 2026-10-04 (S3-F8, defaults accepted)
- Context: A quantity such as 1000000.00001 breaks two rules. Sprint 2 `validate_ticker` raises its own error type. Rejections before the price check must not read prices.
- Decision: The first rule in this order wins: required, must be a number, must be finite, greater than 0, at most 1,000,000, at most 4 decimal places. Any `validate_ticker` error, or a non-string ticker, becomes a `TradeRejected` (400) naming the ticker. A request rejected on format or quantity calls `is_price_usable` and `market.latest()` zero times.
- Example: Quantity 1000000.00001 returns the "at most 1,000,000" message, not the "4 decimal places" one. Ticker "ß" returns 400 `{"error": "invalid ticker: ..."}`, not 422.
- Why: One predictable message per request, one error shape, and no price reads for input that can never trade.
- Rejected: Reporting all broken rules together (the plan says return the first error). Letting the Sprint 2 error propagate (it would be a 500 or 422).
- Impact: Added FR-3.56, FR-3.57, A12, EC-3.36, EC-3.37, TC-3.48, TC-3.49, TC-3.50. Changed FR-3.25, TC-3.14 scope and TC-3.20(e).
- Dependencies: Sprint 2 `validate_ticker`; Sprint 5 Confirm reuses `parse_trade_request`.

Entry 5
- Story or epic ID: US-8
- Title: Disable Buy and Sell while a request is in flight (D11)
- Decided by: agent (pending user confirmation)
- Context: Manual trades have no confirm step (PRD Q-4), so a double click could send two trades. No PRD or story text asks for a disabled state.
- Decision: The ticket disables both buttons while a request is in flight. This is recorded as a decision pending user confirmation, not as a requirement from a source.
- Example: The learner double-clicks Buy for 10 shares; one POST is sent and one trade is made.
- Why: Server-side race safety (FR-3.9) protects cash but cannot tell a double click from two intended trades.
- Rejected: No protection (risk of an accidental duplicate trade). A confirm dialog (excluded by Q-4).
- Impact: D11, EC-3.24, TC-3.11 and the TradeTicket description in section 3. If declined, remove those.
- Dependencies: PRD Q-4; Constitution V.