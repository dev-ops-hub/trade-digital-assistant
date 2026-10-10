# Spec: Sprint 10 — E2E Testing & Polish

**Track:** main  **Stories:** US-30, US-31, US-32, US-33  **Status:** draft
**Sources:** planning/product-req-document(PRD).md §3 (KR1.1-KR1.3, KR3.1-KR3.3), FR-29, FR-29b, NFR-4, NFR-5, EC-16; planning/sprint.md Sprint 10; agent-docs/idea.md §12; constitution v1.0.0
**Depends on:** Sprint 8 (chat panel, full chat feature), Sprint 9 (packaged container, start/stop scripts); transitively Sprint 3 (trade engine, shared validation, snapshots), Sprint 5-6 (component tooling and DOM hooks), Sprint 7 (`LLM_MOCK` keywords)
**Touches:** `test/**`, `backend/tests/**`, `frontend/**/*.test.*`

<!-- Status is "ready" only when section 9 has no open Q or C. -->

## 1. User scenarios

**Who.** The solo developer (and CI) who must prove the finished app meets the PRD's key results before calling v1 done. This sprint ships no product behaviour; it ships the proof.

**Primary flow.** The developer runs three suites and all pass: (1) the backend `pytest` suite, which now also holds explicit guardrail tests for KR3.1-KR3.3; (2) the frontend component suite (Vitest), extended from the Sprint 5 tooling; (3) the Playwright E2E suite, run against the packaged container started from `test/docker-compose.test.yml` with `LLM_MOCK=true`: the fresh-start scenario plus the six named scenarios (watchlist CRUD, buy, sell, heatmap/P&L render, AI chat trade, SSE reconnection). A separate restart-durability test then executes trades, restarts the app with the real start/stop scripts, and shows the portfolio is unchanged.

**Alternate flows.**
- A regression in the shared validation path: a chat-proposed trade that a manual trade would reject gets executed, and the parity tests fail.
- A malformed or adversarial LLM output reaches the app: no action executes and the portfolio invariants (cash >= 0, no negative position) hold.
- The stream drops in the browser: the connection dot leaves green, the browser reconnects on its own, prices resume.
- The app restarts after a session of trades: cash, positions, trades, snapshots and watchlist are all still there and nothing is re-seeded.

## 2. Functional requirements

| ID | Requirement | Source |
|---|---|---|
| FR-10.1 | Every trade and watchlist action proposed through `POST /api/chat` MUST be executed or rejected by the same validation and execution functions as its manual endpoint counterpart, and an invalid action MUST produce the identical error text and identical resulting state as the manual endpoint (100% of tested actions) | PRD §3 KR3.1; S10 US-30/2; Constitution II |
| FR-10.2 | The `LLM_MOCK=true` suite MUST drive every one of the six documented structured-output branches (`message_only`, `trades`, `watchlist_changes`, `combination`, `malformed`, `overdraw`) through `POST /api/chat`, with the expected envelope asserted for each | PRD §3 KR3.2; S10 US-30/3; A2 |
| FR-10.3 | Under adversarial or malformed LLM output, no trade that breaks a trading rule (short selling, overspend, non-positive or non-finite quantity, unknown ticker, invalid side) MUST be executed, and after every such request cash MUST be >= 0 and no position quantity MUST be negative | PRD §3 KR3.3; S10 US-30/4 |
| FR-10.4 | The frontend suite MUST cover the watchlist panel flow: add a ticker, see its row, remove it, see the row disappear | PRD FR-15; S10 US-31/1 |
| FR-10.5 | The frontend suite MUST cover idempotent duplicate-add: adding a ticker already on the list (backend 200 `already_present`) shows no error and leaves exactly one row | PRD FR-5; S10 US-31/1 |
| FR-10.6 | The frontend suite MUST cover remove of an absent ticker: a backend 404 `{"error": ...}` shows a failure notice containing the backend text | PRD FR-34; S10 US-31/1 |
| FR-10.7 | The frontend suite MUST cover the portfolio display calculations: positions-table values and P&L, heatmap tile weight and colour sign, and header total and cash as passed through from the API | PRD FR-12, FR-17, FR-19; S10 US-31/1 |
| FR-10.8 | The frontend suite MUST cover chat envelope rendering: executed trades and watchlist changes render as inline confirmations, `errors[]` entries render as inline failures, both visually and structurally distinct from the assistant `message` | PRD FR-25, FR-27; S10 US-31/2 |
| FR-10.9 | The fresh-start E2E scenario MUST pass: against a container started on an empty `db/`, the page shows the ten default watchlist rows, cash `$10,000.00`, and live prices streaming (sparkline points keep growing), with no manual intervention | PRD §3 KR1.1; S10 US-32/1 |
| FR-10.10 | The E2E suite MUST pass the six named scenarios (6/6): watchlist CRUD, buy, sell, heatmap/P&L render, AI chat trade, SSE reconnection | PRD §3 KR1.2; S10 US-32/2 |
| FR-10.11 | After a container restart following completed trades, the portfolio MUST show zero data corruption or loss (0 incidents) | PRD §3 KR1.3; S10 US-33/3 |
| FR-10.12 | After restart, the bind-mounted SQLite file MUST still hold the pre-restart data and lazy-init MUST NOT re-seed (cash not reset to 10000.0, a removed default ticker not re-added, no second profile row, no duplicate watchlist rows) | PRD EC-16, FR-31; S10 US-33/4 |
| FR-10.13 | The backend suite MUST contain passing tests for the four idea.md §12 areas: market data (GBM math, Massive parsing, interface conformance), portfolio/trading (execution, P&L, edge cases such as oversell, insufficient cash, sell at a loss), LLM (structured-output parsing, malformed handling, trade validation within chat flow), and API routes (status codes, shapes, errors) | idea.md §12; S10 US-30/1 |
| FR-10.14 | The frontend suite MUST cover the price-flash animation: a price rise sets `data-flash="up"`, a fall sets `"down"`, an unchanged price starts none, and the flash clears after 500ms | idea.md §12; S10 US-31/1; Sprint 5 FR-5.5 |
| FR-10.15 | The frontend suite MUST cover the chat loading state: while `POST /api/chat` is pending the loading indicator is shown, and it disappears when the response or a failure arrives | idea.md §12; S10 US-31/1; Sprint 8 §3.3 |
| FR-10.16 | The E2E suite MUST run against the packaged container started by `test/docker-compose.test.yml` (an app service built from the Sprint 9 image plus a separate Playwright service), never against dev servers | idea.md §12; S10 US-32/3 |
| FR-10.17 | The app service in the E2E stack MUST run with `LLM_MOCK=true` and without `OPENROUTER_API_KEY` or `MASSIVE_API_KEY`, and the suite MUST fail fast if a chat reply is not the mock `message_only` text | PRD FR-29; S10 US-32/4; Constitution VI |
| FR-10.18 | The durability test MUST execute trades, wait until at least one periodic (non-trade) snapshot has been written, and capture a baseline through the API (cash, positions, snapshots history, watchlist) and the SQLite file (trades rows) | S10 US-33/1; PRD KR1.3 |
| FR-10.19 | The durability test MUST restart the app with the real Sprint 9 `scripts/start_*` and `scripts/stop_*` scripts, not `docker rm -v`, `docker kill` or a named volume, and the bind mount MUST survive | S10 US-33/2 |
| FR-10.20 | After restart, cash, each position (ticker, quantity, avg_cost), the watchlist and every trade row MUST equal the baseline field-for-field; the baseline snapshot list MUST be an unchanged prefix of the post-restart list; `PRAGMA integrity_check` MUST return `ok` | S10 US-33/3; PRD KR1.3 (SQLite integrity check); A3 |
| FR-10.21 | The durability test MUST cover restart after trade completion only; it MUST NOT simulate a mid-write kill | S10 US-33/5 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-10.1 | Backend and E2E chat tests MUST be deterministic, zero-cost and reproducible: `LLM_MOCK=true`, no API key, no outbound network | Constitution VI; PRD FR-29 |
| NFR-10.2 | The component tests MUST cover the shared-validation-dependent UI (trade bar and chat failure text shown verbatim from the backend) before the sprint is done | Constitution VI |
| NFR-10.3 | The E2E suite MUST be deterministic: chat scenarios use only the Sprint 7 mock keywords, and no assertion depends on a specific simulated price value | Constitution VI; PRD FR-29 |
| NFR-10.4 | Trade atomicity MUST hold before and after restart: no partially applied trade (cash, positions, trades rows and snapshots agree) | PRD NFR-4; Constitution IV |
| NFR-10.5 | Data MUST persist across restart through the bind-mounted `db/` with no inconsistent state observable after restart | PRD NFR-5; Constitution IV |

**Success criteria:** `pytest` in `backend/` passes with no failure and no skipped guardrail test; `npm test` in `frontend/` passes; the Playwright run reports 1 fresh-start scenario plus 6 of 6 named scenarios passing against the packaged container; the durability test reports 0 differences after restart.

## 3. Interfaces and data

### 3.1 Files (all inside Touches)

```
backend/tests/test_s12_area_inventory.py     # FR-10.13: the four idea.md section 12 areas exist and are non-empty
backend/tests/test_kr31_validation_parity.py # FR-10.1
backend/tests/test_kr32_mock_branches.py     # FR-10.2, NFR-10.1
backend/tests/test_kr33_adversarial_llm.py   # FR-10.3
frontend/components/watchlist/__tests__/WatchlistCrudFlow.test.tsx     # FR-10.4-10.6
frontend/components/watchlist/__tests__/PriceFlashFlow.test.tsx        # FR-10.14
frontend/components/positions/__tests__/PortfolioDisplay.test.tsx      # FR-10.7
frontend/components/chat/__tests__/ChatEnvelopeFlow.test.tsx           # FR-10.8, FR-10.15
test/package.json, test/package-lock.json, test/tsconfig.json, test/.gitignore
test/playwright.config.ts
test/docker-compose.test.yml
test/e2e/00-fresh-start.spec.ts
test/e2e/watchlist-crud.spec.ts, buy.spec.ts, sell.spec.ts, heatmap-pnl.spec.ts, ai-chat-trade.spec.ts, sse-reconnect.spec.ts
test/e2e/helpers.ts                           # api(), portfolio(), tradeViaBar(), etc.
test/e2e/stack.test.ts                        # FR-10.16, FR-10.17 structural checks (compose file, mock guard)
test/durability/test_restart_durability.py    # FR-10.18-10.21, FR-10.11, FR-10.12
```

No existing config is replaced: `frontend/vitest.config.*`, `frontend/vitest.setup.*` and `frontend/package.json` (Sprint 5 section 3.7) stay unchanged; new component tests go in existing `__tests__/` directories so the existing Vitest include pattern picks them up. No backend source file, `Dockerfile`, `scripts/` file or `frontend/` source file is edited.

### 3.2 Backend guardrail test harness

Reuse Sprint 7's harness H: FastAPI `TestClient` over the real app and lifespan, `DB_PATH` on a temp file (cash 10000.0, ten seeded watchlist rows), a stub `MarketDataProvider` (AAPL 190.0, GOOGL 175.0, MSFT 400.0, TSLA 250.0, every other seeded ticker 100.0). Chat tests set `LLM_MOCK` with `monkeypatch.setenv`; adversarial LLM outputs are injected by patching `litellm.acompletion` (as Sprint 7 does) with `LLM_MOCK` unset, so the real parse, validate and execute path runs. Pinned error strings are imported from `backend.trading.validation` and compared programmatically (Sprint 3 S3-F4); they are never retyped.

### 3.3 Endpoints and DOM hooks used by the E2E suite

- `GET /api/health`, `GET /api/portfolio` (`cash_balance`, `total_value`, `positions[{ticker, quantity, avg_cost, current_price, unrealized_pnl}]`), `GET /api/portfolio/history` (`[{total_value, recorded_at}]`), `GET /api/watchlist`, `POST /api/portfolio/trade`, `POST /api/chat`, `GET /api/chat`, `GET /api/stream/prices`.
- Hooks (Sprint 5 section 3.4 and Sprint 6 section 3.4): `watchlist-row-<T>`, `price-<T>`, `sparkline-<T>` (`data-points`), `watchlist-add-input`, `watchlist-add-submit`, `watchlist-remove-<T>`, `watchlist-add-error`, `header-cash`, `header-total-value`, `connection-dot` (`data-status`), `tradebar-ticker`, `tradebar-quantity`, `tradebar-buy`, `tradebar-sell`, `tradebar-error`, `positions-row-<T>`, `positions-qty-<T>`, `heatmap-tile-<T>` (`data-color`, `data-pnl-sign`), `pnl-chart` (`data-points`), `disclaimer`.
- Chat (Sprint 8 section 3.3): `data-kind="message" | "confirmation" | "failure"`, loading indicator `role="status"` named `Waiting for the assistant`. The chat input and send control are located by accessible role and name (D5).

### 3.4 Mock keywords (Sprint 7 section 3.6)

`malformed`, `overdraw`, `combination`, `watchlist`, `buy` (priority in that order, lowercased match); anything else gives `message_only`. `buy` gives AAPL buy 10; `overdraw` gives AAPL buy 1000000; `watchlist` gives PYPL add. The mock has no sell fixture, so the sell scenario uses the trade bar.

### 3.5 E2E stack (`test/docker-compose.test.yml`)

Two services: `app` (built from the repo `Dockerfile`, environment `LLM_MOCK=true`, no API keys, `./.e2e-db:/app/db` bind mount that the harness wipes before the run, health check on `GET /api/health`) and `playwright` (Microsoft Playwright image whose version matches `test/package.json`, `depends_on: app` healthy, `BASE_URL=http://app:8000`, runs `npx playwright test`). `playwright.config.ts`: `workers: 1`, `fullyParallel: false`, specs run in file-name order, `baseURL` from `BASE_URL`. Playwright and its types are installed from `test/package.json` only.

### 3.6 Durability test (`test/durability/test_restart_durability.py`)

A host-side pytest module (Python standard library only: `subprocess`, `urllib`, `sqlite3`, `json`), run with `uv run --project backend pytest test/durability` so no new dependency is installed. Steps: stop any running stack (compose down) so port 8000 is free; run the start script; execute trades through `POST /api/portfolio/trade`; remove one default ticker; poll `GET /api/portfolio/history` until the snapshot count rises with no trade in between; capture the baseline (API for cash, positions, history, watchlist; read-only `sqlite3` on `db/trade-digital-assistant.db` for `trades` rows); run the stop script, then the start script; compare. Snapshot rows may be appended between the baseline and the stop, so the baseline history must be an unchanged prefix of the post-restart history (A3).

## 4. Acceptance criteria

| ID | Refines | Given / When / Then | Covers |
|---|---|---|---|
| AC-10.1 | US-30/1 | Given the backend test tree, when `pytest` runs in `backend/`, then it passes and the inventory test finds at least one non-skipped test in each of the four idea.md §12 areas (market data, portfolio/trading, LLM, API routes) | FR-10.13 |
| AC-10.2 | US-30/2 | Given a matrix of invalid actions (insufficient cash, oversell, unknown ticker, zero quantity, negative quantity, invalid side, blank watchlist add, remove of an absent ticker), when each is sent once through the manual endpoint and once as an LLM-proposed action, then the error text is identical and the resulting DB state is identical, and `validate_trade` was called once per proposed chat trade | FR-10.1 |
| AC-10.3 | US-30/3 | Given `LLM_MOCK=true`, when each of the six keyword messages is posted to `POST /api/chat`, then each returns the documented envelope for its branch, and the set of branches exercised equals the set of `MOCK_FIXTURES` keys | FR-10.2, NFR-10.1 |
| AC-10.4 | US-30/4 | Given adversarial LLM outputs (sell with no position, oversell, `side: "short"`, negative or zero or NaN quantity, unknown ticker, cumulative buys beyond cash, malformed JSON, schema-invalid JSON), when each is posted through `POST /api/chat`, then no rule-breaking trade is executed and afterwards cash >= 0 and every position quantity >= 0 | FR-10.3 |
| AC-10.5 | US-31/1 | Given a mocked watchlist API, when the trader adds MSFT, then a `watchlist-row-MSFT` row appears; when the trader removes it, then the row disappears; when the trader adds a ticker already listed, then there is no error and exactly one row; when remove returns 404, then the backend text is shown as a notice | FR-10.4, FR-10.5, FR-10.6 |
| AC-10.6 | US-31/1 | Given a stream feeding AAPL prices 190.00, 190.50, 190.20, 190.20, when each event arrives, then the price cell is `up`, `down`, `none`, and 500ms after a change the flash is `none` | FR-10.14 |
| AC-10.7 | US-31/1 | Given a portfolio payload with AAPL 10 at avg_cost 190, current_price 200, unrealized_pnl 100 and `total_value` 10000, when the positions table, heatmap and header render, then the table shows the API values, the AAPL tile has `data-pnl-sign="positive"` and `data-color="green"` with `data-weight` `0.200000`, and the header shows the API total and cash unchanged | FR-10.7 |
| AC-10.8 | US-31/1 | Given a pending `POST /api/chat`, when the panel is in flight, then the `Waiting for the assistant` status is present; when the response arrives, then it is gone | FR-10.15 |
| AC-10.9 | US-31/2 | Given an envelope with one executed trade, one watchlist change and one `errors[]` trade entry, when it renders, then there are two `data-kind="confirmation"` elements, one `data-kind="failure"` element carrying the backend `error` text verbatim, and the assistant `message` is a separate `data-kind="message"` element | FR-10.8, NFR-10.2 |
| AC-10.10 | US-32/1 | Given the packaged container started on an empty `db/`, when the page loads, then ten `watchlist-row-*` rows (AAPL, GOOGL, MSFT, AMZN, TSLA, NVDA, META, JPM, V, NFLX) show, `header-cash` is `$10,000.00`, `connection-dot` is `connected`, and the `sparkline-AAPL` `data-points` grows over time | FR-10.9 |
| AC-10.11 | US-32/2 | Given the page, when the trader adds PYPL (twice) and then removes it, then one `watchlist-row-PYPL` row appears and then disappears, and `GET /api/watchlist` agrees | FR-10.10 |
| AC-10.12 | US-32/2 | Given the page, when the trader buys 5 GOOGL with the trade bar, then cash falls by 5 x the fill price, `positions-row-GOOGL` appears with quantity 5, and `header-total-value` reflects the API total | FR-10.10 |
| AC-10.13 | US-32/2 | Given a 5-share GOOGL position, when the trader sells 2, then cash rises by 2 x the fill price and quantity shows 3; when the trader sells the remaining 3, then `positions-row-GOOGL` disappears | FR-10.10 |
| AC-10.14 | US-32/2 | Given an open position, when the page renders, then `heatmap-tile-<T>` exists with `data-color` consistent with its `data-pnl-sign` (positive green, negative red, zero neutral) and `pnl-chart` has `data-points` >= 1 | FR-10.10 |
| AC-10.15 | US-32/2 | Given the chat panel, when the trader sends `please buy AAPL`, then a confirmation mentioning AAPL appears inline and the AAPL position rises by 10; when the trader sends `overdraw`, then an inline failure with the shared insufficient-cash text appears and cash is unchanged | FR-10.10, FR-10.17 |
| AC-10.16 | US-32/2 | Given a connected page, when the stream connection is dropped in the browser and then restored, then `connection-dot` leaves `connected` and returns to `connected`, and `sparkline-AAPL` `data-points` grows again, with no page reload | FR-10.10 |
| AC-10.17 | US-32/3 | Given `test/docker-compose.test.yml`, when inspected and run, then it defines an `app` service built from the repo `Dockerfile` and a separate `playwright` service, and no step starts `next dev`, `npm run dev` or `uvicorn --reload` | FR-10.16 |
| AC-10.18 | US-32/4 | Given the E2E stack, when `hello` is sent to chat, then the reply equals the mock `message_only` text; and the compose file sets `LLM_MOCK=true` and passes no `OPENROUTER_API_KEY` or `MASSIVE_API_KEY` | FR-10.17, NFR-10.3 |
| AC-10.19 | US-33/1 | Given a running app with trades executed, when at least one periodic snapshot has been written with no trade, then the baseline holds cash, positions, snapshot history, watchlist (API) and trades rows (SQLite) | FR-10.18 |
| AC-10.20 | US-33/2 | Given the baseline, when the app is stopped and started, then it is done by the `scripts/stop_*` and `scripts/start_*` files and the `db/` file on the host is the same file afterwards | FR-10.19, NFR-10.5 |
| AC-10.21 | US-33/3 | Given the restarted app, when state is read again, then cash, positions, watchlist and trades equal the baseline exactly, the baseline snapshots are an unchanged prefix of the new history, and `PRAGMA integrity_check` is `ok` | FR-10.11, FR-10.20, NFR-10.4 |
| AC-10.22 | US-33/4 | Given a baseline with a default ticker removed and cash not equal to 10000.0, when the app restarts, then the ticker is still absent, cash is unchanged, `users_profile` has 1 row and `watchlist` has no duplicates | FR-10.12 |
| AC-10.23 | US-33/5 | Given the durability test source, when scanned, then it contains no `docker kill`, `kill -9`, `docker rm -v` or `-v` volume removal and it restarts only after the trades have completed | FR-10.21 |

## 5. Edge cases

| ID | Category | Condition | Expected behaviour | Source |
|---|---|---|---|---|
| EC-10.1 | Concurrency / state | E2E specs share one database | Specs run serially (`workers: 1`) and assert deltas against a value read just before the action, never absolute cash, except the fresh-start spec which runs first | NFR-10.3; D3 |
| EC-10.2 | Environment | Live simulated price moves between the click and the check | Cash and position checks compare against the executed `avg_cost` read from `GET /api/portfolio`, not a constant | NFR-10.3 |
| EC-10.3 | Environment | A stale container or another process holds port 8000 when the durability test starts | The test stops the compose stack first and fails with a clear message if the port is still taken; it never kills an unknown process | FR-10.19; D4 |
| EC-10.4 | Race | A periodic snapshot is written between baseline capture and stop | Baseline history must be an unchanged prefix of the post-restart history; extra trailing rows are allowed | FR-10.20; A3 |
| EC-10.5 | Timing | No periodic snapshot appears within the wait window | The test fails (does not skip or pass); window is a harness timeout above the 30s cadence (D6) | FR-10.18; Sprint 3 FR-3.8 |
| EC-10.6 | Recovery | Restart of an unmodified store with a removed default ticker and changed cash | No re-seed: ticker stays removed, cash stays, profile row count 1, watchlist has no duplicates | FR-10.12; PRD EC-16 |
| EC-10.7 | Integrity | Trades table vs positions after restart | Replaying baseline trades gives the same cash and positions as the post-restart API (no partial trade) | NFR-10.4; FR-10.20 |
| EC-10.8 | Config | The app service in the E2E stack lacks `LLM_MOCK=true` (or has a key) | The mock guard fails the suite before any chat scenario runs; no real LLM call is made | FR-10.17; NFR-10.1 |
| EC-10.9 | Error state | Chat `malformed` keyword in E2E | Generic assistant message, no confirmation, no failure rows, portfolio unchanged | PRD FR-29b; FR-10.2 |
| EC-10.10 | Input boundary | Adversarial LLM numbers: `NaN`, `Infinity`, quantity `0`, `-5`, `"ten"`, `true` | Parser or shared validation rejects; no trade row, cash and positions unchanged | FR-10.3; Sprint 7 EC-7.12 |
| EC-10.11 | Input boundary | Cumulative buys in one response exceed cash (first fits, second does not) | First executes, second rejected with the shared insufficient-cash text; cash stays >= 0 | FR-10.3; FR-10.1 |
| EC-10.12 | Consistency | LLM message claims success while the action was rejected | `message` is returned unchanged next to a backend `errors[]` entry; the UI shows both, distinct | FR-10.8; Sprint 7 EC-7.20 |
| EC-10.13 | Error state | Duplicate watchlist add and remove of an absent ticker in the UI | Duplicate: no error, one row. Absent remove: failure notice with backend text | FR-10.5; FR-10.6 |
| EC-10.14 | Recovery | Stream drop shorter than 10s (yellow) and longer than 10s (red) | In both cases the dot returns to `connected` after the connection is restored and prices resume | FR-10.10; Sprint 5 FR-5.10 |
| EC-10.15 | Boundary | Durability test with a zero-trade store (restart right after a fresh start) | Restart changes nothing: cash 10000.0, ten watchlist rows, one profile row | FR-10.12 |
| EC-10.16 | Scope boundary | Mid-write crash during a trade | Not tested here; SQLite journal behaviour is not re-proven (US-33/5) | FR-10.21 |
| EC-10.17 | Error state | A chat turn's trade is rejected by the shared path in the browser | Inline failure shows the backend `error` text unmodified | FR-10.8; NFR-10.2 |
| EC-10.18 | Data integrity | Frontend component receives `already_present` or empty `positions` | No error, no blank crash; table and heatmap show their empty states | FR-10.5; FR-10.7 |

## 6. Test cases

| ID | Type | File | Input / steps | Expected | Covers |
|---|---|---|---|---|---|
| TC-10.1 | integration | `backend/tests/test_s12_area_inventory.py` | For each area, assert the named test modules exist and each holds at least one `test_` function: market data (`test_gbm_engine.py`, `test_simulator_provider.py`, `test_market_data_contract.py`, `backend/market_data/massive/test_client.py`), portfolio (`test_trade_execution.py`, `test_average_cost.py`, `test_portfolio_api.py`), LLM (`backend/llm/test_schema.py`, `test_client.py`, `test_mock.py`), API routes (`test_health.py`, `backend/watchlist/test_routes.py`, `backend/chat/test_chat_api.py`); then run the whole suite with no `skip`/`xfail` among the guardrail files | All modules found and non-empty; full `pytest` exit 0 | FR-10.13, AC-10.1 |
| TC-10.2 | integration | `backend/tests/test_kr31_validation_parity.py` | Harness H. For each case in the matrix (buy 1000000 AAPL; sell AAPL with no position; sell more than held; buy `ZZZZ`; quantity 0; quantity -5; side `short`; add `""`; remove `GONE`): call the manual endpoint on one fresh DB, then post the same action as LLM output on a second fresh DB | `errors[].error` equals the manual `{"error"}` text for every case (constants imported from `backend.trading.validation`); cash, positions, trades row count and watchlist equal between the two DBs | FR-10.1, AC-10.2 |
| TC-10.3 | integration | same | Spy on `backend.trading.validation.validate_trade` and on the watchlist service functions; post a response with 3 trades and 2 watchlist changes (valid and invalid mixed) | Trade validator call count == 3; each watchlist change reached `add_ticker` or `remove_ticker`; no call to any other mutation path | FR-10.1, AC-10.2 |
| TC-10.4 | integration | `backend/tests/test_kr32_mock_branches.py` | `LLM_MOCK=true`, LiteLLM patched to fail if called; post `hello`, `please buy AAPL`, `watchlist`, `combination`, `malformed`, `overdraw`; compare `set(MOCK_FIXTURES)` with the branches hit | Branch set equals `{message_only, trades, watchlist_changes, combination, malformed, overdraw}`; envelopes: no actions / AAPL buy 10 / PYPL add / AAPL 5 + MSFT 2 + PYPL add / generic `MALFORMED_OUTPUT_MESSAGE` with empty lists / `errors` with the shared insufficient-cash text, cash unchanged | FR-10.2, AC-10.3 |
| TC-10.5 | integration | same | Run the six requests twice on fresh DBs with `OPENROUTER_API_KEY` unset and `socket.socket.connect` patched to raise | Both runs return byte-identical envelopes; no connection attempted; LiteLLM never called | NFR-10.1, AC-10.3 |
| TC-10.6 | integration | `backend/tests/test_kr33_adversarial_llm.py` | Harness H, `LLM_MOCK` unset, LiteLLM patched, parametrized outputs: sell AAPL with no position; sell 5 with 3 held; `side: "short"`; quantity 0, -5; `NaN`, `Infinity` (raw JSON tokens); `"ten"`; `true`; ticker `ZZZZ`; ` ```json ` fenced object; `{}`; `[]`; truncated JSON | After each: no `trades` row for a rule-breaking trade; `cash_balance >= 0`; every position quantity >= 0; response 200 with generic message or shared error text | FR-10.3, EC-10.10, AC-10.4 |
| TC-10.7 | integration | same | LLM output with two buys AAPL 40 (7600 each at 190.0) | First executes (cash 2400.0), second rejected with the shared insufficient-cash text; cash 2400.0 >= 0; envelope `message` unchanged beside the `errors[]` entry | FR-10.3, FR-10.1, EC-10.11, EC-10.12, AC-10.4 |
| TC-10.8 | unit | `frontend/components/watchlist/__tests__/WatchlistCrudFlow.test.tsx` | Mock `fetch` (list AAPL, MSFT); add `NVDA` (200 added, list re-read with NVDA); remove `NVDA`; add `AAPL` (200 `already_present`); remove `GONE` (404 `{"error": "Ticker 'GONE' not found on watchlist"}`); add `ZZZZ` (400 `{"error": "Unknown ticker"}`) | Row appears then disappears; AAPL has exactly one row and no error; notice contains the 404 text; `watchlist-add-error` shows `Unknown ticker` verbatim | FR-10.4, FR-10.5, FR-10.6, EC-10.13, AC-10.5 |
| TC-10.9 | unit | `frontend/components/watchlist/__tests__/PriceFlashFlow.test.tsx` | Fake `EventSource` (reuse Sprint 5 helper if shared, else local); fake timers; emit AAPL 190.00, 190.50, 190.20, 190.20; advance 499ms then 1ms after a change | `up`, `down`, `none`; at 499ms still flashing, at 500ms `none` | FR-10.14, AC-10.6 |
| TC-10.10 | unit | `frontend/components/positions/__tests__/PortfolioDisplay.test.tsx` | Mock `GET /api/portfolio` with AAPL 10 at avg_cost 190, current_price 200, unrealized_pnl 100, total_value 10000, cash 8100; second case `positions: []`; third with a negative P&L position | Table rows show API quantity, avg cost, price, P&L; AAPL tile `data-pnl-sign="positive"`, `data-color="green"`, `data-weight="0.200000"`; header `$10,000.00` and `$8,100.00`; negative case red; empty case `positions-empty` and `heatmap-empty` | FR-10.7, EC-10.18, AC-10.7 |
| TC-10.11 | unit | `frontend/components/chat/__tests__/ChatEnvelopeFlow.test.tsx` | `fetch` for `POST /api/chat` returns a pending promise; send `hi`; inspect; then resolve | While pending, status `Waiting for the assistant` is present; after resolve it is absent | FR-10.15, AC-10.8 |
| TC-10.12 | unit | same | Resolve with `{message: "Done, sold 3 GOOGL", trades_executed: [{AAPL buy 10 190}], watchlist_changes_applied: [{PYPL add}], errors: [{type: "trade", ticker: "GOOGL", side: "sell", quantity: 3, error: <shared oversell text>}]}` | Two `data-kind="confirmation"`, one `data-kind="failure"` containing the `error` text verbatim, one assistant `data-kind="message"` equal to `Done, sold 3 GOOGL`; the failure is not inside the message element | FR-10.8, NFR-10.2, EC-10.12, EC-10.17, AC-10.9 |
| TC-10.13 | integration | `frontend/package.json` scripts (run, no edit) | Run `npm test` in `frontend/`; check `git diff --stat` for `frontend/vitest.config.*`, `frontend/vitest.setup.*`, `frontend/package.json` | Exit 0; those three paths unchanged by this sprint | FR-10.4, FR-10.7, NFR-10.2, AC-10.5 |
| TC-10.14 | e2e | `test/e2e/00-fresh-start.spec.ts` | Stack started on an empty `.e2e-db`; open `/`; wait for `sparkline-AAPL` `data-points` to reach 3 | Ten rows with the default tickers; `header-cash` `$10,000.00`; dot `connected`; `disclaimer` visible | FR-10.9, AC-10.10 |
| TC-10.15 | e2e | `test/e2e/watchlist-crud.spec.ts` | Add `PYPL`, add `PYPL` again, then click `watchlist-remove-PYPL` | One PYPL row after both adds, none after remove; `GET /api/watchlist` matches each time | FR-10.10, AC-10.11 |
| TC-10.16 | e2e | `test/e2e/buy.spec.ts` | Read `cash0`; trade bar buys 5 GOOGL; read `GET /api/portfolio` | `cash0 - cash1 == 5 * avg_cost` (0.01 tolerance); `positions-row-GOOGL` quantity 5; `header-cash` equals API cash | FR-10.10, EC-10.1, EC-10.2, AC-10.12 |
| TC-10.17 | e2e | `test/e2e/sell.spec.ts` | With 5 GOOGL held (buy in-spec if absent), sell 2 then 3 | After 2: quantity 3, cash up by about 2 x fill price; after 3: `positions-row-GOOGL` gone | FR-10.10, AC-10.13 |
| TC-10.18 | e2e | `test/e2e/heatmap-pnl.spec.ts` | Ensure one open position; open page | `heatmap-tile-<T>` `data-color` matches `data-pnl-sign` mapping; `pnl-chart` `data-points` >= 1 | FR-10.10, AC-10.14 |
| TC-10.19 | e2e | `test/e2e/ai-chat-trade.spec.ts` | Send `please buy AAPL`; then send `overdraw`; then send `malformed` | Confirmation with AAPL, API AAPL quantity +10; failure with the insufficient-cash text and cash unchanged; generic message with no confirmation and portfolio unchanged | FR-10.10, FR-10.17, EC-10.9, EC-10.17, AC-10.15 |
| TC-10.20 | e2e | `test/e2e/sse-reconnect.spec.ts` | With dot `connected`, record `sparkline-AAPL` points `n`; drop the stream (D7); wait for `data-status` != `connected`; restore; wait for `connected`; wait for points > `n`; repeat once with an outage over 10s | Dot sequence connected, not connected, connected for both outage lengths; points grow; `page.reload` never called | FR-10.10, EC-10.14, AC-10.16 |
| TC-10.21 | e2e | `test/e2e/stack.test.ts` | Parse `test/docker-compose.test.yml`; send `hello` to `POST /api/chat` | Services `app` (build from root `Dockerfile`) and `playwright`; `LLM_MOCK=true`; no `OPENROUTER_API_KEY`/`MASSIVE_API_KEY`; no `next dev`/`npm run dev`/`--reload`; reply equals the mock `message_only` text | FR-10.16, FR-10.17, NFR-10.3, EC-10.8, AC-10.17, AC-10.18 |
| TC-10.22 | integration | `test/durability/test_restart_durability.py` | `compose down`; start script; buy 5 GOOGL, buy 3 MSFT, sell 1 GOOGL, remove NFLX; poll history until count rises without a trade (timeout D6); capture baseline | Baseline holds cash, positions, history, watchlist (9 tickers) and trades rows (3) | FR-10.18, EC-10.5, AC-10.19 |
| TC-10.23 | integration | same | Run stop script, then start script; assert same inode/path of `db/trade-digital-assistant.db`; capture post-restart state | Scripts used (command lines recorded); file persists; cash, positions (ticker, quantity, avg_cost), watchlist, trades equal baseline; baseline history is a prefix; `integrity_check` == `ok`; replay of trades rows reproduces cash and positions | FR-10.11, FR-10.19, FR-10.20, NFR-10.4, NFR-10.5, EC-10.4, EC-10.7, AC-10.20, AC-10.21 |
| TC-10.24 | integration | same | After restart in TC-10.23, read watchlist, `users_profile` and cash; also run a second case: fresh start then restart with no trades | NFLX still absent (9 rows), cash unchanged (not 10000.0), 1 profile row, no duplicates; zero-trade case: 10000.0 and 10 rows | FR-10.12, EC-10.6, EC-10.15, AC-10.22 |
| TC-10.25 | structural | `test/durability/test_restart_durability.py` (review) | Scan the test source and its helper | No `docker kill`, `kill -9`, `docker rm -v`, volume removal; restart is called after all trade requests return; fails with a clear message if port 8000 is busy after compose down | FR-10.21, EC-10.3, EC-10.16, AC-10.23 |

## 7. Constitution and non-functional checks

| Principle / NFR | How this sprint meets it | Verified by |
|---|---|---|
| I. Fixed v1 Scope | Only tests and test infrastructure; no product behaviour, endpoint or screen is added; no analytics | review check; TC-10.1 |
| II. One Shared Validation Path | Parity matrix and call-count spy prove chat actions use the manual path | TC-10.2, TC-10.3 |
| III. Simulated Money | Fresh-start asserts the `disclaimer` element is visible | TC-10.14 |
| IV. Data Integrity | Restart proof, integrity check, trade replay | TC-10.23, TC-10.24 |
| V. Single-User Simplicity | No auth or tenant fixtures in the suites; single container, port 8000 | TC-10.21 |
| VI. Test-Gated Delivery | pytest, Vitest and Playwright with `LLM_MOCK=true` all run and pass | TC-10.1, TC-10.13, TC-10.21 |
| VII. Process Fit | No coverage-percentage tooling, no metrics, no CI service added | review check |
| NFR-10.1 / NFR-10.3 determinism | Mock keywords only, no network, deltas not absolutes | TC-10.5, TC-10.16, TC-10.21 |
| NFR-10.4 / NFR-10.5 | Restart durability | TC-10.23 |

## 8. Out of scope

- Mid-write crash or `kill -9` durability (SQLite's own journal/WAL responsibility, US-33/5).
- Live LLM or Massive-API E2E runs (v1 test strategy is `LLM_MOCK=true` with the simulator, idea.md §12).
- Numeric LLM latency SLO (constitution `TODO(NFR-3-SLO)`).
- Changing the Dockerfile, start/stop scripts, backend or frontend source (Sprint 9 and earlier sprints own them).
- A CI service definition, coverage-percentage gates, load or performance tests (not in the PRD).
- A sell fixture in the LLM mock (Sprint 7 owns the fixture set; sell is tested through the trade bar).

## 9. Open items

- **Q1** [NEEDS CLARIFICATION] The US-33 test must restart with the real `scripts/start_*`/`stop_*`, which bind-mount the repo's own `db/` directory. How should it avoid destroying or polluting the developer's real `db/` data? Options: (a) Sprint 9 scripts accept a DB-directory override (a change outside this sprint's Touches); (b) the test backs up `db/` before and restores it after, and starts from an empty `db/`; (c) the test is documented to run only on a throwaway checkout; impact: data safety / scope.
- **A1** ASSUMPTION The KR1.1 phrase "clone to one start script" is exercised by the durability harness starting from an empty `db/` with the start script (TC-10.22, which also checks 10 default tickers before trading) while the browser assertions of the fresh-start scenario run in the compose stack on an empty bind-mounted dir — because the plan requires E2E to run via `test/docker-compose.test.yml` and also names the start script; if wrong: the fresh-start Playwright spec would be pointed at the script-started container.
- **A2** ASSUMPTION KR3.1 and KR3.2 "100%" are measured as enumerated matrices (every documented fixture key, every row of the invalid-action matrix, every proposed action counted by the validator spy), not as a line-coverage percentage — because the PRD says "100% of documented schema branches" and adding coverage tooling would need files outside Touches (`backend/pyproject.toml`); if wrong: a coverage tool and its threshold must be added in an owning sprint.
- **A3** ASSUMPTION "Field-for-field" equality (KR1.3) applies to cash, position fields (ticker, quantity, avg_cost), watchlist and trade rows exactly; snapshots are compared as an unchanged prefix, and live-price-derived fields (`current_price`, `unrealized_pnl`, `total_value`) are excluded — because snapshots keep being appended every 30s while the app runs and prices keep moving; if wrong: the test would have to stop the snapshot loop, which no source allows.
- **D1** DECISION New backend and frontend tests are added as new files (names in 3.1) and existing sprint test files are not edited — rationale: Sprint 10 owns only extension tests, and the new files are cheap to find.
- **D2** DECISION Playwright is installed from `test/package.json` and `test/package-lock.json` (inside Touches), with `test/.gitignore` covering `node_modules`, `.e2e-db` and Playwright reports; `frontend/package.json` and the repo-root `.gitignore` are not touched — rationale: keeps the browser toolchain out of the production image and inside Touches (idea.md §12).
- **D3** DECISION E2E specs run serially in file order with delta-based assertions; only `00-fresh-start.spec.ts` asserts absolute values — rationale: one shared SQLite store, no reset between specs.
- **D4** DECISION The durability test runs host-side (Python standard library, started with `uv run --project backend pytest test/durability`) after the compose stack is down, because the real scripts and port 8000 belong to the host, not to the Playwright container — rationale: the scripts cannot be driven from inside the Playwright container, and no new dependency is needed.
- **D5** DECISION The chat input and send control are located by role and accessible name; assume the Sprint 8 component exposes a text input and a send button — verify against `frontend/components/chat/` and follow the code; if no accessible locator exists, report it (a source change would be outside Touches).
- **D6** DECISION The snapshot wait uses a harness timeout of 45s (above the 30s cadence, Sprint 3 `run_snapshot_loop(interval_seconds=30.0)`) — rationale: the PRD names no limit; it is a test-harness value, not a product target.
- **D7** DECISION The SSE drop uses Playwright/Chromium network control (for example `context.setOffline(true)` then `false`, or aborting `/api/stream/prices` requests and reconnecting); the engineer must verify the chosen mechanism really closes the open stream (the dot leaves `connected`) and fall back to the other if not — rationale: any mechanism that exercises native `EventSource` reconnect satisfies KR1.2.
- **D8** DECISION Script names `scripts/start_*`/`stop_*` come from Sprint 9; assume one start and one stop script per platform and use the ones for the host OS — verify against `scripts/` and `planning/specs/sprint-9.md` and follow the code; the existing Sprint 1/3 files (`backend/tests/test_docker_skeleton.py`) are not edited.
- **D9** DECISION Existing helper locations (shared fake `EventSource`, harness H fixtures, `MOCK_FIXTURES` constant names) are assumed as in Sprint 5, 7 specs; verify against the code and reuse them rather than copy.

## 10. Coverage

check_spec.py: OK
