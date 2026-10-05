```

## Remaining Gaps

None. No Q, C or unconfirmed A is left.

One point for the caller to check: D7 is my own decision, not a user answer. A heartbeat sent as an SSE comment cannot be seen by the browser's `EventSource`, so it cannot reset the 5 s silence timer. To keep an empty watchlist from showing Reconnecting, the silence timer is suspended while the watchlist is empty. This follows from the confirmed A8 and A12. If the user would rather send the heartbeat as a named event, FR-2.48, AC-2.33 and TC-2.49 change.

## Decisions

**US-5 | Connection indicator slips first if Sprint 2 overruns | user-confirmed**
Decided by: user-confirmed, confirmed by the user on 2026-10-04
Context: Sprint 2 is estimated at about 9.5 h against a 7.5 h budget. The sprint plan said the Simulated prices label (US-3) and the connection indicator (US-5) would both slip to Sprint 3 first. Slipping US-3 would let the learner mistake simulated prices for real ones.
Decision: All five stories stay in Sprint 2. If time runs out, only US-5 (S2-5) moves to Sprint 3. US-3 (S2-3) stays whatever happens.
Example: On day 4 the sprint is 2 h behind. The team moves S2-5 (the Connected, Reconnecting or Disconnected text and the stale markers) to Sprint 3. The header still reads "Simulated prices", and prices still flash and show change since start.
Why: The label is the honesty rule in Constitution III. Keeping all five stories first is the user's recommended answer.
Rejected: Slipping US-3 and US-5 as the plan said, because that removes the label. Slipping US-5 only was kept as the fallback, not the starting position.
Impact: US-3, US-5. FR-2.29 to FR-2.31, NFR-2.9 and NFR-2.10 stay in Sprint 2. FR-2.41 to FR-2.48, NFR-2.15, NFR-2.16, AC-2.27 to AC-2.31, AC-2.33, TC-2.36 to TC-2.41, TC-2.49 and TC-2.50 move together if US-5 slips. Recorded as D8 and in section 8 of the spec.
Dependencies: Sprint 3 blocks trades on stale prices and reads the stale state that US-5 provides, so Sprint 3 must take over S2-5 if it moves. Constitution III.

**US-5 | Heartbeat comment does not feed the 5 s silence timer | agent**
Decided by: agent, assumption, not yet confirmed
Context: The user confirmed that the UI shows Reconnecting after 5 s of stream silence (A8). They also confirmed that an empty watchlist stream sends a 5 s heartbeat comment (A12). Browsers do not pass SSE comment lines to page code, so the heartbeat can never reset the silence timer.
Decision: The silence timer runs only while the watchlist is not empty and is suspended while it is empty. The heartbeat comment stays on the server to keep the connection open. This adds FR-2.47 (silence rule) and FR-2.48 (heartbeat).
Example: The learner removes all 10 tickers. The stream sends `: heartbeat` every 5 s and no price events. The UI stays Connected and does not flip to Reconnecting at 5.1 s. Adding one ticker restarts the timer.
Why: Without this, A8 and A12 together would show Reconnecting on every empty watchlist.
Rejected: Sending the heartbeat as a named event, because the user confirmed a comment. Dropping the heartbeat, because the user confirmed it. Applying the silence timer to an empty watchlist, because that wrongly shows Reconnecting.
Impact: US-5. FR-2.47, FR-2.48, AC-2.31, AC-2.33, EC-2.22, EC-2.25, EC-2.32, TC-2.41, TC-2.49, TC-2.50. Recorded as D7.
Dependencies: A8, A12 and decision D6 (connection states). Touches `frontend/src/components/watchlist/usePriceStream.ts` and `backend/app/api/stream.py`.

**US-1 | Sprint 2 files outside the first Touches list are now allowed | user-confirmed**
Decided by: user-confirmed, confirmed by the user on 2026-10-04
Context: The first Touches list left out `backend/app/main.py`, the page that mounts the components, and test files. The spec flagged this as conflict C1.
Decision: The Sprint 2 Touches in planning/sprint.md now also lists `backend/app/main.py`, `frontend/src/app/**`, `backend/tests/**` and `frontend/tests/**`. The spec's test paths moved to `frontend/tests/components/**` and `frontend/tests/e2e/**`.
Example: TC-2.22 now lives at `frontend/tests/components/watchlist/AddTickerForm.test.tsx`. It was `frontend/src/components/watchlist/__tests__/AddTickerForm.test.tsx`.
Why: The work cannot run without registering the routers and mounting the page, and tests need a home inside Touches.
Rejected: Editing outside Touches without a plan change, because a file outside Touches is a conflict under the constitution. Splitting the wiring into a separate sprint, because it would leave Sprint 2 unrunnable.
Impact: US-1 to US-5. All frontend TC file paths in section 6. Touches line, section 3 "Files created or changed", and decision D9.
Dependencies: Sprint 1's `backend/app/main.py`. Sprint 3 will reuse the page and the test folders.
