# Trade Digital Assistant — Sprint Plan

**Sprint cadence:** 2.5 days per sprint
**Team:** Solo developer with AI augmentation, 3 hours a day (about 7.5 builder-hours per sprint)
**Total sprints:** 8
**Timeline:** about 20 working days (about 3 weeks at 3 hours a day), starting 2026-10-04. Week one = Sprints 1 to 3. The one-week target would fit only about 3 sprints, so the full v1 spreads over about 3 weeks (user chose this on 2026-10-04).
**v1 Scope:** everything in the approved PRD (EP-1 to EP-6, FR-1 to FR-53). Nothing is deferred except the items in "Deferred to v2".

**Source files:** PRD `planning/product-req-document(PRD).md` (approved 2026-10-04), constitution `planning/constitution.md` v1.0.0.

**Parallelism:** the plan is a graph. After Sprint 3, Sprints 4 and 5 are independent, and after Sprint 5, Sprints 6 and 7 are independent. A solo builder will do them one at a time, but the lines are declared as true dependencies. Longest chain: Sprint 1, 2, 3, 5, 6, 8 (6 of 8 sprints).

**Layout assumption:** the repo has no application code yet, so the `Touches:` paths below follow the stack in the PRD (FastAPI backend, Next.js static frontend, one Docker image). Sprint 1 fixes the real layout; adjust these lines if it differs.

**Requirements:** every story carries `FR-<sprint>.<n>` and `NFR-<sprint>.<n>` tables written by the technical-product-manager agent; the sprint specs reuse these IDs.

**Story IDs:** `US-n` and `EP-n` come from the PRD. Three stories are new and not in the PRD yet: US-30 (money ADR, Sprint 1), US-31 (keyboard and contrast pass, Sprint 8) and US-32 (release readiness, Sprint 8). Where a sprint story combines two PRD stories, both IDs are kept in the heading.

---

## Sprint 1 — Skeleton, persistence and packaging (Days 1–2.5) [NOT STARTED]

**Goal:** one Docker image serves a static UI shell and `/api/*` on port 8000, published on 127.0.0.1 only, with a created-and-seeded SQLite file and a health endpoint that needs no keys.

**Dependencies:** none
**Touches:** `Dockerfile`, `.dockerignore`, `.env.example`, `scripts/**`, `backend/app/main.py`, `backend/app/config.py`, `backend/app/db/**`, `frontend/**` (shell only), `docs/adr/**`, `.gitignore`, `backend/pyproject.toml`, `backend/uv.lock`, `backend/tests/**`, `scripts/tests/**`
**Spec:** `planning/specs/sprint-1.md` (written in Step 10)

### US-30 — Record the money-representation decision (NEW)

*Epic: EP-5. As a builder, I want one recorded decision on how money is stored and computed (integer cents or Decimal), so that the schema and every later trade and portfolio story use the same representation and totals reconcile to the cent.* About 1 h. Build first.

**Acceptance criteria**
- [ ] An ADR in the repo names "integer cents" or "Decimal", with status, context, decision and rejected alternatives.
- [ ] It states the SQLite column type for money, the API wire format, the half-up-to-the-cent rule per trade and the quantity representation (4 dp, max 1,000,000).
- [ ] It shows the largest trade value fits the type, and a worked rounding example (0.3333 shares at $100.01).
- [ ] It names the Principle IV text to amend so the constitution TODO can be removed (the user approves the amendment).
- [ ] The US-25 seed code contains no float type or literal for money.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-1.1 | The repo MUST contain an ADR under `docs/adr/` that names exactly one of "integer cents" or "Decimal" for money, with status, context, decision and rejected alternatives. | S1-US30/1; PRD §8; Constitution IV, Development Workflow; A1 |
| FR-1.2 | The ADR MUST state the SQLite column type for money, the API wire format for money, the half-up-to-the-cent rule applied per trade, and the quantity representation (at most 4 decimal places, at most 1,000,000). | S1-US30/2; PRD FR-15; Constitution IV |
| FR-1.3 | The ADR MUST show that the largest possible trade value fits the chosen type, and MUST include a worked rounding example for 0.3333 shares at $100.01. | S1-US30/3; PRD NFR-3, R-10 |
| FR-1.4 | The ADR MUST name the Principle IV text to amend so that TODO(MONEY_REPRESENTATION) can be removed. The constitution MUST NOT be edited until the user approves the amendment. | S1-US30/4; Constitution Governance (amendment procedure) |
| FR-1.5 | The seed code and the schema MUST use the ADR's money representation and MUST contain no float type or float literal for money. | S1-US30/5; PRD NFR-3, R-10; Constitution IV |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-1.1 | The chosen representation MUST allow totals (cash plus position values) to reconcile to the cent with no binary-float arithmetic. | PRD NFR-3, R-10; Constitution IV |

**Technical context:** records the constitution's TODO(MONEY_REPRESENTATION). The ADR folder is `docs/adr/` (assumption).

### US-23 + US-26 — One command to start and stop the app, loopback only

*Epic: EP-5. As a builder, I want one command to start and one to stop the app, with the port reachable from this machine only, so that setup is trivial and an unauthenticated app is never exposed to the network.* About 3 h. Covers FR-44, FR-47, FR-48.

**Acceptance criteria**
- [ ] On a clean clone with Docker and no `.env`, the start script builds and runs the image, and `GET http://127.0.0.1:8000/` returns 200 with the static shell.
- [ ] `GET /api/health` returns 200 from the same image and port; an unknown `/api/` path returns a JSON 404, not the HTML shell.
- [ ] `docker port` shows `127.0.0.1:8000->8000/tcp` and no `0.0.0.0` or `::` binding; a second LAN host cannot connect (manual check).
- [ ] Running start twice exits 0 with no second container and leaves the DB untouched; stop removes the container and keeps `db/trade-digital-assistant.db`; stop when not running exits 0.
- [ ] With port 8000 in use, start exits non-zero naming the port and leaves no half-started container.
- [ ] The built image contains neither `.env` nor `db/`.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-1.6 | On a clean clone with Docker and no `.env`, the start script MUST build and run the image, and `GET http://127.0.0.1:8000/` MUST return 200 with the static shell. | S1-US23/1; PRD FR-44, FR-47, FR-45 |
| FR-1.7 | `GET /api/health` MUST return 200 from the same image and port as the static shell. | S1-US23/2; PRD FR-44 |
| FR-1.8 | An unknown `/api/` path MUST return a JSON 404, not the HTML shell. | S1-US23/2; Constitution V (error format); A2 |
| FR-1.9 | The container port MUST be published as `127.0.0.1:8000->8000/tcp`, so `docker port` shows no `0.0.0.0` or `::` binding. | S1-US23/3; PRD FR-48; Constitution VI |
| FR-1.10 | The app MUST be unreachable from another host on the LAN (manual check). | S1-US23/3; PRD FR-48, R-9 |
| FR-1.11 | Running start a second time MUST exit 0, create no second container and leave the DB untouched. | S1-US23/4; PRD FR-47 |
| FR-1.12 | Stop MUST remove the container and keep `db/trade-digital-assistant.db`. Stop when nothing is running MUST exit 0. | S1-US23/4; PRD FR-47 |
| FR-1.13 | With port 8000 already in use, start MUST exit non-zero with a message naming the port and MUST leave no half-started container. | S1-US23/5; PRD FR-47 |
| FR-1.14 | The built image MUST contain neither `.env` nor `db/`. | S1-US23/6; PRD FR-49; Constitution VI |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-1.2 | The start and stop scripts MUST work on macOS and Linux with Docker. | PRD NFR-4, FR-47 |
| NFR-1.3 | The app MUST NOT be reachable from the network and MUST have no authentication in v1. | PRD NFR-5, FR-48; Constitution VI |

### US-25 — Local persistent database, created and seeded on first start

*Epic: EP-5. As a learner, I want my data kept in a local database file that survives restarts, so that stopping or restarting never wipes my cash and watchlist.* About 2 h. Covers FR-24, FR-46, FR-1 (seed), FR-13 (seed and persistence).

**Acceptance criteria**
- [ ] First start creates `db/trade-digital-assistant.db` on the host with $10,000.00 cash and exactly AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX.
- [ ] Positions and trades tables exist and are empty; cash and watchlist tables carry a `user_id` defaulting to "default".
- [ ] A restart reseeds nothing (manual edits persist); deleting the file and starting reseeds.
- [ ] Missing or unwritable `db/`, or a corrupt file, makes the container exit non-zero within 10 s with a clear message; it never runs in memory and never overwrites the corrupt file.
- [ ] Seeding runs in one transaction (complete seed or none).
- [ ] An automated test runs the DB init against a temporary directory with no keys.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-1.15 | First start MUST create `db/trade-digital-assistant.db` on the host with $10,000.00 cash and exactly AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX in the watchlist. This is checked at DB level. | S1-US25/1; PRD FR-1, FR-46, FR-13 |
| FR-1.16 | The positions and trades tables MUST exist and be empty after the first start. The cash and watchlist tables MUST carry a `user_id` that defaults to "default". | S1-US25/2; PRD FR-24 |
| FR-1.17 | A restart MUST NOT reseed (manual edits persist). Deleting the DB file and starting MUST reseed. | S1-US25/3; PRD FR-24, FR-13; Constitution V |
| FR-1.18 | If `db/` is missing or unwritable, or the file is corrupt, the container MUST exit non-zero with a clear message. It MUST NOT run in memory and MUST NOT overwrite the corrupt file. | S1-US25/4; PRD FR-46; Constitution V |
| FR-1.19 | Seeding MUST run in a single transaction, so the result is a complete seed or none. | S1-US25/5; Constitution V; PRD NFR-3 |
| FR-1.20 | An automated test MUST run the DB init against a temporary directory with no API keys set. | S1-US25/6; Constitution VII; PRD FR-52, FR-53 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-1.4 | Data MUST persist across restarts and MUST NOT be lost or overwritten, including when the file is corrupt. | PRD NFR-3; Constitution V |
| NFR-1.5 | The container MUST exit within 10 s on a missing, unwritable or corrupt DB. | S1-US25/4; A3 |

### US-24 + US-29 — Optional env configuration and an independent health endpoint

*Epic: EP-5. As a builder, I want every setting optional through env vars and a health endpoint that does not depend on the LLM or market provider, so that nothing missing blocks start-up and I can tell the app is up.* About 1.5 h. Covers FR-45, FR-49, FR-50.

**Acceptance criteria**
- [ ] With no `.env` and no env vars the app starts and `/api/health` returns 200 with a status field within 1 s.
- [ ] `OPENROUTER_API_KEY`, `MASSIVE_API_KEY`, `LLM_MOCK`, `PRICE_POLL_INTERVAL_SECONDS` are optional; `LLM_MODEL` defaults to `openrouter/openai/gpt-oss-120b` and the poll interval to 15 (unit-tested).
- [ ] `.env.example` lists all variables with empty or default values and no real key; `.env` is gitignored, `.env.example` is not.
- [ ] An empty `MASSIVE_API_KEY` counts as not set.
- [ ] Sentinel key values never appear in container logs or the health body.
- [ ] Health returns 200 with `LLM_MOCK=true` and no network, and with invalid keys, making no outbound call (test blocks outbound sockets).

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-1.21 | With no `.env` and no env vars, the app MUST start and `/api/health` MUST return 200 with a status field. | S1-US24/1; PRD FR-45, FR-50; Constitution II |
| FR-1.22 | `OPENROUTER_API_KEY`, `MASSIVE_API_KEY`, `LLM_MOCK` and `PRICE_POLL_INTERVAL_SECONDS` MUST be optional. `LLM_MODEL` MUST default to `openrouter/openai/gpt-oss-120b` and the poll interval MUST default to 15. A unit test MUST cover both defaults. | S1-US24/2; PRD FR-45; Constitution II |
| FR-1.23 | `.env.example` MUST list all variables with empty or default values and no real key. `.env` MUST be gitignored and `.env.example` MUST NOT be. | S1-US24/3; PRD FR-45, FR-49; Constitution VI |
| FR-1.24 | An empty `MASSIVE_API_KEY` MUST count as not set. | S1-US24/4; PRD FR-3; Constitution III |
| FR-1.25 | `/api/health` MUST return 200 with `LLM_MOCK=true` and no network, and with invalid keys set. | S1-US24/6; PRD FR-50; Constitution II |
| FR-1.26 | `/api/health` MUST make no outbound network call. A test that blocks outbound sockets MUST pass. | S1-US24/6; PRD FR-50; Constitution II, VII |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-1.6 | Sentinel key values MUST NOT appear in container logs or the health response body. | S1-US24/5; PRD NFR-10, FR-49; Constitution VI |
| NFR-1.7 | Health MUST NOT depend on LLM or market-provider state. | PRD FR-50, NFR-2; Constitution II |
| NFR-1.8 | `/api/health` MUST respond within 1 s on a no-key start. | S1-US24/1; A3 |

---

## Sprint 2 — Simulated prices, price stream and watchlist (Days 2.5–5) [NOT STARTED]

**Goal:** a learner sees a live-feeling simulated watchlist, can add and remove tickers, and always knows the data is simulated.

**Dependencies:** Sprint 1
**Touches:** `backend/app/market/**`, `backend/app/api/watchlist.py`, `backend/app/api/stream.py`, `frontend/src/components/watchlist/**`, `frontend/src/components/status/**`, `backend/app/main.py` (router registration, simulator start and stop), `frontend/src/app/**` (the page that mounts the components), `backend/tests/**`, `frontend/tests/**`, `frontend/package.json`, `frontend/package-lock.json`, `frontend/vitest.config.*`, `frontend/playwright.config.*`, `backend/pyproject.toml`, `backend/uv.lock`
**Spec:** `planning/specs/sprint-2.md` (written in Step 10)

**Risk:** the story drafter estimated about 9.5 h against the 7.5 h budget. US-3 and US-5 are the first to slip to Sprint 3 (US-5 must land before Sprint 3 trade-blocking depends on its stale state; see Sprint 4).

### US-1 — Default watchlist and simulated price stream

*Epic: EP-1. As a learner, I want a default watchlist of 10 tickers with prices that update continuously and resume after a restart, so that I can start without setup and prices do not jump on restart.* About 3 h. Covers FR-1, FR-2 (simulator), FR-25.

**Acceptance criteria**
- [ ] First start shows exactly the 10 default tickers (cash display is a minimal figure, or DB-level check if Sprint 1 exposes none).
- [ ] The SSE stream sends an event for each ticker within 2 s with ticker, price, previous price, timestamp and direction (up, down, flat; values are an assumption); previous price equals the earlier event's price.
- [ ] Prices are always above 0 (a price floor), at about one cycle per 500 ms.
- [ ] A non-curated ticker is seeded once between $50 and $300 and stored, never re-rolled.
- [ ] After a restart each price is within one simulator step of its last persisted value; deleting the DB reseeds.
- [ ] Prices are stored and emitted in the ADR's money representation, never binary float.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-2.1 | On first start the system MUST present exactly the 10 default tickers AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX as the watchlist, no more and no fewer. | PRD FR-1; S2-1/1 |
| FR-2.2 | On first start the system MUST make the seeded cash of $10,000.00 observable, either as a minimal on-screen figure or through a DB-level check when Sprint 1 exposes no cash figure. | PRD FR-1; S2-1/1; A1 |
| FR-2.3 | The SSE stream MUST send at least one event for each watched ticker, and for each ticker with an open position, within 2 s of a client connecting. | PRD FR-2, FR-4; S2-1/2; A2 (the 2 s figure is the PRD's own assumption) |
| FR-2.4 | Each SSE event MUST carry ticker, price, previous price, timestamp and direction. | PRD FR-2; S2-1/2 |
| FR-2.5 | `direction` MUST be one of `up`, `down` or `flat`, set by comparing price with previous price. | PRD FR-2; S2-1/2; A3 (the value set is an assumption) |
| FR-2.6 | For each ticker, an event's previous price MUST equal the price in that ticker's preceding event. | S2-1/2 |
| FR-2.7 | The simulator MUST keep every price strictly above 0 by applying a price floor. | S2-1/3 |
| FR-2.8 | The simulator MUST run a price cycle at about one per 500 ms. | PRD FR-2; S2-1/3 |
| FR-2.9 | A non-curated ticker MUST be seeded once with a price from $50 to $300 inclusive, the seed MUST be stored, and it MUST NOT be re-rolled on later starts. | PRD FR-5, FR-25; S2-1/4 |
| FR-2.10 | The system MUST persist the last simulated price per ticker, so that after a restart each price is within one simulator step of its last persisted value. | PRD FR-25; Constitution V; S2-1/5 |
| FR-2.11 | Deleting the DB file MUST reseed the default tickers and their seed prices on the next start. | PRD FR-24, FR-25; S2-1/5 |
| FR-2.12 | Prices MUST be stored and emitted in the money representation fixed by the Sprint 1 ADR (US-30), never as a binary float. | Constitution IV; PRD NFR-3, R-10; S2-1/6 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-2.1 | After a client drops and reconnects, the SSE endpoint MUST resume sending events to that client without a backend restart. | PRD NFR-2; S2-5/1 |
| NFR-2.2 | The simulator, SSE stream and seeding MUST start and run with no API key set. | Constitution II; PRD FR-45 |
| NFR-2.3 | The simulator MUST implement the single market-data interface, with no simulator-specific branch in the stream code. | Constitution II; PRD NFR-12 |
| NFR-2.4 | No price MUST be lost or corrupted across a stop and start, apart from movement of at most one simulator step. | PRD NFR-3; FR-25 |

### US-2 — Add and remove watchlist tickers

*Epic: EP-1. As a learner, I want to add and remove tickers, so that I can follow the stocks I care about.* About 2.5 h. Covers FR-4, FR-5, FR-12, FR-13.

**Acceptance criteria**
- [ ] A ticker is trimmed and upper-cased; format is 1 to 5 letters A–Z with at most one hyphen between letters (BRK-B and ABCD-E accepted; AAPL1, ABCDEF, A--B, -A, A-, A-B-C, ABCDE-F, non-ASCII look-alikes rejected with a 400 `{"error": ...}`).
- [ ] A duplicate in any case returns 400; deleting an absent ticker returns 404; no unhandled 500.
- [ ] A new ticker gets a price event within 2 s; removing a ticker with no position stops its events.
- [ ] A ticker with an open position keeps its price events after unwatching (tested with a fixture position until Sprint 3).
- [ ] The watchlist persists across restarts; two simultaneous adds of one ticker give exactly one success.
- [ ] The UI add form and remove control work without reload and by keyboard; a rejected add shows the error inline.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-2.13 | The system MUST trim and upper-case a submitted ticker before validating or storing it. | PRD FR-5; S2-2/1 |
| FR-2.14 | The system MUST accept a ticker of 1 to 5 letters A-Z with at most one hyphen between letters; the hyphen does not count toward the 5. BRK-B and ABCD-E are accepted. | PRD FR-5, Q-10; S2-2/1 |
| FR-2.15 | The system MUST reject with 400 `{"error": "..."}` and no state change any ticker that is empty, longer than 5 letters, has a digit, has a double hyphen, has a leading or trailing hyphen, has more than one hyphen, has a hyphen after the 5th letter (for example ABCDE-F), or contains non-ASCII look-alike characters. | PRD FR-5; S2-2/1 |
| FR-2.16 | `POST` of a ticker already on the watchlist, in any letter case, MUST return 400 `{"error": "..."}` and change nothing. | PRD FR-5, FR-12; S2-2/2 |
| FR-2.17 | `DELETE` of a ticker not on the watchlist MUST return 404 `{"error": "..."}`. | PRD FR-12; S2-2/2 |
| FR-2.18 | No watchlist input (malformed body, wrong type, missing field) MUST produce an unhandled 500. | Constitution V; PRD NFR-5; S2-2/2 |
| FR-2.19 | `GET` on the watchlist endpoint MUST return the current watchlist. | PRD FR-12 |
| FR-2.20 | A newly added ticker MUST receive its first price event within 2 s of the add. | PRD FR-2; S2-2/3 |
| FR-2.21 | Removing a ticker that has no open position MUST stop its price events. | PRD FR-2; S2-2/3 |
| FR-2.22 | A ticker removed from the watchlist that has an open position MUST keep receiving price events, and the watchlist code MUST NOT alter the position. Tested with a fixture position until Sprint 3. | PRD FR-4, FR-26; Constitution IV; S2-2/4 |
| FR-2.23 | The watchlist MUST persist across restarts. | PRD FR-13; Constitution V; S2-2/5 |
| FR-2.24 | The UI add form MUST add a ticker and show it in the list without a page reload. | S2-2/6 |
| FR-2.25 | The UI remove control MUST remove a ticker from the list without a page reload. | S2-2/6 |
| FR-2.26 | When an add is rejected, the UI MUST show the server's error message inline next to the form. | S2-2/6 |
| FR-2.27 | The add form and the remove control MUST be operable by keyboard alone. | PRD NFR-8; S2-2/6 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-2.5 | Two simultaneous adds of the same ticker MUST yield exactly one success, and the other MUST get the duplicate 400. | PRD NFR-2; Constitution V; S2-2/5 |
| NFR-2.6 | The server MUST treat all watchlist input as untrusted and validate it server-side, regardless of any client-side checks. | PRD NFR-5; Constitution V |
| NFR-2.7 | A rejected or failed add or remove MUST leave the watchlist unchanged. | PRD §6 preamble; Constitution V; A4 |
| NFR-2.8 | Inline errors MUST be conveyed by text, not colour alone, and the add and remove controls MUST show visible focus. | PRD NFR-8 |

### US-3 — "Simulated prices" data-source label

*Epic: EP-1. As a learner, I want to see that prices are simulated, so that I never mistake them for real ones.* About 1 h. Covers FR-8 (label).

**Acceptance criteria**
- [ ] A persistent label reading exactly "Simulated prices" is visible on every view, driven by the backend's reported mode field.
- [ ] If the mode is missing or unreadable, the UI shows a neutral "Data source unknown" and never "Real market data".
- [ ] Until Sprint 4, a non-empty `MASSIVE_API_KEY` still runs the simulator and the label stays "Simulated prices".
- [ ] AA contrast, no meaning by colour alone.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-2.28 | The backend MUST report its actual data mode in a mode field readable by the frontend. In Sprint 2 the mode is always the simulator. | PRD FR-3, FR-8; Constitution III; PRD §8 (mode exposed to the frontend) |
| FR-2.29 | The UI MUST show a persistent label reading exactly "Simulated prices" on every view when the mode field reports the simulator. | PRD FR-8; Constitution III; S2-3/1 |
| FR-2.30 | When the mode field is missing, unreadable or unrecognised, the UI MUST show the neutral text "Data source unknown" and MUST NOT show "Real market data". | Constitution III; PRD NFR-7; S2-3/2 |
| FR-2.31 | In Sprint 2 the backend MUST run the simulator whether `MASSIVE_API_KEY` is empty or non-empty, and the label MUST stay "Simulated prices". | S2-3/3; PRD FR-3 (real mode lands in Sprint 4); A5 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-2.9 | The label text MUST meet AA contrast and MUST carry its meaning in the words themselves, not in colour. | PRD NFR-8; S2-3/4 |
| NFR-2.10 | The label MUST come from the backend's reported mode and never from a hard-coded default or a client guess. | PRD NFR-7; Constitution III |

### US-4 — Price flashes and "Change since start"

*Epic: EP-1. As a learner, I want price flashes and a change figure labelled with its true baseline, so that I see movement at a glance without being misled.* About 1.5 h. Covers FR-8 (change), FR-9.

**Acceptance criteria**
- [ ] A rise flashes green and a fall red, fading over about 500 ms, each with an arrow or sign; a flat event shows no flash.
- [ ] The simulator header reads "Change since start"; change % = (price − baseline) / baseline to 2 decimals with sign.
- [ ] After a start or restart every ticker reads 0.00%; a ticker added later takes its first price as baseline (assumption).
- [ ] A ticker with no price shows "no price", never 0 or 0.00%; "-0.00%" never appears.
- [ ] Reduced-motion users get a static direction indicator.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-2.32 | On an `up` event the UI MUST flash the price green, and on a `down` event red. The flash MUST fade over about 500 ms, and each flash MUST be accompanied by an arrow or sign. | PRD FR-9; S2-4/1 |
| FR-2.33 | On a `flat` event the UI MUST show no flash. | S2-4/1 |
| FR-2.34 | In simulator mode the change column header MUST read "Change since start". | PRD FR-8; Constitution III; S2-4/2 |
| FR-2.35 | Change % MUST equal (price − baseline) / baseline, shown to 2 decimals with an explicit sign. | PRD FR-8; S2-4/2; A6 (half-up rounding assumed) |
| FR-2.36 | After a start or restart, each ticker's baseline MUST be its price at that start, so every ticker reads 0.00%. | PRD FR-8, O-6; S2-4/3 |
| FR-2.37 | A ticker added after start MUST take its first price as its baseline. | S2-4/3; A7 |
| FR-2.38 | A ticker with no price MUST show "no price" in the price and change cells, never 0 or 0.00%. | PRD FR-7; Constitution III; S2-4/4 |
| FR-2.39 | A change that rounds to zero MUST display as "0.00%" and never as "-0.00%". | S2-4/4 |
| FR-2.40 | When the user prefers reduced motion, the UI MUST show a static direction indicator instead of an animated flash. | PRD NFR-8; S2-4/5 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-2.11 | Direction MUST NOT rely on colour alone: arrow or sign MUST accompany every flash and change figure. | PRD FR-9, NFR-8; Constitution III |
| NFR-2.12 | Flash colours and change text MUST meet AA contrast. | PRD NFR-8 |
| NFR-2.13 | A new price MUST render within one update cycle, with no numeric latency target. | PRD NFR-1 |
| NFR-2.14 | Change % MUST be computed on exact decimal values, never binary float. | Constitution IV; PRD NFR-3 |

### US-5 — Connection indicator and stale marking

*Epic: EP-1. As a learner, I want a connection indicator, so that I know when prices are stale.* About 1.5 h. Covers FR-10, FR-7 (simulator part).

**Acceptance criteria**
- [ ] Green "Connected", yellow "Reconnecting", red "Disconnected", each with text; the UI retries automatically without a reload.
- [ ] While the stream is disconnected every price shows a visible "stale" marker and keeps its last value (never 0 or blank); the markers clear on reconnect.
- [ ] While connected, no simulator price is ever stale.
- [ ] Status changes are announced to assistive tech.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-2.41 | The UI MUST show a connection indicator: green with the text "Connected", yellow with "Reconnecting", red with "Disconnected". | PRD FR-10; S2-5/1 |
| FR-2.42 | After a drop the UI MUST retry the stream automatically, without a page reload. | PRD FR-10, NFR-2; S2-5/1 |
| FR-2.43 | While the stream is disconnected, every price MUST show a visible "stale" marker and keep its last value, never 0 or blank. | PRD FR-7; Constitution III; S2-5/2 |
| FR-2.44 | The stale markers MUST clear on reconnect, without a page reload. | PRD FR-7; S2-5/2 |
| FR-2.45 | While the stream is connected, no simulator price MUST be marked stale. | PRD FR-7; S2-5/3 |
| FR-2.46 | The UI MUST treat the stream as no longer connected when the EventSource reports an error or closes. A silence threshold for a connected but silent stream is not set. | PRD FR-7, FR-10; A8 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-2.15 | Status changes (Connected, Reconnecting, Disconnected) MUST be announced to assistive technology through a live region. | PRD NFR-8; S2-5/4 |
| NFR-2.16 | The indicator and the stale marker MUST carry text, not colour alone, and the text MUST meet AA contrast. | PRD NFR-7, NFR-8; Constitution III |

---

## Sprint 3 — Simulated trading and portfolio (Days 5–7.5) [NOT STARTED]

**Goal:** a learner can buy and sell at the current price and see positions, profit and loss and totals that reconcile to the cent, all persisted.

**Dependencies:** Sprint 2
**Touches:** `backend/app/trading/**`, `backend/app/api/trades.py`, `backend/app/api/portfolio.py`, `frontend/src/components/trade/**`, `frontend/src/components/positions/**`, `backend/app/main.py` (register the trades and portfolio routers), `frontend/src/app/**` (mount TradeTicket and PositionsTable), `backend/tests/**`, `frontend/tests/**`, `backend/pyproject.toml`, `backend/uv.lock`, `frontend/package.json`, `frontend/package-lock.json`
**Spec:** `planning/specs/sprint-3.md` (written in Step 10)

**Note:** the trade path calls one function, `is_price_usable(ticker)`, once before any state change. Sprint 3 returns false only when no price exists; Sprint 4 adds the stale check inside it without changing the trade code.

### US-8 — Buy and sell at the current price

*Epic: EP-2. As a learner, I want to buy and sell at the current price, so that I can practise trading with no real risk.* About 3 h. Covers FR-14, FR-15 (rounding), FR-18, FR-19, FR-20.

**Acceptance criteria**
- [ ] Buy 10 AAPL at $100.00 with $10,000.00 cash gives cash $9,000.00, a position of 10 at average cost $100.00 and one trade record (ticker, side, quantity, fill price, amount, timestamp, origin `manual`).
- [ ] Buying 10 more at $120.00 gives 20 at $110.00; selling 5 at $130.00 leaves 15 at $110.00 with cash up $650.00; selling all deletes the position row.
- [ ] Half-up rounding to the cent per trade (0.5 shares at $10.01 is $5.01).
- [ ] The fill price is read inside the same transaction as the cash and position change; a failure part-way rolls back everything.
- [ ] Two simultaneous buys of 60 shares at $100.00 with $10,000.00 cash give exactly one success and cash $4,000.00.
- [ ] The same execute function serves manual and `ai_confirmed` origins; the manual endpoint always stores `manual` and ignores a client-sent origin; trade records are append-only (no update or delete route).
- [ ] The trade ticket (ticker, quantity, Buy, Sell) is keyboard-operable and shows the result or error inline, not by colour alone.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-3.1 | A buy of 10 AAPL at $100.00 with $10,000.00 cash MUST leave cash at $9,000.00, create a position of 10 at average cost $100.00, and create exactly one trade record. | S3-US8/1; PRD FR-14, FR-18 |
| FR-3.2 | Every successful trade MUST append one record holding ticker, side, quantity, fill price, amount, timestamp and `origin`. A rejected trade MUST append none. | S3-US8/1; PRD FR-14; Constitution I, V |
| FR-3.3 | A buy of a ticker already held MUST set the average cost to the weighted average. 10 @ $100.00 then 10 @ $120.00 MUST give 20 at $110.00. | S3-US8/2; PRD FR-18; Constitution IV |
| FR-3.4 | A partial sell MUST leave the average cost unchanged and credit cash with the trade amount. Selling 5 at $130.00 from 20 at $110.00 MUST leave 15 at $110.00 and raise cash by $650.00. | S3-US8/2; PRD FR-18 |
| FR-3.5 | A sell of the whole held quantity MUST delete the position row. | S3-US8/2; PRD FR-18, FR-17; Constitution IV |
| FR-3.6 | The trade amount MUST be quantity x fill price, rounded half-up to the cent once per trade. 0.5 shares at $10.01 MUST give $5.01. | S3-US8/3; PRD FR-15; Constitution IV |
| FR-3.7 | The fill price MUST be read inside the same transaction that changes cash and the position. The manual trade request MUST NOT be able to supply a fill price (any client-sent price is ignored). | S3-US8/4; PRD FR-20; A1 |
| FR-3.8 | If any step of a trade fails part-way, cash, positions and trade records MUST all be unchanged (full rollback). | S3-US8/4; PRD FR-20; Constitution V |
| FR-3.9 | Two simultaneous buys of 60 shares at $100.00 with $10,000.00 cash MUST give exactly one success. Cash MUST end at $4,000.00 and the loser MUST be rejected as insufficient cash (400). | S3-US8/5; PRD FR-20; Constitution V |
| FR-3.10 | Manual trades and `ai_confirmed` trades MUST run through one shared execute function that takes `origin` as a parameter. | S3-US8/6; PRD FR-31; Constitution V |
| FR-3.11 | The manual trade endpoint MUST always store `origin = manual` and MUST ignore any `origin` sent by the client. | S3-US8/6; PRD FR-14; Constitution I |
| FR-3.12 | Trade records MUST be append-only. No route may update or delete a trade, and a PUT, PATCH or DELETE on a trade resource MUST return a non-2xx response with no state change. | S3-US8/6; PRD FR-14; Constitution V |
| FR-3.13 | A successful manual trade MUST return 200 with the fill price, amount and resulting cash. | S3-US11/4 ("returned 200"); A5 |
| FR-3.14 | The trade ticket MUST offer a ticker field, a quantity field, a Buy control and a Sell control, all operable by keyboard alone. | S3-US8/7; PRD NFR-8 |
| FR-3.15 | The trade ticket MUST show the result or the error inline as text, without a page reload and not by colour alone. | S3-US8/7; PRD NFR-8, FR-9 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-3.1 | Money in the trade path (fill price, amount, cash, average cost) MUST NOT be computed or stored as binary float. It MUST use the representation fixed by the Sprint 1 money ADR (US-30). | PRD NFR-3, R-10; Constitution IV; S1-US-30 |
| NFR-3.2 | Trade execution MUST be atomic and race-safe under concurrent requests. | PRD NFR-2, FR-20; Constitution V |
| NFR-3.3 | The server MUST validate all trade input and MUST NOT trust any client-sent field. | PRD NFR-5; Constitution V |
| NFR-3.4 | The trade ticket MUST meet the NFR-8 baseline for this flow: keyboard operation, visible focus, AA contrast, and result and error cues that are not colour alone. | PRD NFR-8; Constitution III |

### US-9 — Clear error messages on rejected trades

*Epic: EP-2. As a learner, I want clear error messages on rejected trades, so that I learn the rules.* About 1.5 h. Covers FR-15 (validation), FR-16, FR-17, FR-19.

**Acceptance criteria**
- [ ] Buying 101 at $100.00 with $10,000.00 returns 400 stating required $10,100.00 and available $10,000.00; buying exactly 100 succeeds.
- [ ] Selling 10.0001 of 10 held returns 400 naming held and requested; selling exactly 10 succeeds; selling an unheld ticker returns 400.
- [ ] Quantity 0, −1, NaN, Infinity, "abc", missing, 5 decimal places, and above 1,000,000 each return 400 naming the rule; exactly 1,000,000 is accepted.
- [ ] A ticker with no price returns 400 "price is stale" and the UI shows "no price".
- [ ] An unknown side, missing or malformed ticker returns 400, never a 500.
- [ ] With several faults, the first in this order is returned: input format, quantity rules, price usable, amount rounds to $0.00, holdings or cash; no state changes on any rejection.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-3.16 | A buy whose cost exceeds cash MUST return 400 with `{"error": ...}` stating the required and available amounts. Buying 101 at $100.00 with $10,000.00 MUST state required $10,100.00 and available $10,000.00. | S3-US9/1; PRD FR-16 |
| FR-3.17 | A buy costing exactly the available cash MUST succeed. Buying exactly 100 at $100.00 with $10,000.00 MUST succeed and leave cash $0.00. | S3-US9/1; PRD FR-16 |
| FR-3.18 | A sell above the held quantity MUST return 400 naming the held and requested quantities. Selling 10.0001 of 10 held MUST be rejected. | S3-US9/2; PRD FR-17 |
| FR-3.19 | A sell of exactly the held quantity MUST succeed. | S3-US9/2; PRD FR-17 |
| FR-3.20 | A sell of a ticker with no position MUST return 400 saying no position is held, with no state change. | S3-US9/2; PRD FR-17 |
| FR-3.21 | A quantity of 0, -1, NaN, Infinity, "abc", missing, more than 4 decimal places, or above 1,000,000 MUST each return 400 with an error naming the violated rule. | S3-US9/3; PRD FR-15; Constitution IV |
| FR-3.22 | Quantity validation MUST accept exactly 1,000,000 and a quantity with exactly 4 decimal places as in range. A later cash or price check may still reject the trade. | S3-US9/3; PRD FR-15 |
| FR-3.23 | Quantity MUST be accepted only as a JSON number. A numeric string sent to the API MUST return 400 naming the rule. | S3-US9/3 ("abc"); PRD NFR-5; A2 |
| FR-3.24 | A trade on a ticker with no price MUST return 400 `{"error": "price is stale"}` with no state change. The trade UI MUST show "no price" for that ticker. | S3-US9/4; PRD FR-7, FR-19; Constitution III |
| FR-3.25 | The trade path MUST call `is_price_usable(ticker)` exactly once, before any state change. In Sprint 3 it MUST return false only when no price exists. | Sprint 3 note; PRD FR-7, FR-19 |
| FR-3.26 | An unknown side, or a missing or malformed ticker (format per PRD FR-5), MUST return 400 with `{"error": ...}`, never an unhandled 500. | S3-US9/5; PRD FR-5; Constitution V |
| FR-3.27 | With several faults in one request, the system MUST return the first error in this order: input format, quantity rules, price usable, holdings or cash. | S3-US9/6; Constitution V |
| FR-3.28 | Every rejected trade MUST leave cash, positions and trade records unchanged. | S3-US9/6; PRD section 6 preamble; Constitution V |
| FR-3.29 | The trade ticket MUST display the rejection reason from the 400 body inline as text. | S3-US8/7, S3-US9/1-5; PRD NFR-8 |
| FR-3.30 | A priced ticker that is not on the watchlist MUST be tradable. | PRD FR-19, Q-13; A4 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-3.5 | Error responses MUST NOT include stack traces, internal codes or secrets. | S3-US9/5; PRD NFR-5, NFR-10; Constitution VI |
| NFR-3.6 | Every rejection path MUST be validated server-side, regardless of what the UI allows. | PRD NFR-5; Constitution V |
| NFR-3.7 | Amounts in error messages MUST use the same money format as the rest of the UI (for example "$10,100.00"). | S3-US9/1; PRD NFR-3 |

### US-10 — Positions table with unrealized P&L

*Epic: EP-2. As a learner, I want a positions table with unrealized P&L, so that I see how I am doing.* About 1.5 h. Covers FR-21, FR-22, FR-23.

**Acceptance criteria**
- [ ] 10 AAPL at average cost $100.00 and price $110.00 shows +$100.00 and +10.00%; a loss shows a minus sign and a down marker, not colour alone.
- [ ] Rows, P&L and totals update on the price stream without reload.
- [ ] A held ticker with no price shows "n/a" for price and P&L, never 0.
- [ ] Total = cash + the sum of position values, each rounded half-up to the cent once; displayed rows add up to the displayed total.
- [ ] A test with at least 50 random buys and sells reconciles to the cent with no 1-cent drift.
- [ ] No positions shows "No positions" and the total equals cash; no realized P&L appears anywhere.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-3.31 | The positions table MUST show, per held ticker: ticker, quantity, average cost, current price, and unrealized P&L in $ and %. | S3-US10/1; PRD FR-21 |
| FR-3.32 | Unrealized P&L MUST be (price - average cost) x quantity, rounded half-up to the cent. Its % MUST be (price - average cost) / average cost, shown to 2 decimals with sign. 10 at $100.00 average and $110.00 price MUST show +$100.00 and +10.00%. | S3-US10/1; PRD FR-21; Constitution IV; A3 |
| FR-3.33 | A loss MUST show a minus sign and a down marker (text or arrow), not colour alone. | S3-US10/1; PRD FR-9, NFR-8 |
| FR-3.34 | Position rows, P&L and totals MUST update from the price stream without a page reload. | S3-US10/2; PRD FR-2, FR-21 |
| FR-3.35 | A held ticker with no price MUST show "n/a" for price and for P&L, never 0. | S3-US10/3; PRD FR-23; Constitution III |
| FR-3.36 | Total MUST equal cash plus the sum of position values, each value (quantity x price) rounded half-up to the cent once. The displayed rows MUST add up to the displayed total. | S3-US10/4; PRD FR-22; Constitution IV; A3 |
| FR-3.37 | An automated test MUST run at least 50 random buys and sells and MUST reconcile the total to the cent, with no 1-cent drift, against an independently computed value. | S3-US10/5; PRD FR-22, R-10; Constitution IV |
| FR-3.38 | With no positions the table MUST show "No positions" and the total MUST equal cash. | S3-US10/6; PRD FR-22 |
| FR-3.39 | No realized P&L MUST appear anywhere in the UI or the portfolio response. | S3-US10/6; PRD FR-23, section 9 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-3.8 | Position value, P&L and total MUST NOT use binary float. | PRD NFR-3, R-10; Constitution IV |
| NFR-3.9 | The displayed totals MUST reconcile to the cent at every price update. | PRD NFR-3, FR-22; Constitution IV |
| NFR-3.10 | Positions MUST update within one price update cycle. No numeric latency target applies. | PRD NFR-1 |
| NFR-3.11 | Loss, gain and "n/a" states MUST each carry a text, sign or arrow cue and meet AA contrast. | PRD NFR-8, NFR-7; Constitution III |

### US-11 — Portfolio persists across restarts

*Epic: EP-2. As a learner, I want my portfolio to persist across restarts, so that I can practise across sessions.* About 1 h (built with US-12). Covers FR-24, FR-25.

**Acceptance criteria**
- [ ] After stop and start, cash, positions, average costs and all trade records (with origin) are unchanged.
- [ ] Deleting the DB file reseeds $10,000.00 and the 10 tickers; after a restart, prices resume within one simulator step and non-curated seeds are not re-rolled.
- [ ] "Change since start" reads 0.00% after a restart.
- [ ] A process killed right after a trade returned 200 still has that trade; a killed mid-trade leaves it fully present or fully absent.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-3.40 | After a stop and start, cash, positions, average costs and all trade records (including `origin`) MUST be unchanged. | S3-US11/1; PRD FR-24 |
| FR-3.41 | After the DB file is deleted and the app started, the system MUST reseed $10,000.00 cash and the 10 default tickers, with no positions and no trades. | S3-US11/2; PRD FR-1, FR-24 |
| FR-3.42 | After a restart, each price MUST be within one simulator step of its last persisted value, and a non-curated ticker's seed price MUST NOT be re-rolled. | S3-US11/2; PRD FR-25 |
| FR-3.43 | After a restart, "Change since start" MUST read 0.00% for every priced ticker. | S3-US11/3; PRD FR-8, FR-25 (owned by Sprint 2 US-4; regression check here) |
| FR-3.44 | A trade that returned 200 MUST still be present after the process is killed immediately afterwards. | S3-US11/4; PRD NFR-3; Constitution V |
| FR-3.45 | A process killed mid-trade MUST leave the trade either fully present (cash, position and record) or fully absent. | S3-US11/4; PRD FR-20, NFR-2; Constitution V |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-3.12 | Portfolio data MUST persist in SQLite across restarts with no loss. | PRD NFR-3; Constitution V |
| NFR-3.13 | A trade MUST be durable once it has been acknowledged to the caller. | S3-US11/4; PRD NFR-3 |

### US-12 — Held tickers stay when unwatched

*Epic: EP-2. As a learner, I want held tickers to stay in my portfolio when I unwatch them, so that I never lose a position by tidying the list.* About 0.5 h (built with US-11). Covers FR-4, FR-26.

**Acceptance criteria**
- [ ] Unwatching a held ticker leaves the position, average cost and cash unchanged; its price and P&L keep updating and it can still be sold.
- [ ] Re-adding it changes nothing; after selling all, its price stream may stop.
- [ ] An unwatched held ticker is still held and priced after a restart.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-3.46 | Removing a held ticker from the watchlist MUST leave its position, average cost and cash unchanged. | S3-US12/1; PRD FR-26; Constitution IV |
| FR-3.47 | After unwatching, a held ticker's price events and P&L MUST keep updating, and the ticker MUST still be sellable. | S3-US12/1; PRD FR-4, FR-2 |
| FR-3.48 | Re-adding an unwatched held ticker MUST change no position, average cost or cash. | S3-US12/2; PRD FR-26 |
| FR-3.49 | After the last share of an unwatched ticker is sold, its price events MAY stop. The stop MUST NOT cause an error or affect any other ticker. | S3-US12/2; PRD FR-2, FR-4 |
| FR-3.50 | After a restart, an unwatched held ticker MUST still be held, with its price and P&L resuming. | S3-US12/3; PRD FR-4, FR-13, FR-24, FR-25 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-3.14 | Watchlist edits MUST NOT lose or alter portfolio data. | PRD NFR-3, FR-26; Constitution IV |

---

## Sprint 4 — Real market data and stale-price handling (Days 7.5–10) [NOT STARTED]

**Goal:** with `MASSIVE_API_KEY` set the app shows real prices, honestly labelled, and marks stale prices and blocks trades on them.

**Dependencies:** Sprint 3
**Touches:** `backend/app/market/real_provider.py`, `backend/app/market/poller.py`, `backend/app/trading/price_check.py`, `frontend/src/components/status/**`
**Spec:** not written yet

**Note:** the free real-data tier allows about 5 calls a minute, so the provider call must use a batch or snapshot request, not one call per ticker (10 tickers every 15 s would be about 40 calls a minute). Run a short spike first and record it as an ADR.

### US-7 — Real market data when a key is configured

*Epic: EP-1. As a demo operator, I want the app to show real market prices when a market-data key is configured, so that I can show real prices without changing code.* About 3.5 h. Covers FR-3, FR-6, FR-2 (real mode), FR-45 (poll interval), NFR-12.

**Acceptance criteria**
- [ ] Empty `MASSIVE_API_KEY`: simulator, no provider call. Non-empty: the provider is the only source, the simulator never supplies a price.
- [ ] The provider is polled for the union of watched tickers and tickers with open positions; SSE repeats the last polled value at the usual cadence between polls.
- [ ] `PRICE_POLL_INTERVAL_SECONDS` defaults to 15, accepts a valid positive number, and a 0, negative or non-numeric value falls back to 15 with one warning and never blocks start-up.
- [ ] Adding a ticker the provider resolves works and shows "no price" until its first poll; an unresolvable symbol returns 400 and is not added; a provider outage on add returns 400 saying the symbol could not be validated (never "unknown symbol").
- [ ] Provider and simulator implement one interface; a unit test runs the same assertions on both, and price cache, SSE and trade code have no source-specific branch.
- [ ] A 0, negative, null or non-numeric provider price is ignored; a hanging call times out and counts as a failed poll.
- [ ] All tests use a fake provider, with no real key or network; a sentinel key never appears in logs or responses.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-4.1 | The system MUST select the real provider only when `MASSIVE_API_KEY` is non-empty, and the simulator otherwise. | PRD FR-3; S4-US-7/1; Constitution III |
| FR-4.2 | With an empty `MASSIVE_API_KEY`, the system MUST make no market-provider call. | S4-US-7/1; PRD FR-3 |
| FR-4.3 | With a non-empty key, the provider MUST be the only source of prices. The simulator MUST NOT supply any price, including after a provider failure. | S4-US-7/1; PRD FR-7; Constitution II |
| FR-4.4 | In real mode the system MUST poll the provider for the union of watched tickers and tickers with open positions. | S4-US-7/2; PRD FR-2, FR-4 |
| FR-4.5 | In real mode, SSE MUST repeat the last polled value for each ticker at the usual SSE cadence between polls. | S4-US-7/2; PRD FR-2 |
| FR-4.6 | `PRICE_POLL_INTERVAL_SECONDS` MUST default to 15 and MUST accept a valid positive number as the poll interval. | S4-US-7/3; PRD FR-45 |
| FR-4.7 | A `PRICE_POLL_INTERVAL_SECONDS` value of 0, a negative number or a non-numeric value MUST fall back to 15 with exactly one logged warning and MUST NOT block start-up. | S4-US-7/3; PRD FR-45; Constitution II |
| FR-4.8 | In real mode, adding a ticker the provider resolves MUST succeed, and the ticker MUST show "no price" until its first successful poll. | S4-US-7/4; PRD FR-6, FR-2, FR-7 |
| FR-4.9 | In real mode, adding a symbol the provider cannot resolve MUST return 400 `{"error": "..."}` and MUST NOT add the ticker. | S4-US-7/4; PRD FR-6 |
| FR-4.10 | In real mode, a provider outage while validating an added ticker MUST return 400 with a message saying the symbol could not be validated. The message MUST NOT say "unknown symbol", and the ticker MUST NOT be added. | S4-US-7/4; PRD FR-6 |
| FR-4.11 | The real provider and the simulator MUST implement one market-data interface, and one unit test MUST run the same assertions against both. | S4-US-7/5; PRD NFR-12; Constitution II |
| FR-4.12 | The price cache, SSE and trade code MUST contain no branch on the price source. | S4-US-7/5; PRD NFR-12 |
| FR-4.13 | A provider price that is 0, negative, null or non-numeric MUST be ignored. The ticker's previous value MUST be kept, and it MUST NOT be stored or shown as 0. | S4-US-7/6; PRD FR-7; Constitution III |
| FR-4.14 | A provider call that does not return within a bounded time MUST be abandoned and counted as a failed poll (see FR-4.17). | S4-US-7/6; PRD NFR-2 |
| FR-4.15 | All Sprint 4 tests MUST use a fake provider and MUST NOT need a real key or network. | S4-US-7/7; Constitution VII; PRD FR-53 |
| FR-4.16 | A sentinel `MASSIVE_API_KEY` value MUST NOT appear in logs or API responses, including the invalid-interval warning and provider-error paths. | S4-US-7/7; PRD FR-49; Constitution VI |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-4.1 | Market data MUST sit behind one interface, so swapping sources needs no change in cache, SSE or trade code. | PRD NFR-12; Constitution II |
| NFR-4.2 | Each poll MUST fetch all required tickers in one batch or snapshot request, not one request per ticker, to stay inside the free-tier rate limit. | Sprint 4 note; PRD R-7; PRD FR-2. No numeric target added. |
| NFR-4.3 | The app MUST start with no market-data key, an empty key or an invalid poll interval. | PRD FR-45; Constitution II |
| NFR-4.4 | Secrets MUST NOT appear in logs, the DB, API responses or the UI. | PRD NFR-10, FR-49; Constitution VI |
| NFR-4.5 | A hanging or failing provider MUST NOT block the event loop or any non-price endpoint. | PRD NFR-2; Constitution II |

### US-5 (real-data parts) — Stale prices are marked and block trading

*Epic: EP-1. As a learner, I want to see when prices are stale or missing, and be stopped from trading on them, so that I never trade on prices I cannot trust.* About 3 h. Covers FR-7, FR-19, FR-23.

**Acceptance criteria**
- [ ] A failed poll (timeout, network error, any HTTP 4xx or 5xx including 429, unparseable body) marks every real-mode price stale with its last known value; the next successful poll clears the marks without reload.
- [ ] No price ever comes from the simulator in real mode, and the label never changes on failure.
- [ ] A never-priced ticker shows "no price", never 0, in the watchlist, positions and SSE; a position with no price shows "n/a" P&L.
- [ ] A manual buy or sell with a stale or missing price returns 400 `{"error": "price is stale"}` with no state change, even if that ticker's cached price is recent (staleness follows provider state).
- [ ] The check lives in `is_price_usable`, so Confirm (Sprint 5) gets it without new code; a test calls the shared path directly.
- [ ] The stale marker is text, not colour alone; `/api/health` and other reads keep working while the provider fails.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-4.17 | In real mode, a failed poll MUST mark every real-mode price stale and keep its last known value. A failed poll is a timeout, a network error, any HTTP 4xx or 5xx (including 429), or an unparseable body. | S4-US-5/1; PRD FR-7 |
| FR-4.18 | The next successful poll MUST clear the stale marks, and the UI MUST update without a page reload. | S4-US-5/1; PRD FR-7 |
| FR-4.19 | In real mode the system MUST NOT take any price from the simulator at any time, including during a failure. | S4-US-5/2; PRD FR-7; Constitution II |
| FR-4.20 | The data-source label MUST NOT change when a poll fails. | S4-US-5/2; Constitution III |
| FR-4.21 | A never-priced ticker MUST show "no price", never 0, in the watchlist, the positions table and SSE events. | S4-US-5/3; PRD FR-7; Constitution III |
| FR-4.22 | A position with no price MUST show unrealized P&L as "n/a", never 0. | S4-US-5/3; PRD FR-23 |
| FR-4.23 | A manual buy or sell with a stale or missing price MUST return 400 `{"error": "price is stale"}` and change no cash, position or trade record. | S4-US-5/4; PRD FR-7, FR-19; Constitution III, V |
| FR-4.24 | The stale decision MUST follow provider state, not cache age. A buy or sell MUST be blocked after a failed poll even if that ticker's cached price was updated recently. | S4-US-5/4; PRD FR-7 |
| FR-4.25 | The stale and missing-price check MUST live in `is_price_usable`, and manual trades MUST call it. Sprint 5 Confirm MUST be able to reuse it with no new check. A test MUST call the shared path directly. | S4-US-5/5; PRD FR-31; Constitution V, VII |
| FR-4.26 | The stale marker MUST be visible text, not colour alone. | S4-US-5/6; PRD NFR-8; Constitution III |
| FR-4.27 | While the provider fails, `/api/health` and the other read endpoints MUST keep returning successfully. | S4-US-5/6; PRD FR-50; Constitution II |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-4.6 | A rejected stale-price trade MUST be atomic: no partial write to cash, positions or the trade log. | PRD NFR-2, NFR-3; Constitution V |
| NFR-4.7 | The app MUST NOT present a stale or missing price as current or as 0, or substitute simulated data. | PRD NFR-7; Constitution III |
| NFR-4.8 | Stale and "no price" states MUST be perceivable without colour (text), at AA contrast. | PRD NFR-8; Constitution III |
| NFR-4.9 | Provider failure MUST NOT take down core features (reads, watchlist, health) and the app MUST recover automatically on the next successful poll. | PRD NFR-2; Constitution II |

### US-3 (real-data part) — Honest source label and "Daily change" in real mode

*Epic: EP-1. As a learner, I want the app to say clearly that I am looking at real market data, and what the change figure is measured from, so that I never misread it.* About 1 h. Covers FR-8 (real mode).

**Acceptance criteria**
- [ ] The label reads "Real market data" when the key is set, from the backend's mode field, and "Loading" until known (never defaults to "Simulated prices").
- [ ] The header reads "Daily change"; change % = (price − previous close) / previous close; a missing or zero previous close shows "n/a".
- [ ] The label stays "Real market data" while the provider fails (the stale mark shows health separately).
- [ ] API and UI tests cover both key states with a fake provider.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-4.28 | The UI label MUST read "Real market data" when the backend's mode field says real, and "Loading" until the mode is known. It MUST NOT default to "Simulated prices". | S4-US-3/1; PRD FR-8; Constitution III |
| FR-4.29 | In real mode the change column header MUST read "Daily change". | S4-US-3/2; PRD FR-8; Constitution III |
| FR-4.30 | In real mode, change % MUST equal (price minus previous close) divided by previous close. | S4-US-3/2; PRD FR-8, Q-11 (assumed previous close, A1) |
| FR-4.31 | When previous close is missing or zero, the change MUST show "n/a", with no division error and no 0.00%. | S4-US-3/2; Constitution III |
| FR-4.32 | The label MUST stay "Real market data" while the provider fails. Health is shown only by the separate stale marker. | S4-US-3/3; PRD FR-7, FR-8 |
| FR-4.33 | API and UI tests MUST cover both key states (empty and set) with a fake provider. | S4-US-3/4; Constitution VII; PRD FR-53 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-4.10 | The label MUST come from the backend's actual mode, never from client assumption, so simulated data is never presented as real. | PRD NFR-7; Constitution III |
| NFR-4.11 | The label and the header MUST be text, not colour alone, and keyboard and AA-contrast rules MUST hold. | PRD NFR-8; Constitution III |

---

## Sprint 5 — Assistant backend, proposals and mock LLM (Days 10–12.5) [NOT STARTED]

**Goal:** the backend can chat with a portfolio-aware assistant, turn its trade ideas into pending proposals, and execute them only through an explicit confirm, with the rest of the app working when the assistant is down.

**Dependencies:** Sprint 3
**Touches:** `backend/app/assistant/**`, `backend/app/api/chat.py`, `backend/app/api/proposals.py`, `backend/app/db/proposals.py`
**Spec:** not written yet

### US-13 (+ US-18, FR-52) — Chat, saved history and the mock LLM

*Epic: EP-3 (backend). As a learner, I want to chat with an assistant that sees my portfolio and whose history is saved, so that answers are specific to me and I can pick up after a refresh.* About 3 h.

**Acceptance criteria**
- [ ] With `LLM_MOCK=true`, `POST /api/chat` returns 200 with a reply, a `proposals` list and a `notices` list; messages are saved; no network call is made. The mock gives identical replies for a valid proposal, an explain reply, an invalid proposal and a failure.
- [ ] The context holds cash, positions with P&L, watchlist prices, total value, data mode and the last 10 messages (asserted on the captured payload); a ticker without a price is marked "no price".
- [ ] Malformed model output gives 200 with a notice, no proposals and no state change; invalid trade fields (negative or zero quantity, unknown side, above 1,000,000, above 4 dp, bad ticker) are dropped with an error and do not affect the others.
- [ ] After a restart `GET /api/chat/history` returns all earlier messages in order.
- [ ] An empty or whitespace message, or one over 2,000 characters, returns 400 and saves nothing.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-5.1 | With `LLM_MOCK=true`, `POST /api/chat` MUST return 200 with a reply, a `proposals` list and a `notices` list for a valid message. | S5-US13/1, PRD FR-27, FR-29, FR-52 |
| FR-5.2 | The system MUST save both the user message and the assistant reply in SQLite when a chat call succeeds. | S5-US13/1, PRD FR-37, Constitution V |
| FR-5.3 | With `LLM_MOCK=true` the system MUST make no network call. | S5-US13/1, PRD FR-52, Constitution VII |
| FR-5.4 | The mock LLM MUST return the same output every time for the same trigger, for each of four cases: valid proposal, explain reply, invalid proposal, failure. | S5-US13/1, PRD FR-52, Constitution VII, A1, A5 |
| FR-5.5 | The context sent to the model MUST hold cash, positions with unrealized P&L, watchlist prices, total value and data mode (simulated or real). A test MUST assert this on the captured payload. | S5-US13/2, PRD FR-28 |
| FR-5.6 | The context MUST hold the last 10 messages of the history, in order, and no more than 10. | S5-US13/2, PRD FR-28 |
| FR-5.7 | The context MUST mark any ticker without a price as "no price", never 0. | S5-US13/2, Constitution III, PRD FR-7 |
| FR-5.8 | If the model output is malformed, `POST /api/chat` MUST return 200 with a notice, an empty `proposals` list and no change to cash, positions, trades, watchlist or proposals. | S5-US13/3, PRD FR-29, Constitution V |
| FR-5.9 | The system MUST validate each model-proposed trade field server-side and drop any trade with a negative or zero quantity, an unknown side, a quantity above 1,000,000, a quantity above 4 decimal places, or a bad ticker. Each dropped trade MUST be reported in an error. | S5-US13/3, PRD FR-38, FR-15, Constitution IV and V |
| FR-5.10 | A dropped invalid trade MUST NOT block or change the other valid trades in the same reply. | S5-US13/3, PRD FR-33 |
| FR-5.11 | After a restart, `GET /api/chat/history` MUST return all earlier messages in their original order. | S5-US13/4, PRD FR-27, FR-37 |
| FR-5.12 | `POST /api/chat` MUST return 400 `{"error": "..."}` and save nothing when the message is empty, whitespace only, or longer than 2,000 characters. | S5-US13/5, PRD FR-27 (2,000 is a PRD assumption), PRD §6 preamble |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-5.1 | The system MUST treat every LLM output field and the chat message as untrusted input, validated server-side. | PRD NFR-5, FR-38, Constitution V |
| NFR-5.2 | Chat history MUST persist in SQLite and MUST NOT be held only in memory. | PRD NFR-3, FR-37, Constitution V |
| NFR-5.3 | The mock LLM tests MUST pass with no real LLM or market-data key and no network. | PRD FR-52, FR-53, Constitution VII |
| NFR-5.4 | Money figures in the model context MUST NOT be computed as binary floating point. | PRD NFR-3, R-10, Constitution IV |
| NFR-5.5 | The model context and chat responses MUST NOT contain any API key value. | PRD NFR-10, FR-49, Constitution VI |

### US-14 — Pending proposals with expiry

*Epic: EP-3. As a learner, I want each AI trade shown as a pending proposal with ticker, side, quantity, estimate and cash impact, so that I understand the effect before I act.* About 1.5 h. Covers FR-30, FR-33, FR-35, FR-34 (creation, expiry).

**Acceptance criteria**
- [ ] A valid trade becomes a stored `pending` proposal (id, created_at, ticker, side, quantity, estimated price and total, cash before and after) and changes no cash, position or trade.
- [ ] Typing "yes" or "confirm" in chat executes nothing.
- [ ] A trade that would fail now (insufficient cash, oversell, unheld, no price) is returned in `errors` with a plain reason and is not stored as pending; one failure never blocks the others in the same reply.
- [ ] `GET /api/proposals` and `/api/proposals/{id}` return status, current price and estimate, and a `price_moved_over_2pct` flag (true only above 2.00%); pending proposals survive a restart.
- [ ] A pending proposal 5 minutes old or older reads as `expired` and is persisted so on read (no background job; boundary tested with a controllable clock).
- [ ] Valid AI watchlist changes apply without confirmation and are returned; invalid ones are errors.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-5.13 | A valid AI-proposed trade MUST be stored as a `pending` proposal with id, created_at, ticker, side, quantity, estimated price, estimated total, cash before and cash after. | S5-US14/1, PRD FR-30, FR-33, FR-34, Constitution I |
| FR-5.14 | Creating a proposal MUST change no cash, position or trade record. | S5-US14/1, PRD FR-30, Constitution I |
| FR-5.15 | Typing "yes" or "confirm" in chat MUST execute nothing. Only the confirm endpoint may execute a proposal. | S5-US14/2, PRD FR-30, Constitution I |
| FR-5.16 | A trade that would fail now (insufficient cash, oversell, unheld ticker, no price) MUST be returned in `errors` with a plain-language reason and MUST NOT be stored as pending. | S5-US14/3, PRD FR-33, Constitution I |
| FR-5.17 | One failing trade MUST NOT block the other trades in the same reply. | S5-US14/3, PRD FR-33 |
| FR-5.18 | `GET /api/proposals` and `GET /api/proposals/{id}` MUST return the status, the current price and the estimate for each proposal. | S5-US14/4, PRD FR-34 |
| FR-5.19 | The proposal response MUST include a `price_moved_over_2pct` flag that is true only when the move since the proposal is above 2.00%, and false at exactly 2.00% or below. | S5-US14/4, PRD FR-31, A3 |
| FR-5.20 | Pending proposals MUST survive a restart with their status unchanged. | S5-US14/4, PRD FR-34, FR-37 |
| FR-5.21 | A pending proposal that is 5 minutes old or older MUST be read as `expired`, and the status MUST be persisted as `expired` at that read. | S5-US14/5, PRD FR-34 |
| FR-5.22 | Expiry MUST be evaluated on read or confirm only, with no background job. The expiry boundary MUST be testable through an injectable clock. | S5-US14/5, PRD FR-34, Constitution VII |
| FR-5.23 | Valid AI watchlist changes MUST be applied without confirmation and returned in the chat response. | S5-US14/6, PRD FR-35 (assumption Q-3) |
| FR-5.24 | Invalid AI watchlist changes MUST be returned as errors and MUST NOT change the watchlist. | S5-US14/6, PRD FR-35, FR-38 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-5.6 | Proposal amounts (estimated price, total, cash before and after) MUST use the money representation chosen in the Sprint 1 ADR, never binary float. | PRD NFR-3, R-10, Constitution IV |
| NFR-5.7 | Proposal creation MUST apply the same validation rules as manual trades. | PRD FR-31, FR-33, Constitution V |
| NFR-5.8 | Proposal statuses MUST persist in SQLite. | PRD FR-37, NFR-3, Constitution V |
| NFR-5.9 | Proposal reasons shown to the user MUST NOT contain stack traces or internal codes. | S5-US15/6, PRD NFR-5 |
| NFR-5.10 | Every AI watchlist change MUST be visible to the learner in the chat response. | PRD FR-35, NFR-7 |

### US-15 (+ US-16) — Confirm and reject, with plain-language failures

*Epic: EP-3. As a learner, I want to confirm or reject each proposal and get a plain-language reason if it fails, so that I stay in control and know why something did not happen.* About 2 h. Covers FR-31, FR-32, FR-34, FR-34a.

**Acceptance criteria** (one per transition row)
- [ ] Confirm on pending with a fresh price returns 200 and creates exactly one trade through the shared path with `origin: ai_confirmed`, filled at the confirm-time price; the response shows the estimate and the actual fill; state `confirmed`.
- [ ] Confirm on confirmed returns 200 with the original result and no new trade; two simultaneous confirms create exactly one trade.
- [ ] Confirm on rejected, failed or expired returns 409 with no state change; confirm past 5 minutes returns 409 and state `expired`, checked before the stale-price check.
- [ ] Reject on pending returns 200 and state `rejected`; reject on rejected returns 200; reject on confirmed, failed or expired returns 409 (the `expired` case is provisional); unknown id returns 404.
- [ ] Confirm on pending with a stale or missing price returns 400 "price is stale", state stays `pending`, the expiry clock keeps running.
- [ ] Confirm on a proposal now permanently invalid (insufficient cash, oversell, invalid quantity) returns 400 stating the amounts and sets `failed`; no stack traces or internal codes reach the user.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-5.25 | Confirm on a `pending` proposal with a fresh price MUST return 200 and create exactly one trade through the shared manual-trade validation and execution path, with `origin: ai_confirmed`, filled at the confirm-time price. | S5-US15/1, PRD FR-31, FR-34a, FR-14, Constitution I and V |
| FR-5.26 | The confirm response MUST show the estimate and the actual fill, and the proposal state MUST become `confirmed`. | S5-US15/1, PRD FR-31 |
| FR-5.27 | Confirm on a `confirmed` proposal MUST return 200 with the original result and create no new trade. | S5-US15/2, PRD FR-34a, FR-32 |
| FR-5.28 | Two simultaneous confirms of one proposal MUST create exactly one trade. | S5-US15/2, PRD FR-32, FR-53, Constitution I and VII |
| FR-5.29 | Confirm on a `rejected`, `failed` or `expired` proposal MUST return 409 `{"error": ...}` with no state change. | S5-US15/3, PRD FR-34a |
| FR-5.30 | Confirm on a proposal 5 minutes old or older MUST return 409 and set the state to `expired`. The expiry check MUST run before the stale-price check. | S5-US15/3, PRD FR-34, FR-34a |
| FR-5.31 | Reject on a `pending` proposal MUST return 200, set the state to `rejected`, and change no cash, position or trade. | S5-US15/4, PRD FR-32, FR-34a, Constitution I |
| FR-5.32 | Reject on a `rejected` proposal MUST return 200 with no change. | S5-US15/4, PRD FR-34a |
| FR-5.33 | Reject on a `confirmed`, `failed` or `expired` proposal MUST return 409 with no state change. The `expired` case is provisional. | S5-US15/4, PRD FR-34a, A4 |
| FR-5.34 | Confirm or reject on an unknown proposal id MUST return 404. | S5-US15/4, PRD FR-34a |
| FR-5.35 | Confirm on a `pending` proposal whose price is stale or missing MUST return 400 "price is stale", keep the state `pending`, and leave the 5-minute expiry clock running. | S5-US15/5, PRD FR-7, FR-34, FR-34a, Constitution III |
| FR-5.36 | Confirm on a proposal that is now permanently invalid (insufficient cash, oversell, invalid quantity) MUST return 400 with a reason that states the amounts, and MUST set the state to `failed` with no trade created. | S5-US15/6, PRD FR-33, FR-34a |
| FR-5.37 | Confirm and reject error responses MUST be plain language and MUST NOT contain stack traces or internal codes. | S5-US15/6, PRD FR-33, §6 preamble |
| FR-5.38 | The system MUST re-validate a proposal at confirm time, not rely on the proposal-time check. | PRD FR-33, Constitution I |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-5.11 | Confirm MUST be atomic and race-safe, so a rejected or failed confirm leaves cash, positions and trades unchanged. | PRD FR-20, NFR-2, Constitution V |
| NFR-5.12 | Confirm MUST be idempotent per proposal. | PRD FR-32, Constitution I |
| NFR-5.13 | Trade records MUST remain append-only, and each confirmed trade MUST carry `origin` `ai_confirmed`. | PRD FR-14, Constitution I and V |
| NFR-5.14 | After confirmed trades, cash plus position values MUST still reconcile to the cent. | PRD FR-22, NFR-3, Constitution IV |
| NFR-5.15 | The proposal transition table (FR-34a) MUST have an automated test per row. | PRD FR-53, Constitution VII |
| NFR-5.16 | AI-originated trades executed without confirmation MUST be 0. | PRD G-2, Constitution I |

### US-17 — The app keeps working when the assistant is down

*Epic: EP-3. As a learner, I want the app to keep working when the assistant is down, so that I can still practise.* About 1 h. Covers FR-36.

**Acceptance criteria**
- [ ] With no key (and `LLM_MOCK` not true) the app starts and health returns 200; `POST /api/chat` returns 503 `{"error": "assistant unavailable"}` for no key, an LLM error, a 30 s timeout and the mock failure trigger, each with no state change.
- [ ] A reply arriving after the timeout is discarded: nothing saved, no proposal.
- [ ] With the LLM failing, price reads, watchlist add and remove, manual buy and sell and portfolio reads all succeed (automated); confirm and reject on an existing pending proposal still work.
- [ ] No key value appears in logs, the DB or any response.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-5.39 | With no `OPENROUTER_API_KEY` and `LLM_MOCK` not true, the app MUST start and `/api/health` MUST return 200. | S5-US17/1, PRD FR-36, FR-45, FR-50, Constitution II |
| FR-5.40 | `POST /api/chat` MUST return 503 `{"error": "assistant unavailable"}` for each of: no key, an LLM error, a 30-second timeout, and the mock failure trigger. It MUST never return an unhandled 500. | S5-US17/1, PRD FR-36, Constitution II |
| FR-5.41 | Each 503 case MUST leave cash, positions, trades, watchlist and proposals unchanged. | S5-US17/1, PRD FR-36 |
| FR-5.42 | The system MUST NOT save the user message when `POST /api/chat` returns 503. | S5-US17/1, A2 |
| FR-5.43 | The LLM call MUST time out after 30 seconds, and that timeout MUST count as unavailable. | S5-US17/1, PRD FR-36 |
| FR-5.44 | A reply that arrives after the timeout MUST be discarded, with no message saved and no proposal created. | S5-US17/2, PRD FR-36, Constitution V |
| FR-5.45 | While the LLM fails, price reads, watchlist add and remove, manual buy and sell, and portfolio reads MUST all succeed. An automated test MUST assert this. | S5-US17/3, PRD FR-36, FR-53, Constitution II |
| FR-5.46 | While the LLM fails, confirm and reject on an existing pending proposal MUST still work. | S5-US17/3, PRD FR-36, Constitution II |
| FR-5.47 | No API key value MUST appear in logs, the DB or any response, including the 503 body. | S5-US17/4, PRD FR-49, NFR-10, Constitution VI |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-5.17 | LLM and provider failures MUST NOT take down core features. | PRD NFR-2, Constitution II |
| NFR-5.18 | `/api/health` MUST be independent of LLM state. | PRD FR-50, Constitution II |
| NFR-5.19 | The chat wait MUST be bounded by the 30-second timeout. No other numeric latency target applies. | PRD NFR-1, FR-36 |
| NFR-5.20 | The G-3 tests (core operations with no key and with a forced LLM error) MUST pass with no real key or network. | PRD FR-53, G-3, Constitution VII |
| NFR-5.21 | Logs MUST be reviewed for secret leakage for any logging added in this sprint. | PRD NFR-10, Constitution (Development Workflow) |

---

## Sprint 6 — Chat screen, proposal cards and disclaimer (Days 12.5–15) [NOT STARTED]

**Goal:** the learner can chat, see each proposed trade as a clear card, and confirm or reject it, with plain failure messages and a visible "not financial advice" note.

**Dependencies:** Sprint 5
**Touches:** `frontend/src/components/chat/**`, `frontend/src/components/proposals/**`
**Spec:** not written yet

### US-13 + US-18 + US-27 — Chat panel with history and disclaimer

*Epics: EP-3 (UI), EP-6. As a learner, I want a chat panel that shows my conversation, keeps it after a refresh and carries a "not financial advice" note, so that I can pick up where I left off and never treat suggestions as advice.* About 2.5 h. Covers FR-27 (UI), FR-35, FR-51.

**Acceptance criteria**
- [ ] The panel shows an input, Send and the text "Not financial advice" on first render and in every state (empty, loading, normal, unavailable, error).
- [ ] Sending shows the message at once and a loading indicator until the reply (bounded by the 30 s timeout); empty or whitespace sends nothing; over 2,000 characters shows "Message too long (max 2,000)".
- [ ] A refresh reloads the full stored history in order, with proposal cards in their stored status.
- [ ] AI watchlist changes show one plain inline line each ("Added PLTR to watchlist") with no Confirm control, and the watchlist panel updates without reload.
- [ ] Send is disabled while a request is in flight; HTML or script in a message renders as plain text; typing "yes" is an ordinary message.
- [ ] Input and Send are keyboard-reachable with visible focus; new replies are announced via a live region.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-6.1 | The chat panel MUST render a message input, a Send control and the text "Not financial advice" on first render and in every state (empty, loading, normal, unavailable, error). | PRD FR-51; Constitution III; S6-A/1 |
| FR-6.2 | On Send, the UI MUST show the user's message in the conversation at once, before the reply arrives. | PRD FR-27; S6-A/2 |
| FR-6.3 | While a chat request is in flight, the UI MUST show a loading indicator. The indicator MUST end when the backend returns a reply or an error, including the 503 produced by the 30 s timeout, so the wait is bounded by the backend limit. | PRD FR-27, FR-36, NFR-1; S6-A/2; A1 |
| FR-6.4 | An empty or whitespace-only message MUST send no request and add no message. | PRD FR-27; S6-A/2 |
| FR-6.5 | A message over 2,000 characters MUST NOT be sent, and the UI MUST show "Message too long (max 2,000)". | PRD FR-27 (2,000 is an assumption, Q-12); S6-A/2 |
| FR-6.6 | After a page refresh, the chat panel MUST reload the full stored history in chronological order. | PRD FR-27, FR-37; S6-A/3 |
| FR-6.7 | After a refresh, each proposal card in the history MUST show its stored status (pending, confirmed, rejected, failed or expired), not a default status. | PRD FR-34, FR-37; S6-A/3 |
| FR-6.8 | Each AI watchlist change MUST show as one plain inline line (for example "Added PLTR to watchlist") with no Confirm or Reject control. | PRD FR-35 (Q-3 assumption); S6-A/4 |
| FR-6.9 | After an AI watchlist change, the watchlist panel MUST update without a page reload. | PRD FR-35; S6-A/4 |
| FR-6.10 | Send MUST be disabled while a chat request is in flight, so no second message can be sent until the first resolves. | S6-A/5; A2 |
| FR-6.11 | HTML or script in a user or assistant message MUST render as plain text and never execute or be interpreted as markup. | PRD NFR-5; Constitution V; S6-A/5 |
| FR-6.12 | Sending "yes" (any case) MUST be handled as an ordinary chat message. It MUST NOT trigger any confirm call or any trade. | PRD FR-30; Constitution I; S6-A/5 |
| FR-6.13 | The input and Send MUST be reachable and operable by keyboard, with a visible focus indicator. | PRD NFR-8; S6-A/6 |
| FR-6.14 | New assistant replies MUST be announced through a live region. | PRD NFR-8; S6-A/6 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-6.1 | The chat panel (text, disclaimer, focus ring, Send) MUST meet AA contrast, and no state MUST rely on colour alone. | PRD NFR-8; Constitution III, Additional Constraints |
| NFR-6.2 | Content from the assistant or the user MUST be treated as untrusted when rendered (no raw HTML injection path in the chat view). | PRD NFR-5, R-11; Constitution V |
| NFR-6.3 | Chat history MUST come from the persisted SQLite store, so it survives an app restart as well as a refresh. | PRD NFR-3, FR-37; Constitution V |
| NFR-6.4 | No key or secret value MUST appear anywhere in the chat UI. | PRD FR-49, NFR-10; Constitution VI |

### US-14 + US-15 — Proposal cards with Confirm and Reject

*Epic: EP-3 (UI). As a learner, I want each proposed trade shown as a card with ticker, side, quantity, estimate and cash impact, plus Confirm and Reject, so that I understand the effect before I act and stay in control.* About 3 h. Covers FR-30, FR-31, FR-34, FR-34a (UI).

**Acceptance criteria**
- [ ] A card shows ticker, Buy or Sell as text, quantity, estimated price and total, cash before and after, and status "Pending"; cash is unchanged until Confirm.
- [ ] Confirm sends exactly one request and the card shows "Confirmed" with the actual fill beside the estimate; cash and positions update; Reject shows "Rejected" with nothing changed.
- [ ] A double click disables the control after the first action; a repeated 200 shows the original fill with no second trade.
- [ ] Above a 2.0% move the card shows "Price moved +x% since proposal. New estimate $…" and Confirm stays a single click (at 2.0% or less no warning); the warning shows only on pending cards.
- [ ] A proposal 5 minutes old shows "Expired" with no Confirm or Reject; a 409 on Confirm updates the card to its real state and never shows "Confirmed"; expiry follows server state, not a browser timer.
- [ ] A stale-price 400 leaves the card Pending with "Price is stale, try again when prices refresh".
- [ ] With two proposals in one reply, acting on one leaves the other independently actionable; only the Confirm button ever calls the confirm endpoint.
- [ ] Confirm and Reject are focusable buttons (Enter or Space) with visible focus, and status is text plus icon, not colour alone.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-6.15 | A pending proposal card MUST show the ticker, Buy or Sell as text, the quantity, the estimated price and total, cash before and after, and the status "Pending". | PRD FR-30, FR-34; S6-B/1 |
| FR-6.16 | While a proposal is pending, the displayed cash and positions MUST be unchanged by the proposal itself. They change only after a Confirm succeeds. | PRD FR-30; Constitution I; S6-B/1 |
| FR-6.17 | Clicking Confirm MUST send exactly one confirm request for that proposal. | PRD FR-32; S6-B/2 |
| FR-6.18 | After a successful Confirm, the card MUST show "Confirmed" with the actual fill price and total beside the estimate. | PRD FR-31; S6-B/2 |
| FR-6.19 | After a successful Confirm, the cash and positions displayed in the app MUST update to reflect the trade. | PRD FR-31; S6-B/2 |
| FR-6.20 | Clicking Reject MUST show "Rejected" on the card and change no cash, positions or trades. | PRD FR-32; S6-B/2 |
| FR-6.21 | A double click on Confirm or Reject MUST disable the controls after the first action, so only one request is sent. | PRD FR-32; S6-B/3 |
| FR-6.22 | If a confirm returns 200 for an already confirmed proposal, the card MUST show the original fill and the UI MUST NOT show or imply a second trade. | PRD FR-32, FR-34a; Constitution I; S6-B/3 |
| FR-6.23 | When a pending proposal's price has moved more than 2.0% since the proposal, the card MUST show "Price moved +x% since proposal. New estimate $…". | PRD FR-31, Q-15, Q-24; S6-B/4; A3 |
| FR-6.24 | At a 2.0% move or less, the card MUST show no price-move warning. When the warning is shown, Confirm MUST remain a single click with no extra dialog. | PRD FR-31, Q-24; S6-B/4 |
| FR-6.25 | The price-move warning MUST appear only on cards in the pending state. | S6-B/4 |
| FR-6.26 | A proposal 5 minutes old or more MUST show "Expired" with no Confirm or Reject controls. | PRD FR-34, Q-16; S6-B/5 |
| FR-6.27 | A 409 response to Confirm MUST update the card to the proposal's real state, and the card MUST NOT show "Confirmed". | PRD FR-34a, Q-25; S6-B/5 |
| FR-6.28 | The card's expiry state MUST come from server state (read or confirm response), never from a browser-side timer. | PRD FR-34; S6-B/5; A4 |
| FR-6.29 | A 400 "price is stale" response to Confirm MUST leave the card Pending and show "Price is stale, try again when prices refresh". | PRD FR-7, FR-34a; Constitution III; S6-B/6 |
| FR-6.30 | When one reply holds several proposals, acting on one MUST NOT change or disable the others, and each stays independently actionable. | PRD FR-33; S6-B/7 |
| FR-6.31 | Only the Confirm button MUST call the confirm endpoint. No chat text, keyboard shortcut outside the focused button, or other control may. | PRD FR-30; Constitution I; S6-B/7 |
| FR-6.32 | Confirm and Reject MUST be focusable buttons operable with Enter and Space, with a visible focus indicator. | PRD NFR-8; S6-B/8 |
| FR-6.33 | Every card status (Pending, Confirmed, Rejected, Failed, Expired) MUST be shown as text plus an icon, not by colour alone. | PRD FR-9 (principle), NFR-8; Constitution III; S6-B/8 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-6.5 | Money shown on cards (estimate, total, fill, cash before and after, new estimate) MUST be the server-supplied values. The UI MUST NOT recompute them with binary floating point. | PRD NFR-3, R-10; Constitution IV; A5 |
| NFR-6.6 | No AI-originated change to cash, positions or trades MUST happen without the user's explicit Confirm click on that specific card. | PRD FR-30, G-2; Constitution I |
| NFR-6.7 | A card for a pending or failed proposal MUST NOT state or imply that the trade was executed. | PRD AB-2, NFR-9; Constitution I |
| NFR-6.8 | Card text and focus indicators MUST meet AA contrast, and the Confirm and Reject flows MUST be fully keyboard-operable. | PRD NFR-8; Constitution Additional Constraints |
| NFR-6.9 | Confirm from the UI MUST be safe against repeated or concurrent clicks. The UI side MUST NOT add a path that could produce a second trade (exactly once, with the backend idempotency). | PRD FR-32, NFR-2; Constitution I, V |

### US-16 + US-17 — Plain-language failures and the "assistant unavailable" state

*Epic: EP-3 (UI). As a learner, I want clear explanations when a proposal or the assistant fails, and the rest of the app to keep working, so that I know why something failed and can still practise.* About 2 h. Covers FR-33, FR-36 (UI), FR-29 (notice).

**Acceptance criteria**
- [ ] A 503 shows "Assistant unavailable" in the chat, keeps the typed text and keeps the disclaimer visible; watchlist, prices, positions and the manual trade ticket keep working; the state clears when a later message succeeds.
- [ ] An invalid proposal shows its reason in plain language with no Confirm; with one valid and one invalid proposal in a reply, the valid one keeps Confirm and Reject.
- [ ] A confirm failure for insufficient cash or oversell shows "Failed" with the backend's reason and no further Confirm.
- [ ] A malformed-output notice shows "The assistant's reply could not be used" with no cards and no state change.
- [ ] Messages use text plus icon, are announced via the live region, never show raw exceptions or secrets, and a 500 or network error shows "Something went wrong, try again" without crashing the page.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-6.34 | On a 503 from `POST /api/chat`, the chat MUST show "Assistant unavailable". | PRD FR-36; Constitution II; S6-C/1 |
| FR-6.35 | On a 503, the text the user typed MUST stay in the input. | S6-C/1 |
| FR-6.36 | In the unavailable state, the "Not financial advice" disclaimer MUST stay visible. | PRD FR-51; S6-C/1 |
| FR-6.37 | In the unavailable state, the watchlist, prices, positions and manual trade ticket MUST keep working (view and act). | PRD FR-36, G-3; Constitution II; S6-C/1 |
| FR-6.38 | The unavailable state MUST clear when a later message succeeds. | S6-C/1 |
| FR-6.39 | An invalid proposal MUST show its reason in plain language and no Confirm control. | PRD FR-33; S6-C/2 |
| FR-6.40 | With one valid and one invalid proposal in a reply, the valid card MUST keep Confirm and Reject and the invalid one MUST show its failure inline. | PRD FR-33; S6-C/2 |
| FR-6.41 | A confirm failure for insufficient cash or oversell MUST show "Failed" with the backend's reason, and no further Confirm control on that card. | PRD FR-33, FR-34a; S6-C/3 |
| FR-6.42 | A malformed-output notice MUST show "The assistant's reply could not be used" and render no proposal cards. | PRD FR-29; Constitution V; S6-C/4 |
| FR-6.43 | A malformed-output reply MUST cause no state change in the UI: no cash, position or watchlist update. | PRD FR-29; S6-C/4 |
| FR-6.44 | Failure messages MUST use text plus an icon, not colour alone. | PRD NFR-8; S6-C/5 |
| FR-6.45 | Failure messages MUST be announced through the live region. | PRD NFR-8; S6-C/5 |
| FR-6.46 | The UI MUST NOT display raw exceptions, stack traces, internal codes or secrets in any failure message. | PRD FR-49, NFR-10; Constitution VI; S6-C/5 |
| FR-6.47 | A 500 response or a network error on a chat or proposal action MUST show "Something went wrong, try again". | S6-C/5 |
| FR-6.48 | A 500 or network error MUST NOT crash or blank the page, and the rest of the app MUST keep working. | PRD NFR-2; S6-C/5 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-6.10 | With the assistant unavailable, 100% of price, watchlist, trade and portfolio UI operations MUST keep succeeding; only chat degrades. | PRD G-3, NFR-2; Constitution II |
| NFR-6.11 | Failure and unavailable states MUST meet AA contrast and be conveyed without relying on colour alone. | PRD NFR-8; Constitution III |
| NFR-6.12 | No secret or key value MUST appear in any failure message, console output shown to the user, or UI element. | PRD FR-49, NFR-10; Constitution VI |
| NFR-6.13 | Failure messages MUST be in plain language a learner can follow, relaying the backend's reason where one exists. | PRD US-16; S6-C/2, S6-C/3 |

---

## Sprint 7 — Explain a position, local explain log and trend readout (Days 15–17.5) [NOT STARTED]

**Goal:** the learner can ask for a grounded explanation of any position, and every request is logged locally so the "needs help less over time" trend can be read.

**Dependencies:** Sprint 5
**Touches:** `backend/app/explain/**`, `backend/app/api/explain.py`, `frontend/src/components/positions/ExplainButton.tsx`
**Spec:** not written yet

### US-19 — Explain a position

*Epic: EP-4. As a learner, I want an Explain button on a position row, or a chat request, so that I get a plain-language explanation of that position quickly.* About 3 h. Covers FR-39, FR-40.

**Acceptance criteria**
- [ ] Each position row has an Explain button operable by keyboard.
- [ ] For 10 AAPL at average cost $100.00, price $110.00 and total value $2,100.00, the explanation states qty 10, avg cost $100.00, price $110.00, unrealized P&L +$100.00 (+10.00%), share of portfolio 52.38% and the data-mode label; a mock-LLM test asserts every figure matches the app.
- [ ] "explain my TSLA position" in chat returns the same grounded figures as the button.
- [ ] The server supplies the figures; with no price, P&L and share show "n/a" and the outcome is `abstained`; a stale price carries the stale marker.
- [ ] A loading indicator shows, bounded by the 30 s timeout; an unavailable assistant shows "assistant unavailable" and the button works again; the text gives no guarantee or personalised advice and never says a trade was executed.
- [ ] At most one in-flight request per ticker.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-7.1 | Each position row MUST show an Explain button that is focusable and activatable with Enter and Space. | PRD FR-39, NFR-8; S7-US19/1 |
| FR-7.2 | Activating Explain for a ticker MUST request an explanation of that position and display the returned text on screen. | PRD FR-39; S7-US19/1 |
| FR-7.3 | The server MUST compute qty, average cost, price, unrealized P&L (amount and percent), share of portfolio and the data-mode label from app data and supply them to the assistant. Figures shown MUST come from the server's values, never from model-generated numbers. | PRD FR-40, AB-1; S7-US19/4 |
| FR-7.4 | For 10 AAPL at average cost $100.00, price $110.00 and total value $2,100.00, the explanation MUST state qty 10, avg cost $100.00, price $110.00, unrealized P&L +$100.00 (+10.00%), share of portfolio 52.38% and the data-mode label. | PRD FR-40; S7-US19/2 |
| FR-7.5 | Share of portfolio MUST be position value ÷ total portfolio value (cash plus position values), shown to two decimals. | A1; S7-US19/2 |
| FR-7.6 | A mock-LLM test MUST assert that every figure in the explanation equals the figure the app shows for that position. | PRD AB-1, FR-52; Constitution VII; S7-US19/2 |
| FR-7.7 | The chat request "explain my TSLA position" MUST return the same grounded figures as the Explain button for TSLA, through the same server path. | PRD FR-39, FR-40; S7-US19/3 |
| FR-7.8 | When the ticker has no price, the explanation MUST show unrealized P&L and share of portfolio as "n/a" (never 0) and the request outcome MUST be `abstained`. | PRD FR-23, AB-3; Constitution III; S7-US19/4 |
| FR-7.9 | When the price is stale, the explanation MUST carry the stale marker next to the price. | PRD FR-7, NFR-7; Constitution III; S7-US19/4 |
| FR-7.10 | While an explain request is pending, the UI MUST show a loading indicator, and the request MUST end no later than the 30 s LLM timeout. | PRD NFR-1, FR-36; S7-US19/5 |
| FR-7.11 | When the assistant is unavailable (no key, LLM error or 30 s timeout), the UI MUST show "assistant unavailable" and the Explain button MUST be usable again. | PRD FR-36; Constitution II; S7-US19/5 |
| FR-7.12 | Explanation text MUST NOT contain a guarantee or personalised advice, and MUST NOT state or imply that a trade was executed. | PRD AB-2, AB-4; Constitution I, III; S7-US19/5 |
| FR-7.13 | The system MUST allow at most one in-flight explain request per ticker; a repeat request for that ticker while one is in flight MUST NOT start a second request. | S7-US19/6; A3 |
| FR-7.14 | An explain request MUST NOT change cash, positions, trades or proposals. | Constitution I; A2 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-7.1 | The Explain button MUST show a visible focus state, and the loading, stale and "n/a" states MUST be conveyed by text, not colour alone. | PRD NFR-8; Constitution III; S7-US19/1, /4 |
| NFR-7.2 | An explain failure (no key, error, timeout) MUST NOT affect price, watchlist, trade or portfolio operations, and the app MUST stay up. | PRD NFR-2, FR-36; Constitution II; S7-US19/5 |
| NFR-7.3 | Money figures in the explanation MUST be computed with integer cents or Decimal and rounded half-up to the cent. | PRD NFR-3; Constitution IV; S7-US19/2 |
| NFR-7.4 | The explain tests MUST run with `LLM_MOCK=true`, with no real LLM or market-data key and no network call. | PRD FR-52, FR-53; Constitution VII |
| NFR-7.5 | The wait for a response MUST be bounded, with no numeric latency target beyond the 30 s timeout. | PRD NFR-1, FR-36; S7-US19/5 |

### US-20 — Honest answer when asked about something not held

*Epic: EP-4. As a learner, I want an honest answer when I ask about something I do not hold, so that I am not misled by invented numbers.* About 1 h. Covers FR-41.

**Acceptance criteria**
- [ ] Asking about an unheld ticker says no position is held, shows no qty, cost or P&L, creates no proposal and changes no state.
- [ ] An unknown ticker or one not matching the format ("ZZZZZZ") is answered with "cannot ground that ticker"; holding no positions at all gives the same behaviour.
- [ ] A watchlist ticker not held may state only the current price from app data.
- [ ] The server enforces the abstain from app data even if the model returns an explain intent for an unheld ticker.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-7.15 | When asked about a ticker that is not held, the reply MUST say that no position is held. | PRD FR-41; S7-US20/1 |
| FR-7.16 | The reply for an unheld ticker MUST NOT show qty, cost or P&L. | PRD FR-41, AB-3; S7-US20/1 |
| FR-7.17 | An unheld-ticker request MUST create no proposal and MUST change no state. | Constitution I; S7-US20/1; A2 |
| FR-7.18 | A ticker that is unknown or does not match the ticker format (for example "ZZZZZZ") MUST be answered with "cannot ground that ticker". | PRD AB-3; S7-US20/2; A4 |
| FR-7.19 | When the portfolio holds no positions at all, an explain request for any ticker MUST get the same abstain behaviour as the unheld or unknown cases above. | PRD FR-41; S7-US20/2 |
| FR-7.20 | For a watchlist ticker that is not held, the reply MAY state the current price from app data and MUST state nothing else about holdings. | S7-US20/3 |
| FR-7.21 | The server MUST decide the abstain from app data. If the model returns an explain intent for an unheld or unknown ticker, the server MUST still return the abstain reply and no position figures. | PRD FR-38, AB-3; Constitution V; S7-US20/4 |
| FR-7.22 | Each unheld or unknown-ticker explain request MUST be recorded with outcome `abstained`. | PRD FR-42; S7-US20/1, /2 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-7.6 | The abstain reply MUST contain only text derived from app data. No invented figures, no model-supplied numbers. | PRD AB-1, AB-3, R-1; Constitution III; S7-US20/1 |
| NFR-7.7 | The ticker in a request, from the button or from model output, MUST be validated server-side as untrusted input. | PRD NFR-5, FR-38; Constitution V; S7-US20/2, /4 |
| NFR-7.8 | The abstain tests MUST run with `LLM_MOCK=true`, including a mock reply with an explain intent for an unheld ticker. | PRD FR-52; Constitution VII; S7-US20/4 |

### US-21 — Local explain log

*Epic: EP-4. As a builder, I want every explain request logged locally, so that the reliance trend is measurable without sending any data off the machine.* About 2 h. Covers FR-42.

**Acceptance criteria**
- [ ] Each request writes one row: id, UTC timestamp, ticker, trigger (`button`, `chat` or `chat_unclassified`), mode, outcome (`answered`, `abstained` or `unavailable`).
- [ ] Button on a held row gives `button`/`answered`; a chat explain request gives `chat`/`answered`; an unheld or unknown ticker gives `abstained`; a button press with the assistant down gives `button`/`unavailable` with the ticker set.
- [ ] With the assistant down, every chat message gives `chat_unclassified`, ticker null, `unavailable`; with it up, a non-explain message adds no row.
- [ ] A 30 s timeout counts as `unavailable`; a malformed reply is `unavailable` (assumption); rows survive a restart.
- [ ] Nothing leaves the machine and the log holds no secret and no message text; a failed log write never hides the explanation.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-7.23 | Each explain request MUST write exactly one row to a local SQLite explain log with: id, UTC timestamp, ticker, trigger (`button`, `chat` or `chat_unclassified`), mode and outcome (`answered`, `abstained` or `unavailable`). | PRD FR-42; S7-US21/1 |
| FR-7.24 | The `mode` column MUST hold the backend's actual data mode at request time (`simulator` or `real`). | PRD FR-3, FR-42; A5 |
| FR-7.25 | A button press on a held position MUST log trigger `button`, outcome `answered`, with the ticker. | PRD FR-42; S7-US21/2 |
| FR-7.26 | A chat explain request answered by the assistant MUST log trigger `chat`, outcome `answered`, with the ticker. | PRD FR-42; S7-US21/2 |
| FR-7.27 | An explain request for an unheld or unknown ticker MUST log outcome `abstained`. | PRD FR-42; S7-US21/2 |
| FR-7.28 | A button press while the assistant is unavailable MUST log trigger `button`, outcome `unavailable`, with the ticker set. | PRD FR-42; S7-US21/2 |
| FR-7.29 | While the assistant is unavailable, every chat message MUST log one row with trigger `chat_unclassified`, ticker null and outcome `unavailable`. | PRD FR-42, R-5; Constitution VII; S7-US21/3 |
| FR-7.30 | While the assistant is available, a chat message that is not an explain request MUST add no log row. | PRD FR-42; S7-US21/3 |
| FR-7.31 | A 30 s LLM timeout MUST be logged as outcome `unavailable`. | PRD FR-36, FR-42; S7-US21/4 |
| FR-7.32 | A malformed assistant reply MUST be logged as outcome `unavailable`. | S7-US21/4 (plan assumption, unconfirmed) |
| FR-7.33 | Explain log rows MUST persist across an app restart. | PRD FR-42, NFR-3; Constitution V; S7-US21/4 |
| FR-7.34 | The explain log MUST NOT contain any secret or any chat message text. | PRD NFR-10, FR-49; Constitution VI; S7-US21/5 |
| FR-7.35 | Explain log data MUST stay in local SQLite, with no outbound transmission of log data and no remote telemetry. | PRD FR-42, NFR-6; Constitution VI; S7-US21/5 |
| FR-7.36 | If writing the log row fails, the explanation MUST still be returned to the user, and the failure MUST be recorded in the server log with no secrets and no message text. | S7-US21/5; A6 |
| FR-7.37 | Explain log rows MUST NOT be updated or deleted by the app after they are written. | PRD R-5, R-6; A7 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-7.9 | Logging, including unavailable outcomes, MUST work with no `OPENROUTER_API_KEY` and with the assistant failing. | PRD NFR-2, FR-36; Constitution II, VII; S7-US21/3 |
| NFR-7.10 | Timestamps MUST be stored in UTC. | S7-US21/1 |
| NFR-7.11 | Logging code MUST be reviewed for secret leakage. | PRD NFR-10; Constitution Development Workflow |
| NFR-7.12 | Log tests MUST run with `LLM_MOCK=true` (including the failure mode) and no network. | PRD FR-52; Constitution VII |

### US-22 — Trend readout

*Epic: EP-4. As a builder, I want daily explain counts shown alongside trades, active days and the AI-proposal confirm rate, so that I can read the confidence trend correctly.* About 1.5 h (first to slip). Covers FR-43.

**Acceptance criteria**
- [ ] A read-only `GET /api/explain/trend` returns one entry per day with explain counts split by outcome, trade count and an active-day flag (day boundary UTC, assumption).
- [ ] Confirm rate = confirmed ÷ proposed (4 proposals, 3 confirmed gives 0.75; `null` when none proposed); `pending` and `expired` count as proposed, manual trades never count.
- [ ] Unavailable requests are counted separately so an outage-driven drop is visible; an empty log returns 200 with an empty list.
- [ ] Numbers match direct SQLite queries; it works with no key and with the assistant failing; invalid date parameters return 400.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-7.38 | `GET /api/explain/trend` MUST exist, be read-only, and change no state. | PRD FR-43; S7-US22/1 |
| FR-7.39 | The response MUST return one entry per day containing explain counts split by outcome (`answered`, `abstained`, `unavailable`), the trade count and an active-day flag. | PRD FR-43, G-1 guard; S7-US22/1 |
| FR-7.40 | The day boundary MUST be UTC. | S7-US22/1 (plan assumption) |
| FR-7.41 | The trade count MUST include both `manual` and `ai_confirmed` trades. | PRD G-1 guard, FR-14; A8 |
| FR-7.42 | A day MUST appear in the response only if it has at least one explain row or trade. | A10 |
| FR-7.43 | The response MUST include the AI-proposal confirm rate = confirmed proposals ÷ proposed proposals (4 proposed, 3 confirmed gives 0.75). | PRD FR-43; S7-US22/2; A9 |
| FR-7.44 | The confirm rate MUST be `null` when no proposal was made. | S7-US22/2 |
| FR-7.45 | Proposals in status `pending` and `expired` MUST count as proposed, so only `confirmed` is the numerator. | PRD FR-37, FR-34a; S7-US22/2 |
| FR-7.46 | Manual trades MUST NOT count towards the confirm rate. | PRD FR-14, R-4; S7-US22/2 |
| FR-7.47 | `unavailable` requests MUST be counted separately from `answered` and `abstained`, so an outage-driven drop is visible. | PRD G-1 guard, R-5; S7-US22/3 |
| FR-7.48 | With an empty explain log, the endpoint MUST return 200 with an empty list. | S7-US22/3 |
| FR-7.49 | Counts and the confirm rate MUST equal the result of direct SQLite queries over the same data. | PRD NFR-3; S7-US22/4 |
| FR-7.50 | The endpoint MUST work with no API key and while the assistant is failing. | PRD NFR-2, FR-36; Constitution II; S7-US22/4 |
| FR-7.51 | An invalid date parameter MUST return HTTP 400 with `{"error": "..."}` and change no state. | Constitution V; S7-US22/4 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-7.13 | The trend response MUST contain no secrets and no chat message text. | PRD NFR-10, NFR-6; Constitution VI |
| NFR-7.14 | The trend MUST be served only from local SQLite data, with no outbound call. | PRD NFR-6; Constitution VI |
| NFR-7.15 | Date parameters MUST be validated server-side as untrusted input. | PRD NFR-5; Constitution V; S7-US22/4 |
| NFR-7.16 | The trend response MUST NOT apply any numeric threshold or target to judge the trend. | PRD §2 G-1 (qualitative in v1) |
| NFR-7.17 | Trend tests MUST seed data directly and run with no real LLM or market-data key. | PRD FR-52, FR-53; Constitution VII |

---

## Sprint 8 — Hardening and v1 polish (Days 17.5–20) [NOT STARTED]

**Goal:** the safety guarantees are proven by one automated suite, the core flows are keyboard and contrast clean, and a newcomer can go from clone to working UI with one command.

**Dependencies:** Sprint 4, Sprint 6, Sprint 7
**Touches:** `tests/e2e/**`, `frontend/src/components/watchlist/Sparkline.tsx`, `README.md`, `docs/accessibility.md`
**Spec:** not written yet

### US-6 — Sparklines (P1)

*Epic: EP-1. As a learner, I want a small sparkline next to each watchlist ticker, so that I can see short-term trend at a glance.* About 1.5 h. Covers FR-11.

**Acceptance criteria**
- [ ] With at least 2 events since page load a row shows a sparkline that extends with each new price; fewer than 2 points shows an empty placeholder.
- [ ] No price shows no line and "no price"; while stale or disconnected the last points stay with the stale marker and none are invented.
- [ ] A refresh restarts sparklines empty (nothing persisted); the buffer is capped (assumption: last 120 points); a flat series draws a flat line.
- [ ] The arrow or sign and change figure stay beside it, so trend is not signalled by colour alone.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-8.1 | Each watchlist row MUST show a sparkline built only from the price events received since page load. With at least 2 points it MUST extend as each new price arrives. | PRD FR-11, S8-1/1 |
| FR-8.2 | A row with fewer than 2 points MUST show an empty placeholder instead of a line. | PRD FR-11, S8-1/1 |
| FR-8.3 | A ticker with no price MUST show no line and the text "no price", never 0. | PRD FR-7, Constitution III, S8-1/2 |
| FR-8.4 | While a price is stale or the stream is disconnected, the sparkline MUST keep its last points, the row MUST show the stale marker, and no points MUST be added or invented. | PRD FR-7, FR-10, NFR-7, S8-1/2 |
| FR-8.5 | After a page refresh every sparkline MUST start empty, and no sparkline data MUST be persisted. | PRD FR-11, S8-1/3 |
| FR-8.6 | The per-ticker buffer MUST hold at most 120 points and drop the oldest first. | A1, S8-1/3 |
| FR-8.7 | A series of identical prices MUST draw a flat line, not an empty placeholder or an error. | S8-1/3 |
| FR-8.8 | The direction arrow or sign and the change figure MUST stay visible beside the sparkline, so trend is never signalled by colour alone. | PRD FR-9, NFR-8, S8-1/4 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-8.1 | Sparkline data MUST be held client-side only, with no new endpoint and no storage write. | PRD FR-11, S8-1/3 |
| NFR-8.2 | A sparkline MUST NOT present stale or missing data as live. | PRD NFR-7, Constitution III |
| NFR-8.3 | The sparkline MUST NOT be the only carrier of trend or direction. | PRD NFR-8, S8-1/4 |

### US-28 — Deterministic mock LLM and the cross-cutting automated suite

*Epic: EP-6. As a demo operator, I want a deterministic mock LLM and one automated suite proving the safety guarantees with no real key, so that releases are repeatable and the guarantees are verified, not claimed.* About 3 h. Covers FR-52, FR-53, goals G-2, G-3.

**Acceptance criteria**
- [ ] With `LLM_MOCK=true` and no network the four scenarios give identical replies over 3 runs with no outbound call.
- [ ] A mock proposal changes no cash, position or trade; Confirm creates exactly one `ai_confirmed` trade; Reject leaves state unchanged; the chat message "yes" creates no trade.
- [ ] Mock failure mode returns 503 `{"error": "assistant unavailable"}`, never 500; with no key, a forced LLM error and a forced timeout, price reads, watchlist, buy, sell and portfolio reads all succeed and health stays 200.
- [ ] All 10 rows of the proposal transition table, the stale-price block (proposal stays pending, then Confirm succeeds once prices are fresh), 5-minute expiry (checked before stale), the double-confirm race (one trade, cash debited once) and the two-buys-exceed-cash race each match exactly.
- [ ] A scripted sequence of at least 20 mixed buys and sells with fractional quantities reconciles to the cent against an independently computed total.
- [ ] One documented command runs the whole suite on a clean checkout with no keys and exits non-zero if any G-2 or G-3 test fails; wiring it into a CI system waits until the user names one.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-8.9 | With LLM_MOCK=true, the four scenarios (proposal, explain, invalid proposal, failure) MUST give byte-identical replies across 3 consecutive runs. | PRD FR-52, S8-2/1 |
| FR-8.10 | The mock MUST make no outbound network call, and a test MUST prove this with the network unavailable. | PRD FR-52, Constitution VII, S8-2/1 |
| FR-8.11 | A mock proposal MUST change no cash, position or trade record. | PRD FR-30, FR-53, Constitution I, S8-2/2 |
| FR-8.12 | Confirming a mock proposal MUST create exactly one trade with origin = ai_confirmed. | PRD FR-32, FR-14, Constitution I, S8-2/2 |
| FR-8.13 | Rejecting a mock proposal MUST leave cash, positions and trades unchanged. | PRD FR-32, S8-2/2 |
| FR-8.14 | Sending the chat message "yes" MUST create no trade. | PRD FR-30, Constitution I, S8-2/2 |
| FR-8.15 | In mock failure mode, POST /api/chat MUST return 503 {"error": "assistant unavailable"}, never 500. | PRD FR-36, Constitution II, S8-2/3 |
| FR-8.16 | With no key, with a forced LLM error and with a forced LLM timeout, price reads, watchlist operations, buy, sell and portfolio reads MUST all succeed, and /api/health MUST return 200. | PRD FR-36, FR-50, FR-53, G-3, Constitution II, S8-2/3 |
| FR-8.17 | The suite MUST assert each of the 10 rows of the FR-34a transition table with its exact status code and resulting state. | PRD FR-34a, FR-53, S8-2/4 |
| FR-8.18 | The suite MUST show that a Confirm on stale or missing prices returns 400 "price is stale" and leaves the proposal pending. After prices are fresh, Confirm MUST succeed and create exactly one trade. | PRD FR-7, FR-34a, S8-2/4 |
| FR-8.19 | The suite MUST show that a Confirm past 5 minutes returns 409 and sets state expired, and that expiry is checked before the stale-price check. | PRD FR-34, FR-34a, A3, S8-2/4 |
| FR-8.20 | The suite MUST show that concurrent double-confirm of one proposal yields exactly one trade and a single cash debit. | PRD FR-32, FR-53, Constitution I, V, S8-2/4 |
| FR-8.21 | The suite MUST show that two simultaneous buys which together exceed cash yield exactly one success. | PRD FR-20, Constitution V, S8-2/4 |
| FR-8.22 | The suite MUST run a scripted sequence of at least 20 mixed buys and sells with fractional quantities. Cash plus position values MUST equal an independently computed total to the cent. | PRD FR-22, NFR-3, Constitution IV, S8-2/5 |
| FR-8.23 | One documented command MUST run the whole suite on a clean checkout with no keys. It MUST exit non-zero if any G-2 or G-3 test fails. | PRD FR-53, G-2, G-3, Constitution VII, S8-2/6 |
| FR-8.24 | This sprint MUST NOT wire the suite into a CI system. The documented command is the interface for a later CI job. | A2, S8-2/6 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-8.4 | The suite MUST NOT require a real LLM key or a market-data key. | PRD FR-52, FR-53, Constitution VII |
| NFR-8.5 | The expiry and stale-price tests MUST be deterministic and MUST NOT wait on real elapsed time. | A3, Constitution VII |
| NFR-8.6 | The race tests MUST assert on persisted state (trade count, cash), not only on HTTP responses. | PRD NFR-2, FR-20, FR-32, Constitution V |
| NFR-8.7 | Money in the reconciliation test MUST be computed without binary floating point, in both the app and the independent calculation. | PRD NFR-3, R-10, Constitution IV |
| NFR-8.8 | A failing G-2 or G-3 test MUST block merge. | Constitution VII, PRD G-2, G-3 |

### US-31 — Keyboard and contrast pass on core flows (NEW)

*Epic: EP-6. As a learner who uses the keyboard or has low vision, I want the core flows operable without a mouse and readable at AA contrast, so that I can trade, confirm and use the assistant independently.* About 1.5 h. Covers NFR-8, FR-9, FR-10.

**Acceptance criteria**
- [ ] With only Tab, Shift+Tab, Enter, Space and Esc a user can buy, sell, add and remove a watchlist ticker, send a chat message, Confirm and Reject a proposal and press Explain; every control shows visible focus, tab order follows visual order, no keyboard trap.
- [ ] Confirm and Reject have accessible names naming ticker, side and quantity ("Confirm buy 5 AAPL"); Enter in the chat input never executes a pending proposal.
- [ ] Normal text is at least 4.5:1, large text and UI components at least 3:1 in the dark theme; failures are fixed or logged as defects.
- [ ] Price flash, stale marker, connection dot, proposal status and P&L sign each carry a text, arrow or sign cue; errors and new replies are exposed to assistive tech.
- [ ] A written checklist of flows, results and deferred defects is recorded.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-8.25 | Using only Tab, Shift+Tab, Enter, Space and Esc, a user MUST be able to buy and sell. | PRD NFR-8, S8-3/1 |
| FR-8.26 | The same keys MUST let a user add and remove a watchlist ticker. | PRD NFR-8, FR-12, S8-3/1 |
| FR-8.27 | The same keys MUST let a user send a chat message, Confirm a proposal and Reject a proposal. | PRD NFR-8, FR-30, S8-3/1 |
| FR-8.28 | The same keys MUST let a user press Explain on a position. | PRD NFR-8, FR-39, S8-3/1 |
| FR-8.29 | Every interactive control in these flows MUST show visible focus, tab order MUST follow visual order, and no control MUST trap keyboard focus. | PRD NFR-8, S8-3/1 |
| FR-8.30 | Confirm and Reject MUST have accessible names that include the ticker, side and quantity, for example "Confirm buy 5 AAPL". | S8-3/2, PRD NFR-8 |
| FR-8.31 | Pressing Enter in the chat input MUST send the message only. It MUST NOT confirm or execute any pending proposal. | PRD FR-30, Constitution I, S8-3/2 |
| FR-8.32 | Price flash, the stale marker, the connection dot, proposal status and P&L sign MUST each carry a text, arrow or sign cue in addition to colour. | PRD FR-9, FR-10, FR-7, NFR-8, Constitution III, S8-3/4 |
| FR-8.33 | Error messages and new assistant replies MUST be exposed to assistive technology when they appear. | PRD NFR-8, S8-3/4 |
| FR-8.34 | Any contrast failure found MUST be fixed or recorded as a defect with its flow and the reason it was deferred. | S8-3/3, S8-3/5 |
| FR-8.35 | A written checklist MUST record each core flow, its keyboard result and any deferred defects. | S8-3/5, A4 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-8.9 | In the dark theme, normal text MUST have contrast of at least 4.5:1, and large text and UI components at least 3:1. | PRD NFR-8 (AA), S8-3/3 |
| NFR-8.10 | Colour MUST NOT be the only signal for direction, status or connection state. | PRD NFR-8, FR-9, Constitution III |
| NFR-8.11 | The core flows (trade, confirm/reject, chat, explain) MUST be keyboard-operable. | PRD NFR-8, Constitution Additional Constraints |
| NFR-8.12 | This pass MUST add no new product behaviour. Confirm remains the only control that executes an AI proposal. | Constitution I, PRD FR-30 |

### US-32 — v1 release readiness: secrets in logs, persistence check, README quick-start (NEW)

*Epic: EP-5. As a builder, I want verified secret-safe logging, a verified stop and start data check and a README that takes a reader from clone to working UI in one command, so that v1 is safe to share and easy to start.* About 1.5 h. Covers FR-49, NFR-10, FR-24, FR-25, FR-45, goal G-4.

**Acceptance criteria**
- [ ] With sentinel keys, a chat call, a forced LLM error and a forced provider error leave the sentinels out of container logs, API responses, the SQLite file and the UI; `.env.example` has no real values and `.env` is gitignored.
- [ ] After a stop and start with changed cash, two open positions, an edited watchlist, chat messages and a pending proposal, all are identical; simulator prices are within one step and "Change since start" reads 0.00%; deleting the DB reseeds; a missing or unwritable mount fails clearly.
- [ ] The README quick-start gives one command from clone to `http://127.0.0.1:8000` with no keys, and states how to stop, where data lives, that keys are optional, what `LLM_MOCK` does, that prices are simulated unless `MASSIVE_API_KEY` is set, that access is loopback only with no auth, and the "not financial advice" note.
- [ ] Following the README verbatim in a fresh directory works with no undocumented step.

**Functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| FR-8.36 | With sentinel values set as keys, none of them MUST appear in container logs after a chat call, a forced LLM error or a forced provider error. | PRD FR-49, NFR-10, Constitution VI, S8-4/1 |
| FR-8.37 | After the same scenarios, none of the sentinel values MUST appear in any API response, in the SQLite file, or in the rendered UI. | PRD FR-49, NFR-10, Constitution VI, S8-4/1 |
| FR-8.38 | .env.example MUST contain no real key values, and .env MUST be listed in .gitignore. | PRD FR-45, FR-49, Constitution VI, S8-4/1 |
| FR-8.39 | After a stop and start (inside the 5-minute proposal window) with changed cash, two open positions, an edited watchlist, chat messages and a pending proposal, cash, positions with their average costs, the watchlist, the chat history and the proposal and its status MUST be identical to before. | PRD FR-13, FR-24, FR-37, S8-4/2 |
| FR-8.40 | After restart, each simulator price MUST be within one simulator step of its pre-stop value, and "Change since start" MUST read 0.00%. | PRD FR-25, FR-8, S8-4/2 |
| FR-8.41 | Deleting the DB file and starting MUST reseed $10,000.00 and the 10 default tickers. | PRD FR-24, FR-1, S8-4/2 |
| FR-8.42 | With the mount missing, unwritable or corrupt, the app MUST fail with a clear error and MUST NOT run silently in memory. | PRD FR-46, Constitution V, S8-4/2 |
| FR-8.43 | The README MUST give one command from clone to the working UI at http://127.0.0.1:8000 with no keys. | PRD G-4, FR-47, FR-48, S8-4/3 |
| FR-8.44 | The README MUST state how to stop the app and where data lives (db/trade-digital-assistant.db). | PRD FR-46, FR-47, S8-4/3 |
| FR-8.45 | The README MUST state that all keys are optional and what LLM_MOCK does. | PRD FR-45, FR-52, S8-4/3 |
| FR-8.46 | The README MUST state that prices are simulated unless MASSIVE_API_KEY is set. | PRD FR-3, FR-8, Constitution III, S8-4/3 |
| FR-8.47 | The README MUST state that access is loopback only with no authentication. | PRD FR-48, NFR-5, Constitution VI, S8-4/3 |
| FR-8.48 | The README MUST include the "not financial advice" note. | PRD FR-51, Constitution III, S8-4/3 |
| FR-8.49 | Following the README verbatim in a fresh directory MUST reach a working UI with no undocumented step, and the result MUST be recorded. | PRD G-4, S8-4/4 |

**Non-functional requirements** (from `technical-product-manager`)

| ID | Requirement | Source |
|---|---|---|
| NFR-8.13 | Logs MUST stay free of secrets in every checked path, including error paths. | PRD NFR-10, FR-49, Constitution VI |
| NFR-8.14 | No data loss MUST occur across a stop and start. | PRD NFR-3, FR-24, Constitution V |
| NFR-8.15 | The startup path MUST NOT require any key. | PRD FR-45, Constitution II |
| NFR-8.16 | Clone-to-UI MUST be one command, with no time target. | PRD G-4 |
| NFR-8.17 | The README MUST NOT contain a real key, and its documented access MUST stay 127.0.0.1 only. | Constitution VI, PRD FR-48 |

---

## Summary Table

| Sprint | Days | Depends on | Focus | Key Output | Status |
|--------|------|-----------|-------|------------|--------|
| 1 | 1–2.5 | none | Skeleton, persistence, packaging (EP-5) | Docker image, seeded SQLite, health, money ADR | Not Started |
| 2 | 2.5–5 | 1 | Simulated prices, stream, watchlist (EP-1) | Live simulated watchlist with honest labels | Not Started |
| 3 | 5–7.5 | 2 | Trading and portfolio (EP-2) | Buy/sell, positions, P&L, persistence | Not Started |
| 4 | 7.5–10 | 3 | Real data and stale prices (EP-1) | `MASSIVE_API_KEY` mode, stale block | Not Started |
| 5 | 10–12.5 | 3 | Assistant backend (EP-3) | Chat, proposals, confirm/reject, mock LLM | Not Started |
| 6 | 12.5–15 | 5 | Chat screen and proposal cards (EP-3, EP-6) | Chat UI, cards, disclaimer | Not Started |
| 7 | 15–17.5 | 5 | Explain and explain log (EP-4) | Explain, log, trend readout | Not Started |
| 8 | 17.5–20 | 4, 6, 7 | Hardening (EP-1, EP-5, EP-6) | Safety suite, a11y pass, README | Not Started |

## Constitution

How each principle in `planning/constitution.md` v1.0.0 shapes the plan:

- **I Explicit consent for AI changes:** Sprint 5 (proposals, confirm only through the endpoint, `origin`), Sprint 6 (only the Confirm button calls it), Sprint 8 (G-2 suite).
- **II Core features survive failure:** Sprint 1 (optional keys, health), Sprint 5 (503, core ops with LLM down), Sprint 8 (G-3 suite).
- **III Honest data display:** Sprint 2 (label, stale marker), Sprint 4 (real-mode label, stale block), Sprint 6 (disclaimer).
- **IV Money integrity:** Sprint 1 (ADR, no float), Sprint 3 (rounding, reconciliation test), Sprint 8 (reconciliation in the suite).
- **V Atomic, idempotent trades:** Sprint 3 (atomic, race-safe), Sprint 5 (idempotent confirm, untrusted LLM output), Sprint 1 (fail loudly on a bad DB).
- **VI Local-only, secret-safe:** Sprint 1 (loopback, secrets), Sprint 7 (explain log stays local), Sprint 8 (secrets-in-logs check).
- **VII Testable by design:** Sprint 5 (mock LLM), Sprint 8 (the single-command suite); each sprint carries its own tests.

## Open items from story drafting

Carried into the specs; none blocks the plan.

- **Sprint 1:** seed checked at DB level only (the screens come later); "empty DB" = no schema or seed marker; behaviour for invalid env values; optional Docker HEALTHCHECK; ADR folder; Linux bind-mount user.
- **Sprint 2:** cash shown in Sprint 1 or 2; default ticker seed prices; baseline for tickers added later; silent-stream threshold (suggested 5 s).
- **Sprint 3:** trading a priced-but-unwatched ticker (Q-13); price precision; tiny trades rounding to $0.00; total with a missing price; JSON-string quantity; average-cost precision; status codes.
- **Sprint 4:** batch call needed for the free tier; whitespace key; partial poll failure; mode change on restart; previous-close baseline (Q-11).
- **Sprints 5–7:** mock trigger convention; `LLM_MOCK` precedence; user message stored on 503; reply contract between backend and UI; countdown on cards; trend surface (Q-6), timezone, "active day".
- **Sprint 8:** CI system (constitution TODO); sparkline cap of 120.

## Deferred to v2

| Feature | Rationale |
|---------|-----------|
| Heatmap, P&L-over-time chart, `portfolio_snapshots`, large detail chart | Not in the user's v1 scope (PRD §9) |
| Realized P&L and closed-trade history | Out of v1 scope (PRD §9) |
| AI auto-execution, real money, limit and stop orders, shorting, margin, fees | Out of scope (PRD §9) |
| Auth and multi-user, cloud deploy, docker-compose wrapper, Windows scripts | Out of scope (PRD §9) |
| Formal AI-behaviour evaluation with a held-out set | Replaced by mock-LLM tests in v1 (PRD NFR-9) |
| Wiring the suite into a CI system | Waits for a CI choice (constitution TODO) |
