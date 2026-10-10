## EP-3-1 | EP-3 | product-manager | 2026-10-04
Decision: A confirmed AI trade fills at the confirmation-time price; the UI shows the estimate and the actual fill.
Reason: The proposal price can be stale, and filling at it would misstate the learner's P&L.
Rejected: Fill at the proposal price; re-propose on any price move.
Decided by: agent
Posted: 10000

## EP-3-2 | EP-3 | product-manager | 2026-10-04
Decision: Only the on-screen Confirm control executes a proposal, never chat text such as "yes".
Reason: "Requires confirmation" must be an explicit action a model cannot imitate.
Rejected: Let the LLM interpret "yes" as confirmation.
Decided by: agent
Posted: 10001

## EP-3-3 | EP-3 | product-manager | 2026-10-04
Decision: AI watchlist changes apply without confirmation (Q-3, assumption). The constitution's consent rule covers trades only.
Reason: The user's rule covers trades; watchlist changes involve no money.
Rejected: Confirm all AI actions.
Decided by: agent
Posted: 10002

## EP-1-1 | EP-1 | product-manager | 2026-10-04
Decision: On real-data provider failure, show stale prices with a marker and do not silently fall back to the simulator (Q-5); trades are blocked while the price is stale.
Reason: A silent switch would mislead a learner about what is real.
Rejected: Automatic fallback to the simulator; trading at stale prices with a warning.
Decided by: user-confirmed
Posted: 10004

## EP-5-1 | EP-5 | product-manager | 2026-10-04
Decision: Publish the container port on loopback only (127.0.0.1:8000).
Reason: v1 has no auth and the user limited access to people on the machine.
Rejected: idea.md `-p 8000:8000` (all interfaces).
Decided by: user-confirmed
Posted: 10005

## EP-3-4 | EP-3 | product-auditor | 2026-10-04
Decision: The 5-minute proposal expiry keeps running during a stale-price block; the 2% price-move warning shows on the proposal card with a single-click Confirm (Q-24).
Reason: Keeps Confirm quick while still showing the price move.
Rejected: Pausing the expiry clock; a second confirmation click.
Decided by: user-confirmed
Posted: 10003

## EP-5-2 | EP-5 | product-auditor | 2026-10-04
Decision: No Origin/CSRF check on mutating endpoints in v1; R-15 is accepted.
Reason: The portfolio is simulated and access is local only.
Rejected: An Origin check on confirm and other mutating endpoints.
Decided by: user-confirmed
Posted: 10006

## EP-3-5 | EP-3 | product-auditor | 2026-10-04
Decision: Restates EP-3-4 in a structured format (context, decision, example, why, rejected, impact); no change to the decision.
Reason: The original comment lacked context for readers who had not followed the interview.
Rejected: Editing EP-3-4 in place (the log is append-only).
Decided by: user-confirmed
Supersedes: EP-3-4
Posted: 10007

## EP-3-6 | EP-3 | product-manager | 2026-10-04
Title: Price used when an AI trade is confirmed
Decided by: agent
Supersedes: EP-3-1
Posted: 10008
Note: restates EP-3-1 in the seven-section template (Context, Decision, Example, Why, Rejected, Impact, Dependencies); full text is in the Jira comment.

## EP-3-7 | EP-3 | product-manager | 2026-10-04
Title: Only the Confirm button executes a trade
Decided by: agent
Supersedes: EP-3-2
Posted: 10009
Note: restates EP-3-2 in the seven-section template (Context, Decision, Example, Why, Rejected, Impact, Dependencies); full text is in the Jira comment.

## EP-3-8 | EP-3 | product-manager | 2026-10-04
Title: AI watchlist changes need no confirmation
Decided by: agent
Supersedes: EP-3-3
Posted: 10010
Note: restates EP-3-3 in the seven-section template (Context, Decision, Example, Why, Rejected, Impact, Dependencies); full text is in the Jira comment.

## EP-1-2 | EP-1 | product-manager | 2026-10-04
Title: Stale prices: mark them, block trades, no silent fallback
Decided by: agent (stale-price block user-confirmed)
Supersedes: EP-1-1
Posted: 10011
Note: restates EP-1-1 in the seven-section template (Context, Decision, Example, Why, Rejected, Impact, Dependencies); full text is in the Jira comment.

## EP-5-3 | EP-5 | product-manager | 2026-10-04
Title: Port published on this machine only
Decided by: user-confirmed
Supersedes: EP-5-1
Posted: 10012
Note: restates EP-5-1 in the seven-section template (Context, Decision, Example, Why, Rejected, Impact, Dependencies); full text is in the Jira comment.

## EP-5-4 | EP-5 | product-auditor | 2026-10-04
Title: No origin check in v1
Decided by: user-confirmed
Supersedes: EP-5-2
Posted: 10013
Note: restates EP-5-2 in the seven-section template (Context, Decision, Example, Why, Rejected, Impact, Dependencies); full text is in the Jira comment.

## EP-3-9 | EP-3 | product-auditor | 2026-10-04
Title: Dependencies for EP-3-5
Decided by: user-confirmed
Supersedes: EP-3-5
Posted: 10014
Note: restates EP-3-5 in the seven-section template (Context, Decision, Example, Why, Rejected, Impact, Dependencies); full text is in the Jira comment.

## Housekeeping | 2026-10-04
Marked as superseded in Jira (original text kept, edited in place to prepend a SUPERSEDED line): EP-3-1 (10000) by EP-3-6; EP-3-2 (10001) by EP-3-7; EP-3-3 (10002) by EP-3-8; EP-3-4 (10003) by EP-3-5; EP-1-1 (10004) by EP-1-2; EP-5-1 (10005) by EP-5-3; EP-5-2 (10006) by EP-5-4.
EP-3-5 (10007) edited in place to carry the header line and the Dependencies section; EP-3-9 (10014) marked redundant.

## Sprint planning decisions | 2026-10-04
Recorded from the Decisions blocks of the eight story-drafting runs. Each entry uses the seven-section template; all are agent decisions unless stated.

## S1-US23-1 | US-23+US-26 | product-manager | 2026-10-04
Title: Sprint 1 merges two pairs of small stories
Decided by: agent, assumption not yet confirmed
Posted: 10015

Context
EP-5 has five small stories and the sprint is about 7.5 hours.

Decision
US-26 (loopback) is built inside US-23 (start and stop scripts), and US-29 (health) inside US-24 (env settings). All four IDs stay on the stories and in Jira labels.

Example
AC-4 (port shows 127.0.0.1:8000) is labelled US-26 and AC-6 (second start creates no second container) is labelled US-23, in one story.

Why
Each piece alone is 20 to 40 minutes, so separate stories add hand-off overhead without delivering more.

Rejected
Five separate stories (too small). One single EP-5 story (too big to estimate or review).

Impact
US-23, US-24, US-25, US-26, US-29; FR-44 to FR-50.

Dependencies
US-30 first, then US-25. The two merged stories build in parallel.

## S1-US30-1 | US-30 | product-manager | 2026-10-04
Title: Add a new story for the money-representation decision
Decided by: agent, assumption not yet confirmed
Posted: 10016

Context
The constitution has an open TODO on money representation (integer cents or Decimal) and the PRD has no story for it, yet the database must store cash in Sprint 1.

Decision
Add US-30 under EP-5 with testable criteria: the ADR names the choice, the SQLite type, the API wire format, the rounding rule and the constitution text to amend. It is built first.

Example
If the ADR picks integer cents, $10,000.00 is stored as 1000000, and 0.3333 shares at $100.01 rounds half-up to 3333 cents.

Why
The cash column type has to be settled before the schema is written, or the decision would be made implicitly in code.

Rejected
Leave it inside US-25 (no review point). Defer to EP-2 (needs a migration).

Impact
US-25 (schema), EP-2 stories US-8 to US-12, FR-15, FR-22, NFR-3, R-10, constitution principle IV.

Dependencies
Blocks US-25. Feeds the constitution amendment, which the user approves.

## S1-US25-1 | US-25 | product-manager | 2026-10-04
Title: Sprint 1 checks the seed at database level
Decided by: agent, assumption not yet confirmed
Posted: 10017

Context
FR-1 and FR-13 pass criteria mention what the first start shows, but the screens and endpoints that show it come in later sprints.

Decision
For Sprint 1, seeded and persisted are checked by querying the SQLite file and by an automated init test. The screen-level check moves to the sprints that add the read endpoints.

Example
After first start, a query for tickers returns the 10 default ones; after a stop and start it returns the same 10.

Why
It tests the real persistence path without pulling API and UI work into a skeleton sprint.

Rejected
A temporary read endpoint (throw-away code). Skipping the check until EP-1 (leaves FR-1 and FR-24 unverified for several sprints).

Impact
US-25 AC-1 to AC-4 and AC-9; FR-1, FR-13, FR-24. Screen-level checks follow in US-1 and US-11.

Dependencies
US-1 (Sprint 2) and US-11 (Sprint 3) complete the criteria.

## S1-US25-2 | US-25 | product-manager | 2026-10-04
Title: An empty database means no schema or seed marker
Decided by: agent, assumption not yet confirmed
Posted: 10018

Context
FR-1 seeds on an empty DB, but the PRD does not say whether a database with an empty watchlist or a zero-byte file counts as empty.

Decision
Seed only when the schema or seed marker is missing. A zero-byte file counts as new and is seeded. Seeding runs in one transaction.

Example
A learner removes all 10 tickers and restarts: nothing is re-added and cash is untouched. Deleting the DB file reseeds $10,000.00 and 10 tickers.

Why
Reseeding because a table is empty would undo the learner's own choices and could overwrite cash.

Rejected
Reseed when the watchlist is empty (overrides the learner). Fail on a zero-byte file (needlessly hostile).

Impact
US-25 AC-3, AC-4, AC-7; FR-1, FR-13, FR-24, FR-46.

Dependencies
Relies on US-30. Affects US-2 (removing every ticker must stay valid).

## S2-US1-1 | US-1..US-5 | product-manager | 2026-10-04
Title: Sprint 2 keeps five small stories
Decided by: agent, assumption not yet confirmed
Posted: 10019

Context
The brief asked for 2 to 4 stories and EP-1 has five in scope. Two (label, connection indicator) take about an hour each.

Decision
Keep US-1 to US-5 as separate stories, with US-1 and US-2 the substantial ones. No merged IDs.

Example
US-3 about 1 hour, US-5 about 1.5 hours, US-4 about 1.5 hours, US-1 about 3 hours, US-2 about 2.5 hours, about 9.5 hours at the upper end, so US-3 and US-5 move to Sprint 3 first if time runs short.

Why
Merging would break the PRD-to-Jira ID mapping, and the two small stories are cheap to defer.

Rejected
Merge US-3 into US-4 (hides the label). Merge US-5 into US-1 (makes US-1 too large). Drop US-5 now (stale marking is needed before trade blocking).

Impact
US-1 to US-5, EP-1. The sprint may overrun its 7.5 hours.

Dependencies
Sprint 3 and 4 trade-blocking stories need US-5's stale state.

## S2-US3-1 | US-3 | product-manager | 2026-10-04
Title: Sprint 2 shows only 'Simulated prices'
Decided by: agent, assumption not yet confirmed
Posted: 10020

Context
A non-empty MASSIVE_API_KEY means real data, but real mode is built in Sprint 4. Until then a user could set the key and expect real prices.

Decision
Until Sprint 4 the backend always runs the simulator and the label always reads 'Simulated prices', even with the key set. The label comes from the backend's reported mode.

Example
With MASSIVE_API_KEY=abc123 set, prices still come from the simulator and the UI shows 'Simulated prices' and 'Change since start'.

Why
Constitution principle III forbids presenting simulated data as real.

Rejected
Show 'Real market data' when the key is set (a lie while the simulator runs). Fail start-up when the key is set (keys must stay optional).

Impact
US-3 AC-1 to AC-3; FR-3 and the real half of FR-8 complete in Sprint 4.

Dependencies
US-1 (mode field), US-7 in Sprint 4.

## S2-US5-1 | US-5 | product-manager | 2026-10-04
Title: Simulator staleness is tied to a dropped stream
Decided by: agent, covered by PRD approval
Posted: 10021

Context
FR-7 says a price is stale in either mode when the stream is disconnected, and the simulator is otherwise never stale.

Decision
In Sprint 2 the UI marks all prices stale (text marker, not colour alone) while the stream is disconnected, keeps last known prices and clears the markers on reconnect. No other staleness rule exists this sprint.

Example
The backend stops for 20 seconds: the dot turns red 'Disconnected' and AAPL still shows 189.40 with 'stale'. After restart the dot turns green and 'stale' disappears.

Why
It follows FR-7 and principle III: stale prices are marked, never zeroed.

Rejected
Blank prices on disconnect (loses information, risks a 0). Never marking stale in the simulator (contradicts FR-7).

Impact
US-5 AC-5 to AC-7; later trade-blocking stories reuse the same state.

Dependencies
US-1 (stream), US-4 (price cell), Sprint 3 and 4 trade stories.

## S2-US2-1 | US-2 | product-manager | 2026-10-04
Title: Held-ticker streaming is tested with a fixture position
Decided by: agent, assumption not yet confirmed
Posted: 10022

Context
FR-4 needs an unwatched ticker with an open position, but positions are created by trading in Sprint 3.

Decision
Sprint 2 builds the rule that prices continue for tickers with open positions and tests it by inserting a position row directly. No trade endpoint is built here.

Example
A test inserts a TSLA position (5 at average cost 200), unwatches TSLA and checks that price events continue and the position is unchanged.

Why
It keeps the stream rule in the sprint where the stream lives, without pulling EP-2 forward.

Rejected
Defer FR-4 to Sprint 3 (the stream rule would need rework). Build a trade endpoint now (scope creep).

Impact
US-2 AC-7; FR-4, FR-26. Sprint 3 re-tests through real trades.

Dependencies
US-1, and Sprint 3 stories US-8 and US-12.

## S2-US2-2 | US-2 | product-manager | 2026-10-04
Title: How the ticker format rule is read
Decided by: agent, covered by PRD approval
Posted: 10023

Context
FR-5 says 1 to 5 letters A-Z with at most one hyphen between letters; the user answered '1 to 5 letters with -'.

Decision
After trimming and upper-casing, a ticker has 1 to 5 letters in total and either no hyphen or exactly one hyphen with a letter on each side. Anything else returns 400.

Example
BRK-B is accepted. ABCDE-F (6 letters), A-B-C, -A and A- are rejected.

Why
It matches the user's answer literally and makes the boundaries testable. The reading is the author's interpretation, flagged in the PRD.

Rejected
Counting the hyphen toward the 5 (rejects ABCD-E). Allowing digits or dots (not what the user said).

Impact
US-2 AC-4; FR-5.

Dependencies
Sprint 4 (real-data validation) is separate.

## S3-US8-1 | US-8 | product-manager | 2026-10-04
Title: Order of validation checks on a trade
Decided by: agent, assumption not yet confirmed
Posted: 10024

Context
A trade request can break several rules at once, and the PRD does not say which error comes first.

Decision
Checks run in this order: input format, quantity rules, price usable, then holdings or cash. The first failure is returned and nothing changes.

Example
A buy of -1 AAPL while AAPL has no price and cash is $0.00 returns the quantity error, not 'price is stale' or 'insufficient cash'.

Why
Cheap input checks come first and the price check comes before any balance check, matching the confirm-time order in the proposal rules, so manual and AI trades behave the same.

Rejected
Return all errors at once (the PRD defines one error shape). Check cash first (it would use an unreliable price).

Impact
US-8, US-9 (AC-10), FR-15 to FR-17, FR-19, FR-31; a test fixes the order.

Dependencies
Sprint 4 adds the stale check inside the same step; Sprint 5 confirm reuses it.

## S3-US8-2 | US-8 | orchestrator (sprint planning brief) | 2026-10-04
Title: One 'is the price usable' check in the trade path
Decided by: agent, assumption not yet confirmed; the drafting agent labelled this 'user-confirmed' in error, the user never confirmed it
Posted: 10025

Context
The stale-price block (FR-7) belongs to Sprint 4, but Sprint 3 builds the trade path first.

Decision
The trade path calls one function, is_price_usable(ticker), once before any state change. In Sprint 3 it returns false only when no price exists, with the error 400 'price is stale'.

Example
In Sprint 4 a provider failure makes is_price_usable('AAPL') false, so a buy returns 400 with no change to the trade code.

Why
It avoids reworking the trade path later and keeps one place that decides whether a price can be traded on.

Rejected
Inline stale checks in each endpoint (they would drift apart). Building the stale logic now (needs Sprint 4's provider state).

Impact
US-8 AC-6, US-9 AC-8; FR-7, FR-19, FR-31, FR-53.

Dependencies
Sprint 4 (FR-7); Sprint 5 confirm uses the same function.

## S3-US8-3 | US-8 | product-manager | 2026-10-04
Title: The server sets the trade origin
Decided by: agent, assumption not yet confirmed
Posted: 10026

Context
FR-14 requires each trade record to carry an origin (manual or ai_confirmed). A client that could set it could fake 'ai_confirmed' and corrupt the confirm-rate readout.

Decision
The execute function takes origin as an internal argument. The manual endpoint always passes 'manual' and ignores any client-sent value. 'ai_confirmed' is passed only by the confirm path in EP-3.

Example
A POST to the manual trade endpoint with origin 'ai_confirmed' stores a trade with origin 'manual'.

Why
It protects the count of AI trades and keeps manual and AI trades distinguishable.

Rejected
Accept origin from the request body (spoofable). Add the field only in EP-3 (old trades would need migration).

Impact
US-8 AC-1, AC-8; FR-14, FR-31, FR-43; goal G-2; constitution principle I.

Dependencies
Sprint 5 confirm, Sprint 7 trend readout.

## S3-US10-1 | US-10 | product-manager | 2026-10-04
Title: Position values are rounded once for the totals
Decided by: agent, assumption not yet confirmed
Posted: 10027

Context
FR-22 says totals reconcile to the cent but not where rounding happens when quantity has 4 decimals and prices have cents.

Decision
Each position value (quantity times price) is rounded half-up to the cent once, then added to cash. Average cost keeps full precision.

Example
0.3333 shares at $10.01 is $3.336333, shown as $3.34. With $9,996.66 cash the total is $10,000.00 and the displayed rows add up to it.

Why
Displayed rows then add up to the displayed total, which is what reconciling to the cent means to a learner.

Rejected
Round only the grand total (rows would not add up). Truncate (conflicts with half-up in FR-15).

Impact
US-10 AC-5, AC-6; FR-15, FR-22, NFR-3, R-10; constitution principle IV.

Dependencies
The money ADR (US-30); US-8 uses the same rounding.

## S3-US11-1 | US-11+US-12 | product-manager | 2026-10-04
Title: US-11 and US-12 are built as one work package
Decided by: agent, assumption not yet confirmed
Posted: 10028

Context
The brief asks for 2 to 4 stories and EP-2 has five. US-11 and US-12 are each small.

Decision
Keep both IDs as separate stories (own criteria, own Jira item) but schedule them together as one package of about 1.5 hours.

Example
One test stops and restarts the container with TSLA held and unwatched, covering US-11 AC-1 and US-12 AC-7 together.

Why
It keeps the PRD's IDs and fits the 7.5-hour sprint.

Rejected
Merge them into one ID (breaks the PRD mapping). Give each its own sprint (too little work).

Impact
US-11, US-12; FR-4, FR-24, FR-25, FR-26.

Dependencies
US-8 and US-10 first; Sprint 2 supplies the watchlist.

## S4-US5-1 | US-5 | product-manager | 2026-10-04
Title: A stale price means the whole provider poll failed
Decided by: agent, assumption not yet confirmed
Posted: 10029

Context
FR-7 says a price is stale when the last provider poll failed, but not what happens when the provider answers and one ticker is missing.

Decision
A poll counts as failed only when the whole request fails (timeout, network error, HTTP 4xx or 5xx including 429, unparseable body). A failed poll marks every real-mode price stale. A poll that succeeds but omits a ticker leaves that ticker with its last value or 'no price'. The next successful poll clears the marks.

Example
At 10:00:00 the provider returns 429: all 10 tickers show their old prices with 'stale', and a buy of AAPL returns 400 'price is stale'. At 10:00:15 the poll succeeds and the marks clear.

Why
It matches the PRD wording literally, is testable with one fake-provider switch, and errs on the safe side by blocking trades when the provider is unhealthy.

Rejected
Per-ticker staleness by age (needs a threshold the PRD does not define). Per-ticker error tracking (more states for a 7.5-hour sprint).

Impact
US-5 AC-1, AC-2, AC-7; US-7 edge case; FR-7; the stale-price test.

Dependencies
US-7 (poll loop), the Sprint 5 confirm story, and the real-data failure ADR.

## S4-US5-2 | US-5 | product-manager | 2026-10-04
Title: The stale-price block lives in the shared trade path
Decided by: agent, assumption not yet confirmed
Posted: 10030

Context
FR-7 requires manual trades and Confirm to be blocked, but Confirm belongs to EP-3, a later sprint.

Decision
The stale or missing price check is implemented once in the shared trade path and returns 400 'price is stale' with no state change. Sprint 4 tests it through the manual trade endpoint and by calling the path directly; the Confirm behaviour is tested in Sprint 5.

Example
With the provider failing, a buy of 5 AAPL returns 400 and cash stays $10,000.00. Later, Confirm calls the same path and gets the same 400 while the proposal stays pending.

Why
One copy of the rule, and manual and confirmed trades share one path.

Rejected
Build a Confirm stub now (pulls EP-3 in). Check staleness in the route handler only (Confirm would need its own copy).

Impact
US-5 AC-6, AC-11, AC-12; FR-7, FR-31, FR-34a; the future Confirm story.

Dependencies
Sprint 3 trade path; Sprint 5 Confirm story; principle V.

## S4-US3-1 | US-3 | product-manager | 2026-10-04
Title: The mode label comes from the backend and is neutral until known
Decided by: agent, assumption not yet confirmed
Posted: 10031

Context
A page that renders before the first response could briefly show the wrong mode, the very mistake the label exists to prevent.

Decision
The backend exposes its mode in an API or stream field. The UI shows 'Loading' until it knows, and an unknown state if the backend is unreachable. It never defaults to 'Simulated prices'. In real mode the label stays 'Real market data' even when the provider fails.

Example
Real key set, backend slow: the header reads 'Loading', then 'Real market data' with 'Daily change'. The provider then fails and the label stays, while prices carry 'stale'.

Why
The label describes the source and the stale mark describes its health, so a failure never looks like a silent fallback.

Rejected
Default to 'Simulated prices' until known (wrong for real-mode users). Switch the label on provider failure (looks like a fallback, which FR-7 forbids).

Impact
US-3 AC-1, AC-5, AC-6; FR-8, NFR-7, R-2.

Dependencies
US-7 (mode), US-5 (stale mark), the Sprint 2 label component.

## S4-US7-1 | US-7 | product-manager | 2026-10-04
Title: One market-data interface, tested with a fake provider
Decided by: agent, assumption not yet confirmed
Posted: 10032

Context
The market-data code must sit behind one interface and tests may not need a real key.

Decision
The real provider and the simulator implement the same interface. Tests inject a fake provider that can succeed, fail, return 429, omit a ticker or return bad values. The price cache, stream and trade code contain no source-specific branches.

Example
A test makes the fake provider fail one poll and asserts that all prices go stale, a buy returns 400 'price is stale' and no simulator price appears.

Why
It keeps the one-interface rule testable and makes the stale-price test possible without a key.

Rejected
Mocking HTTP only (does not prove the interface is shared). Testing against the live provider (flaky on the free tier and not allowed without a key).

Impact
US-7, US-5; NFR-12, FR-53; principles II and VII.

Dependencies
The real-data failure ADR and the Sprint 3 simulator.

## S5-US13-1 | US-13..US-18 | product-manager | 2026-10-04
Title: Sprint 5 folds six stories into four
Decided by: agent, assumption not yet confirmed
Posted: 10033

Context
The assistant backend has six stories plus the mock LLM, which is too many for a 7.5-hour sprint.

Decision
US-18 (history) is built with chat in US-13, together with the mock LLM. US-16 (plain failure reasons) is built with confirm in US-15. IDs stay as labels.

Example
Building chat also saves each message, so after a restart the history returns the 2 earlier messages. A confirm with $1,000 cash and a $1,500 buy returns a plain error stating both amounts.

Why
US-18 and US-16 have no separate work apart from their parent, and the mock is a prerequisite for every test.

Rejected
Six separate stories (too small and coupled). Moving US-18 to Sprint 6 (the backend storage belongs here).

Impact
US-13, US-15, US-16, US-18; FR-27, FR-34a, FR-37, FR-52.

Dependencies
Sprint 6 delivers the screens; Sprint 3 supplies the trade path.

## S5-US14-1 | US-14 | product-manager | 2026-10-04
Title: The backend reports a '2% moved' flag
Decided by: agent, assumption not yet confirmed
Posted: 10034

Context
The warning card is built in Sprint 6, but the price-move rule needs backend data.

Decision
A proposal read returns the current price, the current estimate and a flag that is true only when the price moved more than 2.00%. The warning wording and display are left to the UI.

Example
A proposal for 10 AAPL estimated at $200.00 is read at $204.20 (2.10%): the flag is true and the new estimate is $2,042.00. At $204.00 (exactly 2.00%) it is false.

Why
It keeps the rule testable now and stops the UI recomputing it.

Rejected
Leave it all to the UI (untested rule). A server-side block (the user chose a single-click Confirm).

Impact
US-14, US-15; FR-31, FR-34; the Sprint 6 cards. The endpoint paths are the agent's proposal for the architect.

Dependencies
US-13 and the Sprint 4 price state.

## S5-US17-1 | US-17 | product-manager | 2026-10-04
Title: Confirm and reject work while the assistant is down
Decided by: agent, assumption not yet confirmed
Posted: 10035

Context
FR-36 says chat degrades but not what happens to existing pending proposals when the assistant is down.

Decision
Confirm and reject never call the LLM, so they keep working. Only the chat endpoint returns 503.

Example
A proposal for 5 MSFT is pending, the key is removed and the app restarts. Confirm still returns 200 and creates one trade with origin ai_confirmed.

Why
Principle II says only chat degrades, and a pending proposal is stored state.

Rejected
Block confirm while the assistant is down (contradicts principle II and goal G-3).

Impact
US-15, US-17; FR-36, FR-34a, FR-53.

Dependencies
US-15 and US-13.

## S6-US14-1 | US-14+US-15 | product-manager | 2026-10-04
Title: The 2% warning compares the live price with the proposal estimate
Decided by: agent, assumption not yet confirmed
Posted: 10036

Context
FR-31 says the card warns when the price moved more than 2% since the proposal, but not what is compared or when.

Decision
The card compares the live price with the estimate saved on the proposal and shows the warning, with the new estimate, while the card is pending. Confirm stays one click. Non-pending cards never show it.

Example
A proposal for 10 AAPL at $200.00 and a live price of $205.00 shows 'Price moved +2.5% since proposal. New estimate $2,050.00'. At $203.90 (1.95%) there is no warning.

Why
It follows the user's single-click choice and keeps the learner informed without a second step.

Rejected
An extra confirmation dialog (the user chose single click). Showing the warning only after the click (too late to help).

Impact
US-14, US-15 AC-5; FR-31.

Dependencies
The Sprint 5 estimate and the Sprint 2 price stream.

## S6-US13-1 | US-13+US-18+US-27 | product-manager | 2026-10-04
Title: AI watchlist changes show as plain inline lines
Decided by: agent, assumption not yet confirmed
Posted: 10037

Context
FR-35 applies assistant watchlist changes without confirmation and shows them inline; the constitution covers cash, positions and trades only.

Decision
The chat shows one plain line per change ('Added PLTR to watchlist') and the watchlist updates. There is no card and no Confirm. Unwatching never touches a position.

Example
The user asks 'watch PLTR': the reply shows 'Added PLTR to watchlist' and PLTR appears in the watchlist.

Why
It follows FR-35 and keeps friction low where no money changes. The assumption that these need no confirmation is still open with the user.

Rejected
A confirm card for watchlist changes. Silent changes with no note (FR-35 requires them to be shown).

Impact
US-13 AC-5; FR-35, FR-26.

Dependencies
US-2 and the Sprint 5 chat response.

## S6-US27-1 | US-13+US-18+US-27 | product-manager | 2026-10-04
Title: The disclaimer is always visible in the chat panel
Decided by: agent, covered by PRD approval
Posted: 10038

Context
The 'not financial advice' note must be visible in the chat panel, and could be lost in states such as 'assistant unavailable'.

Decision
The note is part of the panel frame, not a message, so it renders in every state: empty, loading, normal, unavailable and error.

Example
With no OPENROUTER_API_KEY the chat says 'Assistant unavailable' and 'Not financial advice' is still on screen.

Why
The rule is testable in one place and cannot be lost by a state change. The user confirmed the note on 2026-10-04.

Rejected
Showing it only under assistant replies (vanishes when the assistant is down). A one-time dismissible banner (it must stay visible).

Impact
US-13 AC-1, US-16 AC-1; FR-51; risk R-3.

Dependencies
Sprint 6 chat and failure stories.

## S6-US15-1 | US-14+US-15 | product-manager | 2026-10-04
Title: A conflict answer updates the card to the true state
Decided by: confirmed in part: the conflict rules are covered by PRD approval; the expired case is an assumption not yet confirmed
Posted: 10039

Context
The browser can hold an old card, for example after the 5 minutes pass while the page is open, and the server then answers 409.

Decision
On a 409 the UI shows the proposal's real state in plain words ('This proposal expired') and removes Confirm and Reject. It never shows 'Confirmed'. Expiry is read from the server, not a browser timer alone.

Example
A proposal made at 10:00:00 is still open at 10:06:10. The user clicks Confirm, the server returns 409 expired, the card shows 'Expired' and cash is unchanged.

Why
It protects the rule that no AI trade happens without consent, and the learner must not believe a trade happened when it did not.

Rejected
Retrying automatically (an expired proposal cannot succeed). Hiding the error (the learner would not know why).

Impact
US-14, US-15 AC-6; FR-34, FR-34a; the expiry test.

Dependencies
The Sprint 5 confirm API.

## S6-US16-1 | US-16+US-17 | product-manager | 2026-10-04
Title: A stale price on Confirm keeps the card pending
Decided by: agent, covered by PRD approval
Posted: 10040

Context
A stale or missing price blocks Confirm with 400 'price is stale' and the proposal stays pending, with the expiry clock still running; the user confirmed both on 2026-10-04.

Decision
The card stays Pending with Confirm active and says 'Price is stale, try again when prices refresh'. It is not shown as Failed. It still expires at 5 minutes.

Example
The price stream drops while the user clicks Confirm on 5 TSLA: the card stays Pending with the message. Prices return at minute 3 and the user confirms. At minute 6 the same card would show Expired.

Why
It does not punish a temporary stale price and tells the learner why nothing happened.

Rejected
Marking the card Failed (the rules keep it pending). Pausing the expiry clock (the user chose to keep it running).

Impact
US-16, US-17 and the US-14, US-15 stale case; FR-7, FR-34, FR-34a.

Dependencies
The Sprint 2 stale marker and the Sprint 5 confirm API.

## S7-US21-1 | US-21 | product-manager | 2026-10-04
Title: Non-explain chat messages are logged only while the assistant is down
Decided by: agent, assumption not yet confirmed
Posted: 10041

Context
FR-42 says unavailable chat messages are logged as chat_unclassified but is silent on non-explain messages while the assistant is up.

Decision
While the assistant is up, only messages classified as explain add a row. While it is down, every chat message adds one chat_unclassified row.

Example
Assistant up and the learner types 'what is a stock split?': no row. Assistant down, same text: one row, ticker empty, outcome unavailable.

Why
It keeps the count of real explain requests clean while the success measure still sees outages.

Rejected
Logging every message (inflates counts, stores more than needed). Not logging while down (hides outages).

Impact
US-21 AC-5, AC-6; US-22 AC-5; FR-42; risk R-5.

Dependencies
Sprint 5 (503 path and intent field) and US-22.

## S7-US19-1 | US-19 | product-manager | 2026-10-04
Title: The server supplies the figures; no price means abstain
Decided by: agent, covered by PRD approval
Posted: 10042

Context
A held position can have a missing or stale price, and the model could fill the gap with an invented number.

Decision
The server supplies the figures. With no price, P&L and share show 'n/a', the outcome is abstained, and the model is not trusted for numbers.

Example
The learner holds 5 NVDA with no price: the reply says the price is unavailable, P&L is 'n/a' and the log row has outcome abstained.

Why
Principle III requires 'n/a', never 0, and the assistant must abstain when it cannot ground an answer.

Rejected
Letting the model estimate a price (invented numbers). Returning a 400 (hides the case from the log).

Impact
US-19, US-21; FR-23, FR-40; NFR-9.

Dependencies
Sprint 3 and Sprint 4 stale handling, and US-21.

## S7-US22-1 | US-22 | product-manager | 2026-10-04
Title: The trend readout is a read-only endpoint
Decided by: agent, assumption not yet confirmed
Posted: 10043

Context
The surface for the readout is still open (PRD question Q-6), and FR-43 allows an endpoint or a documented query.

Decision
Build GET /api/explain/trend with no UI. Confirm rate is confirmed over proposed, and empty when nothing was proposed.

Example
4 proposals with 3 confirmed returns 0.75. With no proposals it returns null, not 0.

Why
It is the smallest increment that fits the sprint and can be tested without a UI. A rate of 0 would mislead.

Rejected
A dashboard (too large, out of scope). A documented SQL query only (no automated test).

Impact
US-22; FR-43, G-1, R-4.

Dependencies
US-21, the Sprint 3 trade origin and the Sprint 5 proposal statuses.

## S8-US31-1 | US-31+US-32 | product-manager | 2026-10-04
Title: Sprint 8 adds two new stories
Decided by: agent, assumption not yet confirmed
Posted: 10044

Context
The PRD has no story for the accessibility pass, the secrets-in-logs check, the stop-and-start persistence check or the README quick-start.

Decision
Add US-31 (keyboard and contrast pass, EP-6) and US-32 (release readiness: secrets in logs, persistence check, README, EP-5). The Sprint 8 drafter numbered them US-30 and US-31, which clashed with the Sprint 1 money story, so they were renumbered during planning.

Example
US-32 starts the app with fake keys, forces an LLM error and searches logs, API bodies, the SQLite file and the UI for the keys. Any hit fails the story.

Why
Each check needs its own testable criteria and Jira item, and folding them into earlier stories would reopen stories those sprints closed.

Rejected
Folding them into the test-suite story (too large, mixes concerns). Five stories (too much overhead for 7.5 hours).

Impact
US-31, US-32 join EP-6 and EP-5; they trace to NFR-8, FR-49, NFR-10, FR-24, FR-25, FR-45, G-4. The PRD story list does not yet include them.

Dependencies
US-6, US-23, US-24, US-25, US-28 and Sprints 4, 6, 7.

## S8-US6-1 | US-6 | product-manager | 2026-10-04
Title: Sparkline buffer cap and stale behaviour
Decided by: agent, assumption not yet confirmed
Posted: 10045

Context
FR-11 says sparklines show prices since page load but not how many points to keep or what happens when prices are stale or missing.

Decision
Keep a capped buffer (assumed last 120 points per ticker). While prices are stale or the stream is disconnected, keep the last points with the stale marker. For a ticker with no price, draw nothing and show 'no price'. Nothing is persisted.

Example
AAPL has received 150 events, so the sparkline shows the latest 120. The stream drops: the line stays, the row shows 'stale', no points are added.

Why
A cap bounds memory; keeping the line with the stale marker is honest and keeps the trend; no line for 'no price' avoids drawing a fake zero.

Rejected
An unbounded buffer. Hiding the sparkline when stale. Persisting history (out of scope).

Impact
US-6 AC-3 to AC-6; FR-11, FR-7, NFR-7.

Dependencies
US-4 and US-5 (stale marker) and the Sprint 2 rows.

## S8-US28-1 | US-28 | product-manager | 2026-10-04
Title: The test suite is gated by one command, not a named CI system
Decided by: agent, assumption not yet confirmed
Posted: 10046

Context
FR-53 says the suite must pass in CI, but neither the PRD nor the constitution names a CI system (open TODO).

Decision
The criterion is: one documented command runs the whole suite on a clean checkout with no keys and exits non-zero if any G-2 or G-3 test fails. Wiring it into a specific CI system waits until the user names one.

Example
No keys, fresh clone: the command runs the transition-table, race and reconciliation tests and exits 0. If Confirm is broken so a double-confirm creates two trades, it exits 1.

Why
It makes the story testable now, lets any CI run it later and does not invent a platform.

Rejected
Choosing GitHub Actions (a decision the user has not made). Keeping 'passes in CI' (untestable without a named system).

Impact
US-28 AC-12; FR-53; constitution principle VII. A later story wires CI once chosen.

Dependencies
Earlier sprints' tests and the mock LLM.

## Story requirements decisions | 2026-10-04
Recorded from the Decisions blocks returned by the technical-product-manager runs that wrote the Functional and Non-Functional Requirements tables. Duplicates of decisions already recorded above were left out.

## S1-US23-2 | US-23+US-26 | technical-product-manager | 2026-10-04
Title: Unknown API paths return a JSON 404
Decided by: agent, assumption not yet confirmed
Posted: 10047

Context
The criterion says an unknown /api/ path returns a JSON 404 rather than the HTML page, but not what the JSON looks like.

Decision
FR-1.8 requires a JSON 404, and the body is assumed to be {"error": "..."} to match the other API errors.

Example
GET /api/nope returns 404 with Content-Type application/json and a body such as {"error": "not found"}, not the app's index page.

Why
Without a JSON 404 a mistyped API path would return a 200 HTML page and fail confusingly; one error shape keeps later sprints consistent.

Rejected
Leave the body unspecified (untestable beyond content type). A plain-text 404 (inconsistent with the other errors).

Impact
FR-1.8, US-23 AC-2, and API error handling in later sprints.

Dependencies
Constitution principle V (error format).

## S1-US25-3 | US-25+US-24 | technical-product-manager | 2026-10-04
Title: Two numeric time limits kept from the sprint criteria
Decided by: agent, assumption not yet confirmed
Posted: 10048

Context
The sprint criteria give 10 seconds to fail on a bad database and 1 second for the health response, while the PRD keeps latency qualitative (no numeric latency target in v1, confirmed by the user).

Decision
Keep both numbers as requirements (NFR-1.5 and NFR-1.8), cite the sprint criterion as the source and tag them as unconfirmed. Add no other numeric targets.

Example
A corrupt database is mounted: the container must exit non-zero with a message within 10 seconds. With no keys, GET /api/health must answer 200 within 1 second.

Why
The sprint plan, which the user approved, states them and they are testable; dropping them would leave two acceptance criteria uncovered.

Rejected
Drop the numbers. Present them as PRD targets (contradicts the qualitative PRD).

Impact
NFR-1.5, NFR-1.8, US-25 AC-4, US-24 AC-1. If the user relaxes them, only these two rows change.

Dependencies
PRD NFR-1, FR-46 and FR-50.

## S2-US4-1 | US-4 | technical-product-manager | 2026-10-04
Title: A ticker added later takes its first price as its change baseline
Decided by: agent, assumption not yet confirmed
Posted: 10049

Context
'Change since start' uses the price at container start, but a ticker added later has no price at start.

Decision
Its baseline is the first price it receives, so it reads 0.00% at that moment and resets on the next restart like the others.

Example
The user adds PLTR at 12:00 and its first price is $85.00; PLTR reads 0.00%, and at $85.85 it reads +1.00%.

Why
One rule for every ticker: change is measured from the first price seen since start.

Rejected
Show 'n/a' until restart (the learner sees no movement). Use the seed price (never seen by the learner).

Impact
FR-2.36, FR-2.37, US-4.

Dependencies
PRD FR-8 and O-6; Sprint 4 real mode uses previous close instead.

## S2-US4-2 | US-4 | technical-product-manager | 2026-10-04
Title: A change that rounds to zero is shown as 0.00%
Decided by: agent, assumption not yet confirmed
Posted: 10050

Context
A tiny negative change such as -0.004% would round to -0.00% and show a minus sign on a flat price; the PRD sets no rounding for percentages.

Decision
Change % is rounded half-up to 2 decimals on exact decimal values, and a result that rounds to zero shows as '0.00%' with no sign.

Example
Baseline $100.00 and price $99.996 gives -0.004%, shown as '0.00%', not '-0.00%'.

Why
It matches the half-up rule the PRD uses for money and avoids a misleading sign.

Rejected
Truncating toward zero (differs from the money rule). Showing '-0.00%' (the plan forbids it).

Impact
FR-2.35, FR-2.39, NFR-2.14, US-4.

Dependencies
Money ADR (US-30); Sprint 3 profit and loss percentages should use the same rule.

## S2-US5-2 | US-5 | technical-product-manager | 2026-10-04
Title: A closed or errored stream counts as disconnected
Decided by: agent, assumption not yet confirmed
Posted: 10051

Context
The PRD makes prices stale when the stream is disconnected but does not say how the screen detects that, and a silence timer is still open.

Decision
The screen treats a stream error or close as 'not connected', shows Reconnecting then Disconnected, and sets no silence timer until the user picks a threshold.

Example
The backend stops: the dot turns yellow 'Reconnecting' and every price shows 'stale' with its last value.

Why
It needs no invented number and covers the common failure.

Rejected
A fixed 5-second silence timer now (only a suggestion). No detection (stale prices would look live).

Impact
FR-2.43, FR-2.44, FR-2.46, US-5.

Dependencies
Sprint 4 stale rules add provider failure.

## S3-US8-4 | US-8 | technical-product-manager | 2026-10-04
Title: The client cannot set the fill price
Decided by: agent, assumption not yet confirmed
Posted: 10052

Context
The criterion says the fill price is read inside the same transaction as the cash change, but not whether the client may send a price.

Decision
The manual trade request carries only ticker, side and quantity. Any price field is ignored and the server's current price is the fill price.

Example
A request with price 1.00 while the app price is $100.00 fills at $100.00 and cash falls by $1,000.00.

Why
It keeps the fill price server-owned and safe against untrusted input.

Rejected
Accept a client price as a limit or slippage guard (adds an order type the PRD excludes).

Impact
FR-3.7, NFR-3.3; the Sprint 5 confirm path also fills at the server price.

Dependencies
The shared execute function; the money ADR.

## S3-US10-2 | US-10 | technical-product-manager | 2026-10-04
Title: Rounding of position value and P&L percentage
Decided by: agent, assumption not yet confirmed
Posted: 10053

Context
The criteria say each position value is rounded once and rows add up to the total, but P&L percentage rounding is not defined.

Decision
Position value is rounded half-up to the cent once, P&L in dollars is rounded half-up to the cent, and P&L percent is rounded half-up to 2 decimals.

Example
10 AAPL at average $100.00 and price $110.00 gives value $1,100.00, P&L +$100.00 and +10.00%.

Why
It reuses the half-up rule already used for trades, so displayed rows reconcile to the displayed total.

Rejected
Round only the total (rows may not add up).

Impact
FR-3.32, FR-3.36, FR-3.37, NFR-3.9.

Dependencies
Money ADR (US-30); the Sprint 8 reconciliation test.

## S3-US9-2 | US-9 | technical-product-manager | 2026-10-04
Title: Quantity must be a JSON number
Decided by: agent, assumption not yet confirmed
Posted: 10054

Context
The criteria reject 'abc' as a quantity, and a numeric string is listed as undecided.

Decision
The API accepts quantity only as a JSON number. A numeric string returns 400 naming the rule, and the screen converts typed input to a number before sending.

Example
{"quantity": "10"} returns 400 'quantity must be a number'; {"quantity": 10} is accepted.

Why
It is strict, simple to test and treats all input as untrusted.

Rejected
Coerce numeric strings (hides client bugs and widens NaN and Infinity cases).

Impact
FR-3.21, FR-3.23, NFR-3.3.

Dependencies
The trade ticket; Sprint 5 validates model-supplied trade fields with the same rule.

## S5-US13-2 | US-13 | technical-product-manager | 2026-10-04
Title: How a test selects each mock LLM reply
Decided by: agent, assumption not yet confirmed
Posted: 10055

Context
The criteria require four deterministic mock replies but do not say how a test or demo chooses one.

Decision
The engineer picks one documented trigger convention (for example a message prefix) and uses it for every mock test. The same trigger always gives the same reply.

Example
A message starting '[mock:failure]' returns 503; one starting '[mock:propose]' returns one pending proposal.

Why
Tests need a predictable way to reach each case with no real LLM.

Rejected
Random replies (break repeatable tests). Hard-coding by ticker (couples the mock to seed data).

Impact
FR-5.4, FR-5.40, NFR-5.3; Sprint 8 reuses it.

Dependencies
Sprint 6 UI tests and Sprint 8 suite.

## S5-US17-2 | US-17 | technical-product-manager | 2026-10-04
Title: The user's message is not saved when chat returns 503
Decided by: agent, assumption not yet confirmed
Posted: 10056

Context
The criterion says each 503 case has no state change, and does not say whether the user's own message counts as state.

Decision
The user message is not stored when the assistant is unavailable, and a late reply after the timeout is discarded with nothing saved.

Example
The learner sends 'Should I buy AAPL?', the model times out at 30 seconds, and the history does not contain that message.

Why
It matches the literal 'no state change' wording and keeps history to completed exchanges.

Rejected
Save the message and mark it failed (adds a status the PRD does not define).

Impact
FR-5.42, FR-5.44; Sprint 6 must keep the typed text so the learner can resend.

Dependencies
Sprint 7 logs unavailable requests separately.

## S5-US14-2 | US-14 | technical-product-manager | 2026-10-04
Title: How the 2% price-move flag is calculated
Decided by: agent, assumption not yet confirmed
Posted: 10057

Context
The PRD gives a 2% warning threshold but not the baseline or the rounding.

Decision
The flag is true when the absolute difference between the current price and the estimate, divided by the estimate, is above 2.00% in exact decimal arithmetic. It is false at exactly 2.00%.

Example
Estimate $100.00 and price $102.00 is exactly 2.00%, so false; at $102.01 it is 2.01%, so true.

Why
The criterion says 'true only above 2.00%', which needs a stated baseline to test at the boundary.

Rejected
Compare with the price at the last read (depends on timing). Round to whole percent (hides 2.00 to 2.49).

Impact
FR-5.19 and the Sprint 6 warning.

Dependencies
Sprint 6 cards; the money ADR.

## S6-US14-2 | US-14+US-15 | technical-product-manager | 2026-10-04
Title: Money on proposal cards comes from the server
Decided by: agent, assumption not yet confirmed
Posted: 10058

Context
The card shows the estimate, total, cash before and after and the price-move warning, and the PRD does not say which side computes them.

Decision
The server supplies every money figure and the percent moved. The browser only displays them, and the 2% threshold is decided by the server.

Example
A proposal to buy 10 AAPL at an estimate of $110.00 shows cash before $10,000.00 and cash after $8,900.00, as given by the server.

Why
One place rounds half-up and applies the 2% rule, so display and execution cannot disagree.

Rejected
Compute cash after and the percent in the browser (a second rounding rule and float risk).

Impact
NFR-6.5, FR-6.15, FR-6.23; needs matching fields in the Sprint 5 API.

Dependencies
Sprint 5 proposal read contract.

## S6-US14-3 | US-14+US-15 | technical-product-manager | 2026-10-04
Title: Card expiry is read from the server, with no polling
Decided by: agent, assumption not yet confirmed
Posted: 10059

Context
Expiry is evaluated only when a proposal is read or confirmed, and the sprint forbids a browser timer.

Decision
Cards refresh on page load, after a confirm or reject response and after a new chat reply, and nothing else. An open card can show 'Pending' past 5 minutes until the next of those events.

Example
A proposal is created at 10:00; at 10:07 the user clicks Confirm, the server answers 409 and the card shows 'Expired'.

Why
It follows the proposal rules literally and adds no new behaviour.

Rejected
A periodic re-read (extra load the PRD does not ask for).

Impact
FR-6.26, FR-6.27, FR-6.28; the expiry tests. Raised with the user as an open question.

Dependencies
PRD FR-34 and FR-34a; Sprint 5 endpoints.

## S6-US16-2 | US-16+US-17 | technical-product-manager | 2026-10-04
Title: Fate of the failed message in the thread is left open
Decided by: agent, assumption not yet confirmed
Posted: 10060

Context
The screen shows a sent message at once, and keeps the typed text on a 503, but does not say whether the echoed message stays in the thread.

Decision
Only what the sprint states is specified (the typed text is kept). Whether the echoed message stays is left open as a question.

Example
The user types 'buy 5 TSLA' while the assistant is down: the input still holds the text and 'Assistant unavailable' shows.

Why
Inventing the behaviour would add a requirement the PRD does not source.

Rejected
Remove the message. Keep the message. Each needs the user's choice.

Impact
FR-6.2, FR-6.34, FR-6.35; chat tests on the 503 path.

Dependencies
Sprint 5 (a 503 saves nothing).

## S7-US19-2 | US-19 | technical-product-manager | 2026-10-04
Title: Share of portfolio formula
Decided by: agent, assumption not yet confirmed
Posted: 10061

Context
The PRD asks for 'share of portfolio' in an explanation but not what it is a share of; the story's example is total value $2,100.00 and share 52.38%.

Decision
Share of portfolio is position value divided by total portfolio value (cash plus all position values), shown to 2 decimals.

Example
10 AAPL at $110.00 is $1,100.00; cash $1,000.00 makes the total $2,100.00; 1,100 / 2,100 = 52.38%.

Why
It is the only reading that reproduces the story's example.

Rejected
Share of invested positions only (would give 100% with one position). Share of cost basis (ignores the price).

Impact
FR-7.4, FR-7.5, FR-7.6.

Dependencies
Sprint 3 portfolio total.

## S7-US20-2 | US-20 | technical-product-manager | 2026-10-04
Title: 'Ticker format' means the watchlist rule
Decided by: agent, assumption not yet confirmed
Posted: 10062

Context
The story requires 'cannot ground that ticker' for an unknown ticker or one not matching the format, but the PRD defines no format.

Decision
'Format' means the ticker validation rule already used for the watchlist (Sprint 2), applied server-side to tickers from the button and from model output.

Example
'ZZZZZZ' does not match and returns 'cannot ground that ticker'; 'MSFT' matches but is not held, so it returns 'no position is held in MSFT'.

Why
It avoids a second rule that could disagree with the watchlist.

Rejected
A new rule for explain only. No format check at all.

Impact
FR-7.18, FR-7.21, NFR-7.7.

Dependencies
Sprint 2 watchlist validation.

## S7-US22-2 | US-22 | technical-product-manager | 2026-10-04
Title: Trend scope: UTC days and one overall confirm rate
Decided by: agent, assumption not yet confirmed
Posted: 10063

Context
The trend story leaves open whether the confirm rate is per day or overall, and which days are listed; who reads it is also open (Q-6).

Decision
The endpoint lists UTC days that have at least one explain row or trade, returns one overall confirm rate over the requested range, counts manual and ai_confirmed trades, and is an endpoint only.

Example
Days 2026-10-01 and 2026-10-03 are listed and 2026-10-02 is not. With 4 proposals, 3 confirmed, 1 pending, the rate is 0.75.

Why
The guard needs trades and active days beside explain counts, and a single rate matches the story's example.

Rejected
A per-day confirm rate (sparse). Listing every calendar day. Building a screen (outside this sprint).

Impact
FR-7.39, FR-7.41, FR-7.42, FR-7.43.

Dependencies
Sprint 5 proposal statuses and trade origin; Q-6 is still open.

## S8-US28-2 | US-28 | technical-product-manager | 2026-10-04
Title: Expiry and stale tests control the clock
Decided by: agent, assumption not yet confirmed
Posted: 10064

Context
The suite must test the 5-minute expiry and that expiry is checked before the stale-price check; waiting 5 real minutes would be slow and flaky.

Decision
The suite sets time and price freshness through the test harness and never waits on real elapsed time.

Example
The test creates a proposal at t0, moves the clock to t0 plus 5 minutes 1 second and makes the price stale; Confirm returns 409 'expired', not 400.

Why
It keeps the suite fast and repeatable and still checks the exact behaviour.

Rejected
Real sleeps (slow, flaky). Testing only the stale case (does not prove the order).

Impact
FR-8.18, FR-8.19, NFR-8.5; needs an injectable clock in Sprint 5.

Dependencies
Sprint 5 proposal store; Sprint 4 stale handling.

## S8-US32-2 | US-32 | technical-product-manager | 2026-10-04
Title: A pending proposal across a restart is tested inside the expiry window
Decided by: agent, assumption not yet confirmed
Posted: 10065

Context
The persistence check needs a pending proposal to be identical after a restart, but a proposal expires 5 minutes after creation and the clock runs while the app is down.

Decision
The restart in the test happens within 5 minutes of the proposal's creation, so it is still pending; the beyond-5-minutes case is covered by the expiry tests.

Example
A proposal is created at 10:00:00, the app stops at 10:01:00 and starts at 10:02:00, and the proposal is still pending with the same id, ticker, side and quantity.

Why
It keeps the persistence check from conflicting with the expiry rule.

Rejected
Expect pending regardless of time (contradicts the expiry rule). Leave pending proposals out of the check.

Impact
FR-8.39 and FR-34, FR-37.

Dependencies
Sprint 5 proposal store.

## Spec key decisions posted to Jira | 2026-10-04
Key decisions from the Sprint 1-3 spec runs (user-confirmed, or changing scope, safety or a cross-sprint interface) were posted as Jira comments 10066-10075 on DP-10, DP-11, DP-12, DP-14, DP-17, DP-18, DP-19, DP-20: SPEC-S1-ENV, SPEC-S1-AVGCOST, SPEC-S1-APPCONTRACT, SPEC-S2-SILENCE, SPEC-S2-STREAMPROVIDER, SPEC-S2-TRACKED, SPEC-S3-LIVEPRICE, SPEC-S3-ZEROAMOUNT, SPEC-S3-INCOMPLETE, SPEC-S3-BUTTONS. All other decisions in planning/scratchpad/spec-notes/* stay unposted (not key). Spec links (14 web links, ids 10000-10013) point at commit ddc29252b5940a50b264236dde555c6d50219d23.


---

## S1-PREFLIGHT-1 | Sprint 1 | sprintkit-implement (orchestrator) | 2026-10-10
Title: Sprint 1 story-point estimates (preflight, before coding)
Decided by: agent
Supersedes: none
Posted: not posted (preflight note)

Context
Plan file has no **Estimate:** lines for Sprint 1, so sprintkit-implement Step 2b requires estimates be captured before implementation.

Decision
- S1-1 Backend skeleton (FastAPI/uv): 3 points
- S1-2 SQLite schema/lazy-init/seed: 5 points
- S1-3 Market-data interface contract: 3 points
- S1-4 Minimal Docker skeleton: 3 points
- S1-5 Frontend skeleton (Next.js static export): 3 points
- Sprint total: 17 points

Why
S1-2 carries the concurrency/durability/seed surface (most complex); the rest are flat scaffolding.

Impact
PR description story-point table; jira-comments only (no Jira field set without approval).

---

## S1-DECISION-1 | S1-2 | software-engineer | 2026-10-10
Title: DB_PATH resolved fresh at init_db() call time, not import time
Decided by: agent
Supersedes: none
Posted: not posted (not key)

Context
connection.py computes DB_PATH at import time from os.environ. The FastAPI lifespan calls init_db() which would otherwise pick up the import-time value, so any test that monkeypatches DB_PATH after import could not redirect lazy-init — risking the real ./db/ being written during tests.

Decision
init_db() (schema._default_path) resolves the path via db.connection.resolve_db_path() at call time (fresh env read). The module-level DB_PATH constant remains exported for the public API.

Why
Keeps tests isolated from the developer's real db/ directory (Constitution Principle IV — never corrupt real state), while preserving the spec §3.2 "overridable via DB_PATH env var" contract.

Impact
backend/db/schema.py; backend/tests/conftest.py sets DB_PATH per-test.

---

## S1-DECISION-2 | S1-3 | software-engineer | 2026-10-10
Title: Factory placeholder stubs maintain a real tracked-ticker set
Decided by: agent
Supersedes: none
Posted: not posted (not key)

Context
Spec §3.4 D4 says factory.py returns placeholder stubs (raise only on start()). TC-1.17 requires track("ZZZZ-nonstandard") to succeed and appear in tracked_tickers(), which a pure no-op stub would fail.

Decision
_SimulatorProviderSelection and _MassiveProviderSelection share a _SelectionStub base that keeps an in-memory set for track/untrack/tracked_tickers, returns None from get_price, and raises NotImplementedError only from start().

Why
Honours the interface contract (arbitrary ticker acceptance) before Sprint 2/4 land, without inventing simulator/Massive behaviour (still no GBM/HTTP code — TC-1.21 greps clean).

Impact
backend/market_data/factory.py; test_market_data_contract.py TC-1.17.

---

## S1-DECISION-3 | S1-4 | devops-engineer | 2026-10-10
Title: Docker integration test guarded by a Docker-availability skip
Decided by: agent
Supersedes: none
Posted: not posted (not key)

Context
TC-1.18/TC-1.22 require a running Docker daemon. The dev machine's daemon socket was not running, so an unguarded subprocess test would hang/fail.

Decision
test_docker_skeleton.py sets pytestmark = skipif(not _docker_available()) (checks `docker info`). When the daemon is present the test builds the image, runs with a bind mount, asserts health + host-visible db file + no-reseed across stop→re-run.

Why
Keeps the default `pytest` run deterministic on daemonless machines while preserving the full Docker proof when Docker is up.

Impact
backend/tests/test_docker_skeleton.py.

---

## S1-DECISION-4 | S1-5 | frontend-developer | 2026-10-10
Title: Frontend pinned to Next 14 / React 18 / Node >=20
Decided by: agent
Supersedes: none
Posted: not posted (not key)

Context
Spec §3.6 pins Node 20 (idea.md §11) and npm as the package manager; no feature components ship this sprint.

Decision
package.json pins next 14.2.15, react 18.3.1, engines.node ">=20", and outputs a bare app/layout.tsx + app/page.tsx scaffold. `npm run build` produced frontend/out/index.html (static export, `output: 'export'`).

Why
Satisfies ADR-002 (static export, no SSR/ISR) and FR-1.13 (no feature components) with the smallest possible surface Sprint 5+ builds into.

Impact
frontend/package.json, next.config.js, tsconfig.json, app/layout.tsx, app/page.tsx, app/globals.css.

---

## S1-PEER-REVIEW | Sprint 1 | software-engineer (self, via software-engineer peer-review agent) | 2026-10-10
Title: Internal peer-review gate — BLOCK on gitignore/dockerignore, fixes applied, PASS
Decided by: agent
Supersedes: none
Posted: not posted (internal gate note)

Context
sprintkit-implement Step 8 requires the internal peer-review gate to complete before PR handoff. A software-engineer peer-review agent reviewed the Sprint 1 diff.

Decision
Verdict BLOCK, solely on B1/B2: an unanchored `db/` pattern in `.gitignore` and `.dockerignore` would (a) ignore `backend/db/` source from git and (b) drop it from the Docker build context. Applied B1 (`db/` -> `/db/` in `.gitignore`), B2 (`db/` -> `/db/` in `.dockerignore`), M1 (`get_connection()` lazy-resolves DB_PATH instead of freezing it at import), M2 (UNIQUE-constraint test strengthened to assert exact {user_id, ticker} columns), and N3 (grep gains `-I` to skip .pyc binaries in TC-1.21). N1/N2 accepted as nits (no action).

Example
`git check-ignore backend/db/schema.py` now reports not-ignored; full suite 26 passed, 1 skipped (Docker daemon not up).

Why
Constitution Principle IV (durable data) and the SPRINT-4 factory-wiring decision depend on `backend/db/` and `backend/market_data/` being tracked and copied into the image.

Rejected
Leaving the unanchored `db/` (would silently drop source from git and the image).

Impact
.gitignore, .dockerignore, backend/db/connection.py, backend/tests/test_db_schema.py, backend/tests/test_market_data_contract.py.

Addressing
B1, B2, M1, M2, N3 (all applied). N1, N2 (nits, no action).
