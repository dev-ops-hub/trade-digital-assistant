Constitution: v1.0.0 read

The spec below has no conflict with a constitution MUST rule. `check_spec.py` against `planning/sprint.md --sprint 3` printed `OK` before I returned it. The sprint-plan refinement check finds no criteria here (its pattern is `S3-<n>/<k>`, but the plan names stories `US-n`), so I refined the 26 criteria by hand as `S3-US8/1` and so on. Status is `draft` because Q1 and Q2 are open.

I wrote no files. The caller saves the spec to `planning/specs/sprint-3.md`.

---



## Gaps (for the user, ordered by impact; no conflicts)

1. **Q1** A trade can round to $0.00 (0.0001 shares at $10.00 is $0.001). Should the app reject it with a clear message, or allow it as a $0.00 trade that still adds shares?
2. **Q2** When a held ticker has no price, what should the total value show? The options are: total excludes that position and is labelled incomplete; total is "n/a" until every held ticker is priced; or the position counts at its cost.
3. **A4** (PRD Q-13) May a ticker that is not on the watchlist be traded if the app still holds a price for it? That price may no longer be updating. I assumed yes, as the PRD does.
4. **A7** Average cost is kept to 8 decimals and shown to 2. The Sprint 1 money ADR does not state average-cost precision, so please confirm or let the ADR decide. It changes P&L by cents (the worked case gives $2.98 rather than $2.97).
5. **A5** The success body is 200 with ticker, side, quantity, fill price, amount and cash. All rejections are 400. A database failure after rollback is a handled 500 with a generic JSON message. Confirm this body and these codes.
6. **A3** Does half-up mean ties round away from zero on losses (-$0.005 shows as -$0.01)? Does P&L % show 2 decimals with a sign?
7. **A8, A9, A10, A11** (wording and UX defaults):
   - `side` must be lowercase `buy` or `sell`.
   - 1.50000 is accepted as a quantity, because the 4-decimal rule applies to the value.
   - Zero P&L shows "$0.00", "0.00%" and "Flat" with no sign.
   - Pressing Enter in a field submits nothing.
8. **A1, A2, A6** (lower impact):
   - A client-sent price is ignored, not rejected.
   - Quantity must be a JSON number, so the string "10" is rejected.
   - Fill price is stored exactly as supplied and only the amount is rounded.

Engineering items D1 to D11 are in section 9. They include the ADR deferral, route names, `BEGIN IMMEDIATE`, where `is_price_usable` lives, the refetch design, tests placed inside Touches, assumed Sprint 1 and 2 names, the test-only fault hook, error wording, append-only enforcement, and disabling buttons while a request is in flight. The engineer verifies the assumed names against the code (D7).

---

## Decisions

**Decision 1: US-8, "Positions refetch from the server instead of recomputing in the browser"**
Decided by: agent, assumption, not yet confirmed
Context
The positions table must update from the price stream (FR-3.34) and its rows must add up to the total to the cent (FR-3.36). Money must never use binary float (NFR-3.8). A browser doing the maths would have to repeat the server's rounding rules in JavaScript.
Decision
The UI shows the server's figures from `GET /api/portfolio`. It refetches that endpoint when a price event arrives for a held ticker, and after each trade. Requests are coalesced to one in flight plus at most one trailing.
Example
AAPL 10 at average cost $100.00. A price event moves AAPL from $110.00 to $115.00. The UI refetches and shows $1,150.00 value, +$150.00 P&L and the matching total. A burst of 5 events causes at most 2 fetches.
Why
There is one calculation, so the displayed rows and total cannot disagree. No float arithmetic exists in the browser.
Rejected
Recompute in the browser with a decimal library: duplicates the rounding rules and risks drift against the server. Push full portfolio values over the stream: changes the Sprint 2 stream contract.
Impact
FR-3.34, FR-3.36, NFR-3.8, NFR-3.9, NFR-3.10; TC-3.25, TC-3.28.
Dependencies
Sprint 2 stream events (EP-1); the Sprint 1 money ADR (US-30).

**Decision 2: US-8, "Trades are serialised with BEGIN IMMEDIATE and acknowledged after commit"**
Decided by: agent, assumption, not yet confirmed
Context
Two simultaneous buys of 60 shares at $100.00 with $10,000.00 cash must give exactly one success (FR-3.9). A trade that returned 200 must survive a kill (FR-3.44).
Decision
`execute_trade` opens one `BEGIN IMMEDIATE` transaction. It checks the price once, reads the fill price, checks cash or holdings, writes cash, position and trade row, then commits. The 200 is returned only after the commit. A failure rolls back everything.
Example
Buy A and buy B arrive together. A takes the write lock, spends $6,000.00 and commits. B then sees cash $4,000.00, fails the cash check and returns 400. Final cash is $4,000.00 with one trade row.
Why
SQLite allows one writer at a time, so a read-then-write check cannot interleave. Committing before replying makes acknowledgement mean durability.
Rejected
Application-level locks: break if a second process ever shares the file. Optimistic retry on conflict: more code and a larger window for a wrong result.
Impact
FR-3.7, FR-3.8, FR-3.9, FR-3.44, FR-3.45, NFR-3.2, NFR-3.13; TC-3.5, TC-3.6, TC-3.35, TC-3.36.
Dependencies
Sprint 1 SQLite schema (EP-5); Sprint 5 Confirm will call the same function (EP-3).

**Decision 3: US-9, "is_price_usable sits in price_check.py and runs once inside the transaction"**
Decided by: agent, assumption, not yet confirmed
Context
Sprint 3 blocks trades only when no price exists. Sprint 4 must add the stale check, and Sprint 5 Confirm must get it without new code (FR-3.25).
Decision
A single function `is_price_usable(ticker)` lives in `backend/app/trading/price_check.py`. The trade path calls it exactly once, after the transaction lock and before the fill price is read. Sprint 3 returns false only when the cache has no price, ignoring age.
Example
ZZZ has no cached price, so a buy returns 400 `{"error": "price is stale"}` and nothing changes. AAPL has a one-hour-old cached price, so Sprint 3 still treats it as usable. Sprint 4 will change that inside the same function.
Why
Sprint 4 lists this file in its Touches, so it can change the rule without editing the trade code. One call point means one place to test.
Rejected
Checking staleness in the API handler: Confirm would not get it. Passing age into the trade code: needs a trade-code change in Sprint 4.
Impact
FR-3.24, FR-3.25, FR-3.27; TC-3.16, TC-3.17, TC-3.20.
Dependencies
Sprint 4 stale-price story (US-5, EP-1); Sprint 5 Confirm (EP-3).

**Decision 4: US-10, "Average cost kept to 8 decimals"**
Decided by: agent, assumption, not yet confirmed
Context
A weighted average often does not divide evenly. 1 share at $100.00 plus 2 at $100.01 gives $100.00666... Rounding it to the cent would change P&L by cents. The money ADR (US-30) does not state average-cost precision.
Decision
Average cost is stored to 8 decimal places, half-up, and shown to 2 decimals. P&L is computed from the stored value and rounded half-up to the cent once.
Example
3 shares at that average with a price of $101.00 give P&L (101.00 - 100.00666667) x 3 = $2.98. With the average rounded to $100.01 it would be $2.97.
Why
8 decimals keeps the error at or below half a cent even at the 1,000,000-share maximum, so P&L is not off by visible cents.
Rejected
Round to the cent: visibly wrong P&L on large positions. Store total cost basis instead: needs a schema change outside this sprint's Touches.
Impact
FR-3.3, FR-3.32; TC-3.23; open item A7.
Dependencies
US-30 ADR (EP-5) may overrule the precision; US-8 buys feed the average.

**Decision 5: US-9, "A priced ticker that is not on the watchlist can be traded"**
Decided by: agent, assumption, not yet confirmed (PRD assumes yes, Q-13 still open)
Context
PRD FR-19 says only priced tickers can be traded, and PRD Q-13 asks whether a ticker not on the watchlist may be traded. A removed ticker keeps its last cached price, which may have stopped updating.
Decision
Tradability depends on the cache holding a price, not on watchlist membership. An unwatched ticker with a cached price can be bought or sold at that cached price.
Example
ZZZ is not on the watchlist but the cache holds $50.00 for it. A buy of 2 returns 200, cash falls by $100.00, and a position of 2 at $50.00 appears.
Why
The PRD assumes yes, and this keeps the held-but-unwatched case (FR-3.47) sellable with one rule.
Rejected
Only watched or held tickers: stricter, but adds a second rule and an unstated product limit. Refusing frozen prices: needs the staleness rule that Sprint 4 owns.
Impact
FR-3.30, FR-3.47; TC-3.21; open item A4.
Dependencies
Sprint 2 watchlist and price cache (EP-1); Sprint 4 stale check may block frozen prices later.