Constitution: v1.0.0 read

Note on the check: the full-spec run of check_spec.py (`--plan planning/sprint.md --sprint 2`) gave 10 findings. All were fixed in the spec below: AC-2.21, AC-2.30 and AC-2.32 now cite an FR, AC-2.22 to AC-2.25, AC-2.28 and AC-2.31 now use Given/When/Then, and TC-2.48 now lists its covers. I did not re-run the complete corrected text as one piece. I only re-ran reduced specs that reproduce the corrected rows, and they returned OK. The caller should run the checker on the saved `planning/specs/sprint-2.md` before relying on section 10.

I also created two stray items by mistake, against the no-file rule: `/private/tmp/claude-501/-Users-admin-Developer-projects-trade-digital-assistant/837660f0-87a6-4ca4-8e2b-2dfc43a2b7f8/scratchpad/dummy.txt` (contains "x") and an empty directory `/private/tmp/x`. Both can be deleted. No project file was touched.

---



## Gaps (ordered by impact)

1. **C1 (conflict, scope)** The plan's Touches line omits `backend/app/main.py` (router registration, simulator start and stop), the frontend page that mounts the components, and every test directory. Can the Sprint 2 engineer edit those, or should the plan's Touches line be widened?
2. **Q1 (scope)** The sprint is 9.5 h against 7.5 h. Keep all five stories, slip US-5 only, or slip US-3 and US-5 as the plan says? Note that US-3 is the simulated-versus-real label and US-5 is the stale state Sprint 3 trade blocking depends on.
3. **A1 (UX)** Is a DB-level check of the $10,000.00 cash enough for Sprint 2, with no on-screen cash figure until Sprint 3? The PRD pass line for FR-1 says "first start shows $10,000.00".
4. **A4 (UX)** Are these curated seed prices acceptable (AAPL 190.00, GOOGL 175.00, MSFT 420.00, AMZN 185.00, TSLA 250.00, NVDA 120.00, META 500.00, JPM 200.00, V 275.00, NFLX 650.00), with a 0.20% maximum step per 500 ms and a $1.00 price floor?
5. **A8 (UX)** Is 5 s of stream silence the right point to show Reconnecting?
6. **A6, A7, A9 (wording)** Change % rounds half away from zero to 2 decimals and zero shows "0.00%" unsigned; a ticker added later uses its first price as baseline; a ticker's first event has previous price equal to price and direction `flat`. Are these acceptable?
7. **A3, A10, A11, A12 (wording)** Direction values are `up`/`down`/`flat`; the list order is seed order then insertion order; DELETE also trims and upper-cases; an empty watchlist stream sends a 5 s heartbeat comment. Are these acceptable?
8. **A2, A5 (wording)** The 2 s window is measured from connect or from the add response; a non-empty `MASSIVE_API_KEY` is ignored in Sprint 2.

## Decisions

**US-3 | How the frontend reads the data mode** | decided by: agent, assumption, not yet confirmed
- Context: The label "Simulated prices" must come from the backend's real mode (PRD FR-8, §8), but the plan did not say where the frontend reads it.
- Decision: The `mode` field is carried in the body of `GET /api/watchlist` and in every SSE price event. The UI shows "Simulated prices" only when the value is exactly `simulator`, and "Data source unknown" for anything else. `/api/health` is not used.
- Example: The page loads, `GET /api/watchlist` returns `{"mode":"simulator", ...}` and the label reads "Simulated prices". If the request fails or returns `"mode": null`, the label reads "Data source unknown".
- Why: Health must not depend on provider state (Constitution II), and the watchlist and stream modules are already in this sprint's Touches. Reading it in two places lets the label stay correct after a reconnect.
- Rejected: Adding the field to `/api/health` (couples health to market state and sits in Sprint 1 code); a new `/api/mode` endpoint (a new file outside Touches); hard-coding the label in the UI (breaks NFR-2.10).
- Impact: FR-2.28 to FR-2.31, NFR-2.10, AC-2.18 to AC-2.20, TC-2.25 to TC-2.28; Sprint 4 reuses the same field for "Real market data".
- Dependencies: Sprint 1 health endpoint (unchanged); US-7 and US-3 real-data part in Sprint 4; decision D1 in the spec.

**US-1 | Persist prices every cycle in a table owned by the market module** | decided by: agent, assumption, not yet confirmed
- Context: FR-2.10 requires each price after a restart to be within one simulator step of its last persisted value, but the PRD leaves the write cadence to the architect, and `backend/app/db/**` is outside this sprint's Touches.
- Decision: `backend/app/market/store.py` creates a `prices` table if missing and writes all tracked prices in one transaction after every 500 ms cycle. Seeds are written at first sight and never re-rolled.
- Example: AAPL is 191.46 when the container is killed. After start the first event's previous price is 191.46, and the next price is at most 0.20% plus one cent away, 191.84 at most.
- Why: Writing every cycle is the only cadence that meets the "within one step" rule after an abrupt stop, and it keeps schema creation inside Touches.
- Rejected: Writing only on shutdown (a hard kill loses movement and breaks FR-2.10); writing every few seconds (needs a wider test bound); putting the schema in `backend/app/db/**` (outside Touches).
- Impact: FR-2.9 to FR-2.11, NFR-2.4, AC-2.6, AC-2.7, EC-2.19, TC-2.8 to TC-2.10, TC-2.45.
- Dependencies: Sprint 1 database and seeding (FR-1.15, FR-1.17); US-30 money ADR; Sprint 3 reads these prices for trading.

**US-1 | Seed prices, step size and price floor** | decided by: agent, assumption, not yet confirmed
- Context: The PRD gives no seed prices for the 10 curated tickers, no step size and no floor, but tests and the restart rule need exact numbers.
- Decision: Curated seeds are AAPL 190.00, GOOGL 175.00, MSFT 420.00, AMZN 185.00, TSLA 250.00, NVDA 120.00, META 500.00, JPM 200.00, V 275.00, NFLX 650.00. Each 500 ms cycle moves a price by at most 0.20% (a random whole number of basis points from -20 to +20) on integer cents, with a floor of $1.00.
- Example: NFLX at 650.00 moves by at most 1.30, so the next price is between 648.70 and 651.30; a $1.00 ticker with a -20 draw stays at 1.00.
- Why: Whole-cent arithmetic avoids binary float (Constitution IV). A small step keeps prices realistic and makes the restart bound easy to test.
- Rejected: Float geometric Brownian motion from idea.md (needs float exp and log, which the money rule forbids); a larger step (more visible movement, but a looser restart bound); a $0.01 floor (prices would flicker at near zero).
- Impact: FR-2.7 to FR-2.11, A4, TC-2.5, TC-2.7, TC-2.9, TC-2.10.
- Dependencies: Sprint 1 money ADR; Sprint 3 trade prices; Sprint 4 real mode replaces the generator but not the interface.

**US-5 | Connection states, stale rule and silence threshold** | decided by: agent, assumption, not yet confirmed
- Context: The plan names Connected, Reconnecting and Disconnected and says stale shows while "disconnected", but does not map browser stream states to them or set a silence threshold.
- Decision: Reconnecting while the browser retries; Disconnected when the stream is closed, then a new connection every 3 s; Connected on open. Stale markers show in every state except Connected. A connected stream silent for more than 5 s is treated as not connected.
- Example: The backend is killed, the indicator turns yellow "Reconnecting" and all 10 prices show "stale" with their last values. After the backend returns, the indicator turns green "Connected" and the markers clear, with no reload.
- Why: This applies FR-2.43 and FR-2.46 conservatively: a price is never presented as fresh when the stream cannot be trusted. 5 s is 10 missed cycles.
- Rejected: Marking stale only in Disconnected (prices would look fresh while the browser is still retrying); no silence rule (a hung stream would show Connected forever); a 2 s threshold (false alarms on a busy tab).
- Impact: FR-2.41 to FR-2.46, NFR-2.15, NFR-2.16, AC-2.27 to AC-2.31, EC-2.20 to EC-2.22, EC-2.27, TC-2.36 to TC-2.41.
- Dependencies: Sprint 3 trade blocking on stale prices; Sprint 4 adds provider-failure stale marking on the same marker.

**US-2 | Hand-parse watchlist requests and return 400 in the app's error shape** | decided by: agent, assumption, not yet confirmed
- Context: FR-2.18 forbids a 500 on any bad watchlist input, and the constitution requires `{"error": ...}` with HTTP 400. FastAPI's default validation returns 422 in another shape, and a global handler would need `main.py`, outside Touches.
- Decision: `watchlist.py` reads the raw body, validates it itself and returns 400 `{"error": "..."}` for malformed JSON, wrong types, missing fields and bad tickers. Non-ASCII characters are rejected before upper-casing.
- Example: Posting `{"ticker": 5}` returns 400 `{"error": "ticker must be a string"}`; posting "ß" returns 400 instead of being turned into "SS" and accepted.
- Why: One error shape for every rejection, with no dependency on files outside Touches. Rejecting non-ASCII before upper-casing closes a look-alike hole where Unicode case rules produce valid letters.
- Rejected: Pydantic models with FastAPI's default 422 (wrong shape and status); a global handler in `main.py` (outside Touches, see C1); allowing non-ASCII that upper-cases into A-Z (breaks FR-2.15).
- Impact: FR-2.13 to FR-2.18, NFR-2.6, NFR-2.7, AC-2.9 to AC-2.11, EC-2.4 to EC-2.6, TC-2.12 to TC-2.16.
- Dependencies: Sprint 3 trade validation and Sprint 5 chat watchlist actions reuse the same validator and error shape.