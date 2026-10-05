Constitution: v1.0.0 read




**Checker:** `check_spec.py - --plan planning/sprint.md --sprint 2` printed OK on this exact text. No file was created or modified. Status is `ready`: no Q or C remains.

**Gaps (none block the sprint; the engineer verifies each against Sprint 1 code):**
- The Sprint 1 setting that points the backend at the DB file is not known. TC-2.38's `startBackend()` must use its real name from `config.py`.
- The exact Sprint 1 test dependencies are not known. Section 3 says to add only what is missing.
- Sprint 1's watchlist table may have no usable insertion order. D10 gives the fallback, a `watchlist_order` table created by `store.py`.
- `change_pct` is now a signed string on the wire ("+0.20"). If the PRD or Sprint 1 UI expects an unsigned value, only FR-2.35, D4, TC-2.31, TC-2.32 and TC-2.34 change.

**Author findings, how each was folded in:**
- **S2-F1:** Touches widened (header and section 3). Section 3 now has a "Test tooling" block for Vitest, Testing Library and Playwright. TC-2.38 now says how it stops and restarts the backend. D11 records the drop order if the sprint overruns: Playwright e2e first, then US-5. TC-2.57 (a keyboard component test) was added so AC-2.17 stays covered if Playwright is dropped.
- **S2-F2, S2-F3:** 3 s reopen kept (D6) and D7 kept, both marked user-confirmed.
- **S2-F4:** FR-2.47 defines the silence reference time as the latest of last event, reconnect and empty-to-non-empty change, with a strict greater-than 5 s. D7 wording is aligned with FR-2.47 and FR-2.48. New AC-2.34, EC-2.33, EC-2.36, TC-2.51 and D13.
- **S2-F5:** TC-2.5, AC-2.5 and EC-2.13 seed 50 cents and expect exactly 100 after one cycle. The 1,000-cycle run is kept.
- **S2-F6:** the section 2 preamble lists every FR row whose text or source differs from planning/sprint.md. The spec is authoritative for them.
- **S2-F7:** new FR-2.49 and a snapshot rule in section 3: previous = price, direction flat, baseline and change % taken from the tick. "First event" and "preceding event" are defined per connection and per ticker. New AC-2.36, EC-2.35, TC-2.52 and D12.
- **S2-F8:** FR-2.19 says seed tickers keep their seed position and non-seed tickers go last on re-add (D10). New AC-2.37, EC-2.34, TC-2.53.
- **S2-F9:**
  - TC-2.6 is now deterministic: `step()` is called 6 times with an injected `sleep` and no wall clock.
  - New TC-2.55 for subscription release (EC-2.24, NFR-2.17 plus AC-2.39).
  - New TC-2.56 for NFR-2.13 (AC-2.35).
  - TC-2.21 and EC-2.9 are fixed: POST is always 201, DELETE is 200 or 404.
  - TC-2.41 and EC-2.32 use 5000 ms (still Connected) then 5001 ms (Reconnecting).
  - The `change_pct` example is now "+0.20", and TC-2.31, TC-2.32, TC-2.34 and EC-2.16 match.
  - The mode-string check in AC-2.32 and TC-2.42 is now a stub with mode "stub", plus a grep for simulator imports, class names and the quoted literal.
  - NFR-2.13 moved out of AC-2.32 and TC-2.42 into AC-2.35 and TC-2.56.
- **Sprint 3 note:** section 3 states the `MarketDataSource.latest() -> dict[str, PriceTick]` signature and the price-cache contract exactly (new FR-2.50, AC-2.38, EC-2.37, TC-2.54). `PriceTick` carries `price_cents`. A missing key means "no price".

**Decisions**

1. **US-2** | List order of a re-added seed ticker | decided by: agent (assumption, not yet confirmed)
   - **Context:** The user stories said seed tickers first, then insertion order, but not what happens when a seed ticker such as AAPL is removed and added again.
   - **Decision:** The list is ordered on read. Seed tickers that are present come first, in the PRD order. All other tickers follow in the order they were added. A re-added seed ticker returns to its seed place. A re-added non-seed ticker goes last.
   - **Example:** The user removes AAPL, adds BRK-B, then adds AAPL again. The list shows AAPL, GOOGL, ... NFLX, BRK-B. AAPL is first, not after BRK-B.
   - **Why:** It needs no new database column (the database code is outside Sprint 2's files) and gives the same order after every restart.
   - **Rejected:** Storing a position number (needs a schema change outside Touches). Plain insertion order (AAPL would drop to the bottom after a re-add, which looks like a bug).
   - **Impact:** FR-2.19, AC-2.37, EC-2.34, TC-2.53, TC-2.1, TC-2.19.
   - **Dependencies:** A10 (confirmed list order), D2 (verify the Sprint 1 table), D10.

2. **US-1** | Snapshot event for a page that opens mid-session | decided by: agent (assumption, not yet confirmed)
   - **Context:** A page opened late received events with a direction and a previous price, which would make every price flash on load. The rules for "first event" and "preceding event" were also undefined.
   - **Decision:** On connect each client gets one snapshot event per ticker, built from the latest price. Its previous price equals its price and its direction is flat. Its baseline and change % are the real ones. The first event and the preceding event are defined per client connection and per ticker. A ticker that joins while connected starts with a flat seed event.
   - **Example:** AAPL has moved to 191.20 from a baseline of 190.00. A page opens and gets AAPL price 191.20, previous 191.20, flat, change "+0.63". It shows no flash. The next cycle gives 191.30 with previous 191.20 and up.
   - **Why:** A page must not flash on load, and the previous-price chain must stay unbroken on every connection.
   - **Rejected:** Sending the real last direction (flashes on load). Sending no snapshot (violates the 2 s first-event rule).
   - **Impact:** FR-2.6, FR-2.49, AC-2.36, EC-2.35, TC-2.52, TC-2.4.
   - **Dependencies:** A9, FR-2.3, FR-2.50, D12.

3. **US-5** | Silence reference time and strict 5 s limit | decided by: agent (assumption, not yet confirmed; the 5 s figure is user-confirmed A8)
   - **Context:** "Silent for more than 5 s" did not say from when. Adding a ticker after a long empty period, or reconnecting, could have caused an immediate false Reconnecting.
   - **Decision:** The silence is measured from the latest of the last event, the last reconnect, and the moment the watchlist went from empty to non-empty. The test is strictly greater than 5.000 s. The check is suspended while the watchlist is empty (D7, user-confirmed).
   - **Example:** The list has been empty for 20 s and the user adds MSFT. The page stays Connected. It shows Reconnecting only if no event arrives for 5.001 s after the add.
   - **Why:** It avoids false reconnect loops and makes the boundary testable.
   - **Rejected:** Measuring from the last event only (false alarm after a long empty period). Using timer ticks (unreliable in a background tab).
   - **Impact:** FR-2.47, AC-2.31, AC-2.34, EC-2.32, EC-2.33, EC-2.36, TC-2.41, TC-2.51.
   - **Dependencies:** A8, D7, D13, FR-2.48.

4. **US-1** | Test tooling and backend restart in e2e | decided by: user-confirmed, confirmed by the user on 2026-10-04 (Touches widening; the file names and mechanism are the agent's design)
   - **Context:** Sprint 2 needs a frontend test runner, Playwright and a way for TC-2.38 to stop and restart the backend. The sprint's file list did not allow editing the package or lock files.
   - **Decision:** Touches now includes the package, lock and config files. Vitest with Testing Library runs the component tests. Playwright runs the e2e tests against the static build. A fixture, `frontend/tests/e2e/backend.ts`, starts uvicorn as a child process and stops it with SIGTERM. Backend SSE tests run against a live uvicorn on an ephemeral port.
   - **Example:** TC-2.38 stops the backend, sees "Reconnecting" and stale prices, starts it again on the same database and sees "Connected" with no page reload.
   - **Why:** The tests need a real process to stop and restart. Docker would be slow and would not be reproducible in a unit run.
   - **Rejected:** Mocking the backend stop in e2e (does not prove reconnect). Using Docker scripts in tests (slow and ties tests to Sprint 1 scripts).
   - **Impact:** Touches, TC-2.24, TC-2.38, TC-2.57, section 3 "Test tooling", D11.
   - **Dependencies:** Sprint 1 static UI and `config.py` (DB setting name to verify), D9.

5. **US-5** | Playwright e2e is the first thing to drop if the sprint overruns | decided by: user-confirmed, confirmed by the user on 2026-10-04
   - **Context:** Playwright adds setup cost (browser download, backend fixture, config). D8 already said US-5 moves to Sprint 3 first if time runs out.
   - **Decision:** If the sprint overruns, drop the Playwright e2e tests (TC-2.24, TC-2.38) and the Playwright install and config first. Only then move US-5 to Sprint 3. US-3 stays.
   - **Example:** On day 8 the e2e work is behind. TC-2.24 and TC-2.38 are dropped. TC-2.57 covers the keyboard flow in jsdom. The focus ring and a backend restart are checked by hand.
   - **Why:** The component tests already cover most behaviour, and this keeps all five stories in scope longer.
   - **Rejected:** Dropping US-5 first (loses the visible stale and reconnect behaviour). Dropping unit tests (weaker safety).
   - **Impact:** D8, D11, section 8, section 7, TC-2.24, TC-2.38, TC-2.57.
   - **Dependencies:** D8, Constitution III (US-3 stays).