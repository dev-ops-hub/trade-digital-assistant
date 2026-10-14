# Spec: Sprint 5 — Frontend Watchlist & Header UI

**Track:** default  **Stories:** US-11, US-16  **Status:** ready
**Sources:** `planning/product-req-document(PRD).md` §5 (EP-3), §6 (FR-5, FR-12, FR-15, FR-21, FR-21b), §6 Edge Cases (EC-10), §7 (NFR-2, NFR-7, NFR-14); `planning/sprint.md` Sprint 5; `planning/specs/sprint-4.md` (FR-4.8, FR-4.10, FR-4.13, FR-4.17 to FR-4.21, section 3 routes); `agent-docs/idea.md` §2, §6, §8, §10, §12; constitution v1.0.0
**Depends on:** Sprint 2 (`GET /api/stream/prices` SSE: one `data:` event about every 500ms carrying a JSON array of `{ticker, price, previous_price, timestamp, change_direction}`; the server never closes the connection, native `EventSource` reconnects), Sprint 3 (`GET /api/portfolio` returning `{cash_balance, total_value, positions:[...]}`, snake_case), Sprint 4 (`GET/POST /api/watchlist`, `DELETE /api/watchlist/{ticker}`, registered on the app by FR-4.17), Sprint 1 (US-38 Next.js skeleton with `output: 'export'`, npm, Node 20)
**Touches:** `frontend/components/watchlist/**`, `frontend/components/header/**`, `frontend/app/page.tsx` (wiring of the new components, user-approved 2026-10-10), `frontend/package.json` and `frontend/vitest.config.*`, `frontend/vitest.setup.*` (component-test tooling, user-approved 2026-10-10). Before this decision no sprint's Touches covered `frontend/app/page.tsx` (audit S5-F2); it is now owned by this sprint, and only for the minimal wiring edit.

<!-- Status is "ready" only when section 9 has no open Q or C. -->

## 1. User scenarios

**Primary flow (US-11, the trader scans the market).** The trader opens the app. The panel reads the watchlist from `GET /api/watchlist` and, within one second of page load, fills with one row per watchlist ticker: symbol, current price, daily change %, and a small sparkline. Live prices come from the stream; a ticker that is only a position, not on the watchlist, never gets a row. Each time a price moves, the price cell flashes green (up) or red (down) and the flash fades over about 500ms. The sparkline starts empty at page load and grows as updates arrive; reloading the page empties it again. The panel is usable on a tablet-width screen.

**Primary flow (US-11, the trader edits the watchlist).** The trader types a ticker in the add control and submits. If the backend accepts it (including a duplicate, which returns 200), the list is re-read and the row appears (once). If the backend answers 400, its error text is shown exactly as sent. Each row has a remove control; on success the row disappears even if the trader still holds a position in it; on a 404 a failure notice is shown.

**Primary flow (US-16, the trader knows where they stand).** The header shows total portfolio value and cash balance, taken straight from `GET /api/portfolio`, and a small dot showing whether the live price stream is connected. If the network drops, the dot turns yellow while the browser's built-in reconnect retries, turns red if that lasts more than 10 seconds (the browser keeps retrying), and returns to green when the stream recovers.

**Alternate flows.** A fresh portfolio shows cash and total value both at the starting balance with no positions. If the stream sends a garbled event, the screen keeps showing the last good data. If `GET /api/portfolio` fails, the header keeps its last values. Two price moves inside 500ms restart the flash instead of stacking or glitching.

## 2. Functional requirements

| ID | Requirement | Source |
|---|---|---|
| FR-5.1 | The watchlist panel MUST show, for each ticker, the symbol, the current price, the daily change %, a green/red price flash on change and a sparkline | PRD FR-15; US-11/1 |
| FR-5.2 | The header MUST show total portfolio value, cash balance and a connection-status dot | PRD FR-21; US-16/1-2 |
| FR-5.3 | The header's total value and cash MUST be sourced from `GET /api/portfolio` (`total_value`, `cash_balance`) and displayed exactly as returned, with no client-side recalculation of the total | PRD FR-12; US-16/1 |
| FR-5.4 | The watchlist panel MUST render one row per ticker in the list returned by `GET /api/watchlist` (and no other ticker), in the order of that list, with each row's price, flash, change % and sparkline merged from the SSE quotes for that ticker | PRD FR-4, FR-15; S5-US11/2; Sprint 4 FR-4.18; user decision 2026-10-10 (A5/Q4) |
| FR-5.5 | When a ticker's `price` in a new event differs from the price last received for that ticker, its price cell MUST flash green if the price rose and red if it fell; an unchanged price MUST NOT flash | PRD FR-15; US-11/1 |
| FR-5.6 | A new price change arriving while a flash is still fading MUST restart the flash (and its 500ms fade) from the beginning, in the colour of the new change, with exactly one flash active per ticker | US-11/4 |
| FR-5.7 | The daily change % shown per ticker MUST be `(price - baseline) / baseline * 100`, shown with an explicit sign and two decimals, where the baseline is the first price received for that ticker since page load (the stream has no day-open price). The sign is decided after rounding to two decimals: a value that rounds to zero (including a tiny negative change) is shown as `+0.00%`, never `-0.00%` (A16) | PRD FR-15; US-11/1; D8 (user decision 2026-10-10); A16 |
| FR-5.8 | The sparkline for each ticker MUST be accumulated on the client from the received events (one point per valid event, in arrival order), MUST start empty at page load, and MUST NOT be persisted or reloaded from anywhere (no storage, no history endpoint) | PRD FR-15; US-11/2 |
| FR-5.9 | The frontend MUST open exactly one `EventSource` on `/api/stream/prices`, shared by the watchlist panel and the header dot, and MUST rely on the browser's native reconnection: no custom retry, backoff or re-creation of the `EventSource` after an error | PRD NFR-7; FR-4 |
| FR-5.10 | The connection dot MUST be green when the `EventSource` is open; yellow when it is connecting (before the first open) or reconnecting after an error; and red when the `EventSource` `readyState` is CLOSED, or from `RECONNECT_RED_MS = 10000` ms of reconnecting onward: yellow while the elapsed time is under `RECONNECT_RED_MS`, red from `RECONNECT_RED_MS` onward (yellow at 9999 ms, red at 10000 ms, measured from the first error of the outage). The red timer starts once, at the first error of an outage; a further `error` event arriving while the timer is pending (a real `EventSource` fires one per failed retry, each with `readyState` CONNECTING) MUST NOT re-arm or restart it, and an `error` event arriving after the dot is already red MUST keep it red. Native reconnection MUST continue after the dot turns red (no custom retry), and the dot MUST return to green on the next `open` event | PRD FR-21, EC-10; US-16/2; D9 (user decision 2026-10-10) |
| FR-5.11 | The header MUST fetch `GET /api/portfolio` on mount and re-fetch it every `PORTFOLIO_POLL_MS = 2000` ms while mounted (one named constant), so total value follows price moves | PRD FR-21 ("live total portfolio value"); US-16/3; D10 (user decision 2026-10-10) |
| FR-5.12 | An SSE event that is not valid JSON, is not an array, or contains an element without a string `ticker` and numeric `price`, MUST NOT crash the UI: an invalid event is ignored whole, an invalid element inside an otherwise valid array is skipped, and the last good state stays on screen | PRD NFR-7; EC-10 (robustness); A6 |
| FR-5.13 | Before the first successful `GET /api/watchlist` response, and whenever the list is empty, the watchlist panel MUST show an empty-state message instead of rows; before the first successful portfolio response the header MUST show a placeholder (`—`) for total value and cash | A7 |
| FR-5.14 | If a `GET /api/portfolio` request fails (network error or non-200), the header MUST keep the last successfully fetched values and keep polling; it MUST NOT show zeros or an error dialog | A7 |
| FR-5.15 | Prices MUST be shown with two decimals; money (total value, cash) MUST be shown as `$` plus thousands separators plus two decimals (for example `$10,000.00`) | A4 |
| FR-5.16 | The panel MUST read its ticker list from `GET /api/watchlist` on mount and again after every successful add (200, including a duplicate add) or successful remove (200) | S5-US11/2; Sprint 4 FR-4.18; D11 |
| FR-5.17 | An SSE quote for a ticker that is not in the current list MUST be ignored for display: it never creates a row, even if the trader holds a position in it. A ticker removed from the list MUST disappear from the panel on the re-read even while its position stays open | S5-US11/2; Sprint 4 FR-4.12, FR-4.20; audit S5-F1 |
| FR-5.18 | The panel MUST have an add-ticker control that sends `POST /api/watchlist` with body `{"ticker": "<typed value>"}`. On 400 it MUST show the response's `error` text verbatim in `watchlist-add-error`; on 200 (added or already present) it MUST show no error and clear the input (A14). A failure with no backend `{error}` text (network error, 5xx, unparseable body) MUST show the constant `GENERIC_FAILURE_NOTICE` ("Request failed. Please try again.", exported from `useWatchlist.ts`) in the `watchlist-notice` element (A11, A15) | S5-US11/3; Sprint 4 FR-4.8, FR-4.9, FR-4.13; A11, A14, A15 |
| FR-5.19 | Each row MUST have a remove control that sends `DELETE /api/watchlist/{ticker}`. On 200 the row is removed after the re-read (FR-5.16); on 404 the panel MUST show a failure notice (`watchlist-notice`) containing the response's `error` text, and the row stays until a re-read says otherwise; on a failure with no backend `{error}` text (network error, 5xx) it MUST show `GENERIC_FAILURE_NOTICE` in the same `watchlist-notice` element and leave the list unchanged (A11, A15) | S5-US11/4; Sprint 4 FR-4.10, FR-4.21 |
| FR-5.20 | The add and remove controls MUST NOT send any request other than the ones in FR-5.18 and FR-5.19, and MUST NOT write to any trade, position or portfolio endpoint; validation stays in the backend (no client-side ticker rules) | Constitution Principles I, II; S5-US11/3-4 |
| FR-5.21 | If `GET /api/watchlist` fails, the panel MUST keep the last successfully read list; a listed ticker with no streamed quote yet MUST show `—` for price and change % and an empty sparkline | A9, A10 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-5.1 | The flash MUST fade over about 500ms using a CSS transition or animation of 500ms | PRD NFR-2; US-11 |
| NFR-5.2 | The watchlist panel and the header MUST remain functional (all content visible, no horizontal page scroll, no overlapping elements) at tablet widths, with a 768px viewport as the reference; phone widths are not a target | PRD NFR-14; A3 |
| NFR-5.3 | The dot MUST change colour in the same render pass as the `EventSource` `open`/`error` event that causes the change, with no polling of connection state; the only timer involved is the single `RECONNECT_RED_MS` timeout armed on the first error of an outage (later errors while it is pending do not re-arm it) and cleared on `open`, which is a display timer, not a reconnect retry | PRD NFR-7; US-16/2 |
| NFR-5.4 | On unmount the shared `EventSource` MUST be closed and all timers (flash timeouts, portfolio poll, `RECONNECT_RED_MS` timeout) MUST be cleared, and no watchlist or notice state update may happen after unmount, leaving no leaked connection, timer or request callback | PRD NFR-7 (reliability) |
| NFR-5.5 | The components MUST be safe for Next.js static export: no `EventSource`, `fetch` or `window` access while prerendering; they run only in the browser after mount | Sprint 1 FR-1.12; ADR-002 |

**Success criteria:**
- With the stream running, each watchlist ticker shows symbol, price, signed daily change % and a growing sparkline within one second of page load.
- Every price change produces exactly one visible flash that is gone about 500ms after the last change.
- The header's total value and cash equal the last `GET /api/portfolio` response character for character after formatting.
- The dot shows the stream's real state through a drop and a recovery without any custom reconnect code, and is red after 10 seconds of reconnecting.
- The panel shows exactly the watchlist tickers; adding or removing one updates the rows without a page reload.

## 3. Interfaces and data

### 3.1 Inputs consumed (no backend change)

- `GET /api/stream/prices` (Sprint 2), `text/event-stream`. Each `data:` payload is a JSON array: `[{"ticker":"AAPL","price":190.12,"previous_price":190.0,"timestamp":"2026-10-10T12:00:00.000Z","change_direction":"up"}, ...]`. Opened with `new EventSource("/api/stream/prices")` (relative URL, same origin as the static export served by FastAPI).
- `GET /api/portfolio` (Sprint 3), 200: `{"cash_balance": 8100.0, "total_value": 10000.0, "positions": [{"ticker":"AAPL","quantity":10.0,"avg_cost":190.0,"current_price":190.0,"unrealized_pnl":0.0}]}`. Only `cash_balance` and `total_value` are read this sprint.
- `GET /api/watchlist` (Sprint 4 FR-4.18, FR-4.19): 200 JSON array ordered by `added_at` then `ticker`, each element `{ticker, price, previous_price, timestamp, change_direction}` (quote fields may be `null`). Only `ticker` is read; prices come from the stream (D12). `[]` when empty.
- `POST /api/watchlist` with `{"ticker": "<string>"}` (Sprint 4): 200 `{"ticker","status":"added"|"already_present"}`; 400 `{"error": "<message>"}`.
- `DELETE /api/watchlist/{ticker}` (Sprint 4): 200 `{"ticker","status":"removed"}`; 404 `{"error": "Ticker '<ticker>' not found on watchlist"}`.

### 3.2 Files (D1; names may be adjusted, directories may not)

```
frontend/components/watchlist/
  PriceStreamProvider.tsx   # 'use client'. Owns the single EventSource; React context
  WatchlistPanel.tsx        # the panel (table/grid of rows); reads GET /api/watchlist
  WatchlistRow.tsx          # one ticker: symbol, price cell with flash, change %, sparkline, remove control
  AddTickerForm.tsx         # input + submit calling POST /api/watchlist, error text
  useWatchlist.ts           # list state, fetch/refetch, add(), remove(), notice
  Sparkline.tsx             # inline SVG polyline from number[]
  watchlist.module.css      # flash keyframes/transition 500ms, tablet layout
  __tests__/                # component tests (TC-5.x)
frontend/components/header/
  Header.tsx                # total value, cash, dot
  ConnectionDot.tsx
  usePortfolio.ts           # fetch on mount + PORTFOLIO_POLL_MS poll
  header.module.css
  __tests__/
frontend/app/page.tsx               # wiring only (3.6)
frontend/package.json               # adds vitest, @testing-library/react, jsdom + "test" script
frontend/vitest.config.ts, frontend/vitest.setup.ts   # jsdom environment, setup
```

Constants: `RECONNECT_RED_MS = 10000` (stream provider), `PORTFOLIO_POLL_MS = 2000` (`usePortfolio.ts`), `GENERIC_FAILURE_NOTICE = "Request failed. Please try again."` (`useWatchlist.ts`).

### 3.3 Provider context (watchlist directory, consumed by the header dot)

```ts
type ConnectionStatus = "connected" | "reconnecting" | "disconnected"; // green | yellow | red

interface StreamQuote { ticker: string; price: number; previous_price: number; timestamp: string; change_direction: "up" | "down" | "flat" }

interface PriceStreamState {
  status: ConnectionStatus;
  quotes: StreamQuote[];                     // latest valid event, event order; the panel filters it to the watchlist (FR-5.4, FR-5.17)
  history: Record<string, number[]>;         // per ticker, price per valid event since page load (FR-5.8)
  baseline: Record<string, number>;          // first price seen per ticker (FR-5.7)
}
export function PriceStreamProvider(props: { children: React.ReactNode }): JSX.Element;
export function usePriceStream(): PriceStreamState;
```

### 3.4 DOM test hooks (D2)

- Connection dot: `data-testid="connection-dot"` with `data-status="connected|reconnecting|disconnected"` and an `aria-label` equal to the status word.
- Header: `data-testid="header-total-value"`, `data-testid="header-cash"`.
- Watchlist editing: `data-testid="watchlist-add-input"`, `"watchlist-add-submit"`, `"watchlist-add-error"` (backend `{error}` text from a 400, verbatim), `"watchlist-remove-<TICKER>"` per row, `"watchlist-notice"` (remove failure notice, and the generic `GENERIC_FAILURE_NOTICE` for an add or remove failure with no backend `{error}` text, such as a network error or 5xx).
- Watchlist: `data-testid="watchlist-row-<TICKER>"` per row, `data-testid="price-<TICKER>"` for the price cell with `data-flash="up|down|none"`, `data-testid="change-pct-<TICKER>"`, `data-testid="sparkline-<TICKER>"` on the sparkline's `<svg>` element, which always renders and exposes `data-points="<N>"` (the number of stored points; `0` for an empty series, `1` for a single point, which draws no polyline segment), `data-testid="watchlist-empty"` for the empty state.

### 3.5 Flash mechanism (D3)

On a price change the price cell gets `data-flash="up|down"` and a React `key` derived from a per-ticker change counter, so React remounts the element and the CSS animation restarts. A 500ms timeout resets `data-flash` to `none`; a new change cancels and re-arms the timeout.

### 3.6 Wiring (in Touches since 2026-10-10)

`frontend/app/page.tsx` (a Sprint 1 placeholder) wraps `<Header />` and `<WatchlistPanel />` in `<PriceStreamProvider>` (with `'use client'` handling as needed). This is the only app-level change; nothing else in the file is restyled or extended (Sprint 6 builds the rest of the page).

### 3.7 Test tooling (in Touches since 2026-10-10)

This sprint creates the frontend component-test setup: Vitest, React Testing Library and jsdom, config in `frontend/vitest.config.*` and `frontend/vitest.setup.*`, and a `test` script in `frontend/package.json`. Sprint 10 US-31 extends this suite (more component tests); it MUST NOT re-create the tooling or replace these config files (audit S5-F3).

## 4. Acceptance criteria

| ID | Refines | Given / When / Then | Covers |
|---|---|---|---|
| AC-5.1 | US-11/1 | Given a stream event with AAPL at 190.12, when the panel renders, then AAPL's row shows the symbol `AAPL`, the price `190.12`, a signed change % and a sparkline element | FR-5.1, FR-5.4, FR-5.15 |
| AC-5.2 | US-11/1 | Given AAPL last received at 190.00, when an event arrives with 190.50, then the price cell has `data-flash="up"`; when a later event arrives with 190.20, then it has `data-flash="down"`; when an event repeats the same price, then no flash starts | FR-5.5 |
| AC-5.3 | US-11/1 | Given a flash is active, when 500ms pass with no further change, then the flash is cleared (`data-flash="none"`) and the CSS fade duration is 500ms | FR-5.5, NFR-5.1 |
| AC-5.4 | US-11/2 | Given a page just loaded, when the first event arrives, then each sparkline has at most one point and no earlier history exists; when N more events arrive, then each sparkline has N+1 points in arrival order; when the page reloads, then the sparklines are empty again | FR-5.8 |
| AC-5.5 | US-11/3 | Given a 768px viewport, when the panel renders ten tickers, then every row is fully visible and the page has no horizontal scroll | FR-5.1, NFR-5.2 |
| AC-5.6 | US-11/4 | Given a flash started 300ms ago, when another price change arrives, then the flash restarts (new element, 500ms timer re-armed, colour of the new change) and stays active until 500ms after the second change, with only one flash active | FR-5.6 |
| AC-5.7 | US-16/1 | Given `GET /api/portfolio` returns `cash_balance` 8100.0 and `total_value` 10000.0, when the header renders, then it shows `$10,000.00` as total value and `$8,100.00` as cash, with no client-side recalculation | FR-5.2, FR-5.3, FR-5.15 |
| AC-5.8 | US-16/2 | Given the shared `EventSource` is connecting, when it fires `open`, then the dot is green; when it fires `error` with `readyState` CONNECTING, then the dot is yellow while the elapsed time is under `RECONNECT_RED_MS` (still yellow at 9999 ms) and red from `RECONNECT_RED_MS` onward (red at 10000 ms) with no reconnect code of the app's own running; when it fires `open` again, then the dot is green; when it fires `error` with `readyState` CLOSED, then the dot is red at once | FR-5.10, NFR-5.3 |
| AC-5.9 | US-16/2 | Given a native reconnect after a drop, when the connection error fires, then the app creates no second `EventSource` and runs no retry timer of its own | FR-5.9 |
| AC-5.10 | US-16/3 | Given a 768px viewport, when the header renders, then total value, cash and dot are all visible without horizontal scroll or overlap | FR-5.2, NFR-5.2 |
| AC-5.11 | US-16/1 | Given the header is mounted, when the poll interval elapses, then `GET /api/portfolio` is requested again and the displayed values update to the new response | FR-5.11 |
| AC-5.12 | US-11/1 | Given a malformed event, when it arrives, then the previous rows, prices and sparklines remain unchanged and no error is thrown | FR-5.12 |
| AC-5.13 | US-11/2 | Given `GET /api/watchlist` returns AAPL and MSFT and the stream carries AAPL, MSFT and TSLA (a position-only ticker), when the panel renders, then it has rows for AAPL and MSFT only, in list order, and no row for TSLA | FR-5.4, FR-5.16, FR-5.17 |
| AC-5.14 | US-11/3 | Given the trader submits `ZZZZ` and `POST /api/watchlist` returns 400 `{"error": "Unknown ticker"}`, when the response arrives, then `Unknown ticker` is shown exactly as sent and no row is added | FR-5.18 |
| AC-5.15 | US-11/3 | Given AAPL is already on the watchlist, when the trader adds `AAPL` and the backend returns 200 `already_present`, then no error is shown, the list is re-read and AAPL still has exactly one row | FR-5.16, FR-5.18 |
| AC-5.16 | US-11/2, US-11/4 | Given AAPL is on the watchlist and the trader holds an open AAPL position, when the trader removes AAPL and `DELETE` returns 200, then the list is re-read and the AAPL row disappears although the stream still carries AAPL quotes | FR-5.16, FR-5.17, FR-5.19 |
| AC-5.17 | US-11/4 | Given `DELETE /api/watchlist/GONE` returns 404 `{"error": "Ticker 'GONE' not found on watchlist"}`, when the response arrives, then a failure notice containing that text is shown | FR-5.19 |
| AC-5.18 | US-11/2 | Given the panel has shown a list and a later `GET /api/watchlist` fails, when the failure arrives, then the rows stay as they were; and a listed ticker with no stream quote shows `—` for price and change % | FR-5.21, FR-5.13 |
| AC-5.19 | US-11/3, US-11/4 | Given the add and remove controls are used, when requests are inspected, then only `GET`/`POST /api/watchlist` and `DELETE /api/watchlist/{ticker}` (plus `GET /api/portfolio` from the header) were sent | FR-5.20 |

## 5. Edge cases

| ID | Category | Condition | Expected behaviour | Source |
|---|---|---|---|---|
| EC-5.1 | Network | SSE drops (network blip) after events were flowing | Dot turns yellow; the last prices stay on screen; on the browser's reconnect `open` event the dot is green and rows update again; no second `EventSource`, no duplicated sparkline points | FR-5.9, FR-5.10; PRD EC-10 |
| EC-5.2 | Network | `EventSource` reconnecting for 9999 ms, then 10000 ms (fake timers), or ending in CLOSED (browser gives up, for example a non-200 response) | Yellow at 9999 ms, red at 10000 ms; red at once on CLOSED; last data stays on screen; no custom reconnect is attempted and native retries continue after red; the next `open` turns the dot green and cancels the pending red timeout | FR-5.9, FR-5.10; D9 |
| EC-5.3 | Concurrency | Two price changes for one ticker within 500ms | Flash restarts, one flash at a time, one pending timeout, final state `none` 500ms after the last change | FR-5.6 |
| EC-5.4 | Concurrency | Price changes for several tickers in the same event | Each ticker flashes independently with its own timer and colour | FR-5.5, FR-5.6 |
| EC-5.5 | Empty state | Fresh portfolio (no positions): `positions: []`, `total_value == cash_balance` | Header shows the same dollar amount for both, with no error and no placeholder | FR-5.3; Sprint 3 EC-3.16 |
| EC-5.6 | Empty state | No stream event received yet | Before the list read succeeds (or when the list is empty) the panel shows the empty-state message; after the list loads and before any stream event, each row shows the `—` placeholders for price and change % with an empty sparkline; header shows `—` until the portfolio response arrives; dot yellow | FR-5.13, FR-5.21, FR-5.10 |
| EC-5.7 | Input boundary | Malformed event: not JSON, JSON but not an array, or an element missing `ticker` or numeric `price` | Whole event ignored (or the bad element skipped); last good state kept; no crash; dot unchanged; no sparkline point added for skipped data | FR-5.12 |
| EC-5.8 | Input boundary | Unchanged price repeated in consecutive events (cache not updated between cycles) | No flash; a sparkline point is still appended per valid event | FR-5.5, FR-5.8 |
| EC-5.9 | Input boundary | First event for a ticker | No flash (nothing to compare); change % is `+0.00%`; sparkline has one point (no line drawn) | FR-5.5, FR-5.7, FR-5.8 |
| EC-5.10 | Input boundary | Ticker on the watchlist that was in earlier events but is absent from the latest valid event | Its row stays (it is on the list) with its last price; no flash; its sparkline data is kept and continues if it returns | FR-5.4, FR-5.21; D4 |
| EC-5.11 | Error state | `GET /api/portfolio` fails or returns non-200 | Last good header values stay; polling continues; no zeros; dot unaffected | FR-5.14 |
| EC-5.12 | Error state | `GET /api/portfolio` has never succeeded | Header shows `—` for total value and cash | FR-5.13 |
| EC-5.13 | Boundary | Very long session (sparkline arrays grow with every event) | No cap is applied, matching "since page load" (growth about 7,200 points per ticker per hour); render cost stays one SVG polyline | FR-5.8; A8 |
| EC-5.14 | State consistency | Component unmounts (route change, test teardown) with a flash timer or poll pending | `EventSource` closed, timers cleared, no state update after unmount | NFR-5.4 |
| EC-5.15 | State consistency | Static-export prerender (`npm run build`) | Build passes; no browser API touched at render time | NFR-5.5 |
| EC-5.16 | Boundary | Negative or zero daily change | Shown as `-1.25%` or `+0.00%` respectively (explicit sign); a tiny negative change that rounds to zero (for example -0.004) is shown as `+0.00%` (sign decided after rounding) | FR-5.7; A4, A13, A16 |
| EC-5.17 | Input boundary | A quote arrives for a position-only ticker (not on the watchlist) | No row is created, no sparkline or baseline entry is used for display | FR-5.17 |
| EC-5.18 | State change | Ticker removed while its position stays open, stream keeps sending it | Row gone after the re-read and stays gone on later events | FR-5.16, FR-5.17 |
| EC-5.19 | Empty state | `GET /api/watchlist` returns `[]` | Empty-state message shown, no rows; add control still available | FR-5.13, FR-5.16 |
| EC-5.20 | Missing data | Listed ticker with `null` quote fields in `GET /api/watchlist` and no stream quote yet | Row with `—` price and change %, empty sparkline; fills in when the first stream quote arrives | FR-5.21; D12 |
| EC-5.21 | Error state | Add returns 400 with `{"error": "..."}` (for example an unresolvable symbol, or a rate-limited lookup) | Backend text shown verbatim, no row added, no re-read needed, the error clears on the next submit | FR-5.18 |
| EC-5.22 | Error state | Add or remove fails with a network error or a non-JSON/5xx response (no backend `{error}` text) | `GENERIC_FAILURE_NOTICE` is shown in `watchlist-notice` (not in `watchlist-add-error`), the list is unchanged | FR-5.18, FR-5.19; A11, A15 |
| EC-5.23 | Input boundary | Add submitted with an empty or whitespace-only input | No request is sent | FR-5.18; A12 |
| EC-5.24 | Error state | `GET /api/watchlist` fails on mount (never succeeded) | Empty-state message shown; no crash | FR-5.13, FR-5.21; A9 |

## 6. Test cases

Frontend tests are component tests (Vitest, React Testing Library, jsdom) using a fake `EventSource` class installed on `globalThis` that the test drives (`emitOpen()`, `emitMessage(data)`, `emitError(readyState)`), `vi.useFakeTimers()` and a mocked `fetch`. The tooling is created by this sprint (section 3.7). Every test that renders `WatchlistPanel` mocks `fetch` for `GET /api/watchlist` (default: 200 listing AAPL then MSFT with `null` quote fields); every test that renders `Header` mocks `fetch` for `GET /api/portfolio` (default: 200 `{cash_balance: 10000.0, total_value: 10000.0, positions: []}`), so no real network call is made.

| ID | Type | File | Input / steps | Expected | Covers |
|---|---|---|---|---|---|
| TC-5.1 | unit | `frontend/components/watchlist/__tests__/WatchlistPanel.test.tsx` | Render panel in provider (list mock: AAPL, MSFT); flush promises; emit one event with AAPL 190.12 and MSFT 410.00 | Rows `watchlist-row-AAPL`, `watchlist-row-MSFT` in that order; `price-AAPL` text `190.12`; `change-pct-AAPL` `+0.00%`; a `sparkline-AAPL` element exists | FR-5.1, FR-5.4, FR-5.15, AC-5.1, EC-5.9 |
| TC-5.2 | unit | same | Emit AAPL 190.00, then 190.50, then 190.20, then 190.20 again (advance 600ms between to clear flashes) | After 190.50 `data-flash="up"`; after 190.20 `down`; after the repeated 190.20 `none` | FR-5.5, AC-5.2, EC-5.8 |
| TC-5.3 | unit | same | Emit AAPL 190.00 then 190.50; advance 499ms, then 1ms | At 499ms `data-flash="up"`; at 500ms `none` | FR-5.5, NFR-5.1, AC-5.3 |
| TC-5.4 | unit | same | Emit AAPL 190.00, 190.50 (t=0, flash up, grab element E1), advance 300ms, emit 190.20 | `data-flash="down"`; the price element is a new node (`!== E1`); advance 400ms (t=700): still `down`; advance 100ms (t=800): `none`; exactly one price element for AAPL throughout | FR-5.6, AC-5.6, EC-5.3 |
| TC-5.5 | unit | same | One event where AAPL rises and MSFT falls | `price-AAPL` `up`, `price-MSFT` `down`; after 500ms both `none` | FR-5.5, FR-5.6, EC-5.4 |
| TC-5.6 | unit | same | Emit AAPL 100.00, then 101.00, then 99.00, then 99.9996 (change -0.0004%) | `change-pct-AAPL` is `+0.00%`, then `+1.00%`, then `-1.00%` (baseline 100.00 = first price); the last event shows `+0.00%`, not `-0.00%` (sign decided after rounding) | FR-5.7, EC-5.16 |
| TC-5.7 | unit | `frontend/components/watchlist/__tests__/Sparkline.test.tsx` | Render `Sparkline` with `[]`, `[5]`, `[1,2,3]` | `[]` and `[5]`: SVG present, no polyline with a drawn segment; `[1,2,3]` (viewBox height H): polyline with exactly 3 points whose x values increase left to right; the lowest price (1) has the largest SVG y (bottom, near H), the highest price (3) has the smallest SVG y (top, near 0), and the middle point's y lies strictly between the two | FR-5.8, AC-5.4 |
| TC-5.8 | unit | `frontend/components/watchlist/__tests__/PriceStreamProvider.test.tsx` | Emit 3 events for AAPL (190.0, 190.1, 190.1) then read `usePriceStream().history.AAPL`; unmount and render a fresh provider | `[190.0, 190.1, 190.1]` in order; fresh provider history is `{}`; `vi.spyOn(Storage.prototype, 'setItem')` was never called (this spy covers both `localStorage` and `sessionStorage` writes) and `fetch` was never called with a history URL | FR-5.8, AC-5.4, EC-5.8 |
| TC-5.9 | unit | same | Render provider; count `EventSource` constructions; emit open, error(CONNECTING), open | Exactly 1 construction with URL `/api/stream/prices`; on the error, `vi.spyOn(globalThis, 'setTimeout')` shows only the single `RECONNECT_RED_MS` (10000) timeout and no `setInterval`, and no other `EventSource` is created even after the red timeout fires | FR-5.9, AC-5.9, EC-5.1 |
| TC-5.10 | unit | `frontend/components/header/__tests__/ConnectionDot.test.tsx` | `fetch` mocked (portfolio); fake timers; render Header in provider; initial; `emitOpen()`; `emitError(0)` (CONNECTING); advance 9999 ms; advance 1 ms (t=10000); `emitOpen()`; `emitError(0)`; `emitOpen()`; then `emitError(0)`, advance 5000 ms, `emitError(0)` again, advance 5000 ms, then (dot red) `emitError(0)` once more; `emitOpen()`; `emitError(2)` (CLOSED) | `data-status` sequence: `reconnecting`, `connected`, `reconnecting`, still `reconnecting` at 9999 ms, `disconnected` at 10000 ms (9999 ms yellow, 10000 ms red), `connected` after open, `reconnecting`, `connected`; then for the repeated-error step: `reconnecting` after the first error, still `reconnecting` after 5000 ms and after the second error, and `disconnected` at t=10000 measured from the first error (the second error did not re-arm the timer), and still `disconnected` after the extra `error` event that arrives while red; then `connected` after open and `disconnected` (CLOSED, immediately); each emit-driven change visible synchronously within `act`; after the open that follows red, advancing 20000 ms leaves the dot `connected` (pending red timeout cancelled); `EventSource` constructed once | FR-5.10, NFR-5.3, AC-5.8, EC-5.2, EC-5.6 |
| TC-5.11 | unit | same | `fetch` mocked for both endpoints; render Header and Panel in provider; drop sequence: open, 3 valid events, error(0), then reconnect open and 1 more event | Rows from the earlier events stay during the error; sparkline has 4 points after recovery (no reset, no duplicates); still 1 `EventSource` constructed | EC-5.1, FR-5.9, FR-5.10 |
| TC-5.12 | unit | `frontend/components/header/__tests__/Header.test.tsx` | Mock `fetch` -> 200 `{cash_balance: 8100.0, total_value: 10000.0, positions: []}`; render Header; flush promises | `header-total-value` text `$10,000.00`, `header-cash` text `$8,100.00`; `fetch` called with `/api/portfolio` | FR-5.2, FR-5.3, FR-5.15, AC-5.7 |
| TC-5.13 | unit | same | Mock `fetch` -> `{cash_balance: 10000.0, total_value: 10000.0, positions: []}` | Both fields show `$10,000.00`; no `—`, no error text | EC-5.5, FR-5.3 |
| TC-5.14 | unit | same | Mock `fetch` with a payload whose `total_value` (12345.67) is not the sum of anything shown; render | Header shows `$12,345.67` exactly (value passed through, not recomputed from stream prices) | FR-5.3 |
| TC-5.15 | unit | same | `fetch` mocked (pending promise); fake timers; render Header; resolve with `total_value` 10000.0; flush; `vi.advanceTimersByTime(1999)`; assert `fetch` call count is 1; `vi.advanceTimersByTime(1)` (t=2000 = `PORTFOLIO_POLL_MS`) with a second response `total_value` 10050.0; flush | Pending: both fields `—`; after resolve: `$10,000.00`; at 1999 ms still 1 `fetch` call and `$10,000.00`; at 2000 ms exactly 2 calls and total `$10,050.00`; a third call occurs only at 4000 ms | FR-5.11, FR-5.13, AC-5.11, EC-5.6, EC-5.12 |
| TC-5.16 | unit | same | First `fetch` 200 with 10000.0; second `fetch` rejects (network error); third returns 500 | After each failure the header still shows `$10,000.00`; polling continues (fetch call count increases); no thrown error | FR-5.14, EC-5.11 |
| TC-5.17 | unit | `frontend/components/watchlist/__tests__/PriceStreamProvider.test.tsx` | Emit: `not json`; `{"ticker":"AAPL"}` (object, not array); `[{"ticker":"AAPL"}]` (no price); `[{"ticker":"AAPL","price":"x"}]`; then a valid event; then `[{"ticker":"MSFT","price":410}, {"bogus":1}]` | Invalid events leave prior state untouched and throw nothing; the mixed array adds MSFT and skips the bogus element; no sparkline point added for skipped data | FR-5.12, AC-5.12, EC-5.7 |
| TC-5.18 | unit | `frontend/components/watchlist/__tests__/WatchlistPanel.test.tsx` | `fetch` list mock pending; render panel; then resolve it with AAPL; then emit a valid AAPL event | `watchlist-empty` present before the list resolves; after it, the AAPL row exists (price `—` until the event); after the event the price shows | FR-5.13, FR-5.21, EC-5.6 |
| TC-5.19 | unit | same | List mock: AAPL, MSFT; emit event with AAPL and MSFT, then one with AAPL only, then one with AAPL and MSFT | MSFT row stays after the second event with its last price and no flash; after the third the `sparkline-MSFT` element's `data-points` attribute is `"1"` after the first event (a single point: the `<svg>` exists with no drawn polyline segment, consistent with TC-5.7), still `"1"` after the second (no MSFT point), and `"2"` after the third (now a polyline with 2 coordinate pairs) | FR-5.4, FR-5.21, EC-5.10 |
| TC-5.20 | unit | `frontend/components/watchlist/__tests__/PriceStreamProvider.test.tsx` | Render provider, Panel and Header; trigger a flash, an `error` (arms the red timeout), a pending poll timer and an unresolved `GET /api/watchlist`; `unmount()`; resolve the pending request | Fake `EventSource.close` called once; `vi.getTimerCount()` is 0; no React state-update warning (`console.error` not called) | NFR-5.4, EC-5.14 |
| TC-5.21 | integration | `frontend/components/watchlist/__tests__/static-export.test.ts` | Run `npm run build` in `frontend/` (via `child_process`; set the test timeout to at least 120000 ms, for example `it(..., 120000)`, and start from a clean `frontend/out/`, deleting it first so the `index.html` assertion proves this build wrote it) with Header, Panel and the add/remove controls wired in `frontend/app/page.tsx` | Exit 0; `frontend/out/index.html` exists; no `EventSource is not defined` / `window is not defined` error | NFR-5.5, EC-5.15 |
| TC-5.22 | unit | `frontend/components/watchlist/__tests__/watchlist-css.test.ts` | Read `watchlist.module.css` text | Contains a flash `animation` or `transition` duration of `500ms` for both the up and down colours; no other duration is used for the flash | NFR-5.1, AC-5.3 |
| TC-5.23 | review | `frontend/components/header/header.module.css`, `frontend/components/watchlist/watchlist.module.css` (review check, manual browser at 768px; Sprint 10 US-32 has no tablet-layout scenario, so no later E2E covers this; see TC-5.28 for the automated CSS-rule assertion) | Load the built page at a 768px-wide viewport with the simulator stream running | All header items and all ten watchlist rows fully visible, no horizontal page scrollbar, no overlapping text; no fixed width in the two CSS files wider than 768px | NFR-5.2, AC-5.5, AC-5.10 |
| TC-5.24 | unit | `frontend/components/watchlist/__tests__/PriceStreamProvider.test.tsx` | Emit 7,200 valid events for AAPL with alternating prices | `history.AAPL` has length 7,200 (no cap); render of `Sparkline` completes and produces one polyline element | FR-5.8, EC-5.13 |
| TC-5.25 | unit | `frontend/components/watchlist/__tests__/WatchlistPanel.test.tsx` | List mock: AAPL, MSFT (in that order); emit an event with AAPL, MSFT and TSLA (position-only) | Rows `watchlist-row-AAPL`, `watchlist-row-MSFT` only, in list order; `watchlist-row-TSLA` absent; `fetch` called with `/api/watchlist` once on mount | FR-5.4, FR-5.16, FR-5.17, AC-5.13, EC-5.17 |
| TC-5.26 | unit | same | List mock: AAPL, MSFT; emit event with both; then `fetch` mock is switched to return AAPL only for the next `GET /api/watchlist`; mock `DELETE /api/watchlist/MSFT` -> 200; click `watchlist-remove-MSFT`; keep emitting events containing MSFT (as if its position stays open) | `DELETE` called once with `/api/watchlist/MSFT`; then `GET /api/watchlist` re-read (call count 2); `watchlist-row-MSFT` gone and still gone after 3 more events with MSFT; AAPL row unchanged | FR-5.16, FR-5.17, FR-5.19, AC-5.16, EC-5.18 |
| TC-5.27 | unit | same | Mock `POST /api/watchlist` -> 400 `{"error":"Unknown ticker"}`; type `ZZZZ` in `watchlist-add-input`; click `watchlist-add-submit` | `POST` called once with body `{"ticker":"ZZZZ"}`; `watchlist-add-error` text is exactly `Unknown ticker`; no `GET /api/watchlist` re-read; no new row; a second submit that returns 200 clears the error | FR-5.18, AC-5.14, EC-5.21 |
| TC-5.28 | unit | `frontend/components/watchlist/__tests__/watchlist-css.test.ts` | Read `watchlist.module.css` and `header.module.css` text; assert no `width`/`min-width` whose value exceeds the 768px equivalent (px as is; `vw` x 7.68; `rem`/`em` x 16; percent values and `minmax` are ignored; values in `calc()` or `var()` are not evaluated, a known limit of this proxy) and no `overflow-x: scroll`; assert the panel and header containers use `flex-wrap` or `grid` with `minmax`/percent widths (automated proxy for the 768px rule; jsdom does no layout, so visual fit is still TC-5.23) | No fixed width above 768px; wrapping/fluid rule present | NFR-5.2, AC-5.5, AC-5.10 |
| TC-5.29 | unit | `frontend/components/watchlist/__tests__/WatchlistPanel.test.tsx` | List mock: AAPL; mock `POST` -> 200 `{"ticker":"AAPL","status":"already_present"}`; add `AAPL` | No `watchlist-add-error`; `GET /api/watchlist` re-read after the POST (call count 2); exactly one `watchlist-row-AAPL` | FR-5.16, FR-5.18, AC-5.15 |
| TC-5.30 | unit | same | List mock: AAPL; mock `POST` -> 200 `added` for `NVDA` and the next `GET` returns AAPL, NVDA | After the add a `watchlist-row-NVDA` row exists (after the re-read), the input is cleared (A14) | FR-5.16, FR-5.18 |
| TC-5.31 | unit | same | Mock `DELETE /api/watchlist/GONE` -> 404 `{"error":"Ticker 'GONE' not found on watchlist"}` (list mock includes GONE); click `watchlist-remove-GONE` | `watchlist-notice` contains `Ticker 'GONE' not found on watchlist`; the GONE row is still shown (no re-read removes it) | FR-5.19, AC-5.17 |
| TC-5.32 | unit | same | Network error on `POST` (fetch rejects), then 500 on `DELETE` (list mock includes AAPL; click `watchlist-remove-AAPL`) | In both cases `watchlist-notice` is present with text exactly `GENERIC_FAILURE_NOTICE` ("Request failed. Please try again."); `watchlist-add-error` is absent; the list is unchanged; no thrown error | EC-5.22, FR-5.18, FR-5.19 |
| TC-5.33 | unit | same | Submit with empty input and with `   ` | `POST` never called | EC-5.23, FR-5.18 |
| TC-5.34 | unit | same | List mock returns `[]`; then a mount where `GET /api/watchlist` rejects; then list with AAPL (null quotes) and no stream event; then, after a good list, a successful add or remove (200) triggers the re-read and that `GET /api/watchlist` fails | `watchlist-empty` for `[]` and for the never-succeeded case; AAPL row shows `—` price and `—` change % and an empty sparkline; after a failed re-read the rows stay | FR-5.13, FR-5.21, AC-5.18, EC-5.19, EC-5.20, EC-5.24 |
| TC-5.35 | unit | same | Render panel with add/remove interactions (TC-5.26, TC-5.27); spy on `fetch` calls | Every URL/method pair is one of `GET /api/watchlist`, `POST /api/watchlist`, `DELETE /api/watchlist/{ticker}`; none contains `trade`, `portfolio` or `chat`; no `localStorage` write | FR-5.20, AC-5.19 |

## 7. Constitution and non-functional checks

| Principle / NFR | How this sprint meets it | Verified by |
|---|---|---|
| I. Fixed v1 Scope, No Silent Expansion | Only the watchlist panel (with its add and remove controls, user decision 2026-10-10) and header of US-11 and US-16 are built, each behaviour traced to a plan criterion; no trade bar, chart, chat or analytics | review check against section 8 |
| II. One Shared Validation Path | The add and remove controls only call Sprint 4's `POST`/`DELETE /api/watchlist`, which share the backend validation path with the chat executor (Sprint 4 FR-4.14); no client-side ticker rules and no trade call; error text is shown verbatim | TC-5.27, TC-5.31, TC-5.35 |
| III. Simulated Money, Honest Framing | The persistent disclaimer (FR-21b) is owned by Sprint 6 (US-16b); this sprint adds no copy that presents the product as real trading or financial advice | review check of UI strings |
| IV. Data Integrity Over Features | The header reads totals from `GET /api/portfolio` and never recomputes them, so it cannot disagree with the backend ledger; the UI writes nothing except watchlist add/remove through the backend | TC-5.12, TC-5.14 |
| V. Single-User Simplicity by Design | No auth, session or user-id handling in any request | review check |
| VI. Test-Gated Delivery | Vitest component tests for flash, sparkline, dot, header polling, malformed events and cleanup; build check for static export; layout checked at 768px by a manual review plus a CSS-rule assertion (Sprint 10 US-32 has no layout scenario); this sprint creates the Vitest tooling that Sprint 10 US-31 extends | TC-5.1 to TC-5.35 |
| VII. Process Fit for a Solo Build | No analytics, tracking or instrumentation added | review check |
| NFR-2 flash 500ms | CSS duration 500ms plus 500ms timer reset | TC-5.3, TC-5.22 |
| NFR-7 native reconnect | One `EventSource`, no custom retry, red after `RECONNECT_RED_MS` | TC-5.9, TC-5.10, TC-5.11 |
| NFR-14 tablet widths | 768px reference, no phone optimisation | TC-5.23 (manual), TC-5.28 (CSS rules) |

## 8. Out of scope

- Anything in the add and remove controls beyond the plan criteria: ticker-case normalisation, confirmation dialogs, undo, toast styling, optimistic updates (Principle I)
- Simulated-money disclaimer (FR-21b), main chart, heatmap, positions table, trade bar, P&L chart (Sprint 6)
- Refreshing the header immediately after a trade (Sprint 6 owns the trade bar; this sprint refreshes only on the poll interval)
- Ticker-case convention for the trade bar (Sprint 3 note S3-F6; Sprint 6 decides)
- Chat panel and AI features (Sprints 7-8)
- Dev-server proxying of `/api/*` to port 8000 and Docker build of the frontend (Sprint 9)
- Playwright E2E, including the SSE-drop and watchlist CRUD scenarios (Sprint 10). Sprint 10 US-32 has no tablet-layout scenario, so tablet-width layout is checked here (TC-5.23 manual, TC-5.28 CSS rules), not by a later E2E
- Phone-width optimisation and WCAG conformance (PRD NFR-14, NFR-12)
- Persisting sparkline history, daily open prices or any backend change to provide them (v2 or a separate decision)
- Authentication, multi-tenancy, analytics (v2, PRD §9)

## 9. Open items

No open Q or C. Resolved on 2026-10-10 (user, "accept all"): C1, C2, Q1, Q2, Q3, A2 and A5/Q4 are now decisions D8 to D13 below. The audit's AUTHOR findings S5-F1 to S5-F8 are folded in.

- **A1** ASSUMPTION A ticker's flash colour comes from comparing the new `price` with the last price received for that ticker, not from `change_direction`, because the server resends the last quote (with its old `change_direction`) when a cycle has no new tick; if wrong (flash should follow `change_direction`), repeated events would re-flash falsely.
- **A3** ASSUMPTION Tablet width is referenced at 768px, because the PRD gives no pixel value; if wrong, only the review viewport in TC-5.23 changes.
- **A4** ASSUMPTION Display formats: prices with two decimals (`190.12`); money as `$` with thousands separators and two decimals (matching Sprint 3's error-message money format); change % with explicit sign and two decimals; because the PRD gives no formats; if wrong, only `format` helpers and the text oracles change.
- **A6** ASSUMPTION An invalid SSE event or element is silently ignored (no on-screen error), because the PRD gives no malformed-stream behaviour and a garbled event must not remove good data; if wrong, an error indicator would need a design.
- **A7** ASSUMPTION Pre-data and failure states: an empty-state message in the panel, `—` in the header, and keep-last-value after a failed portfolio fetch, because the PRD names none; if wrong, only the copy and these display rules change.
- **A8** ASSUMPTION Sparkline arrays are not capped, because FR-15 says "since page load" and no limit is given; if wrong (memory over a long session), a cap needs a stated size.
- **A9** ASSUMPTION If `GET /api/watchlist` fails, the panel keeps the last good list (or the empty state if none), because the plan names no failure behaviour; if wrong, only FR-5.21 changes.
- **A10** ASSUMPTION A listed ticker with no streamed quote yet shows `—` for price and change % and an empty sparkline, because FR-4.19 allows `null` quotes and the plan names no copy; if wrong, only the text oracle changes.
- **A11** ASSUMPTION A network error, a 5xx or an unparseable response on add or remove shows a generic failure notice and leaves the list unchanged, extending the plan's "404 is shown as a failure notice" to other failures; if wrong, only the notice rule changes.
- **A12** ASSUMPTION Submitting an empty or whitespace-only add input sends no request, because Sprint 4 accepts "any non-empty ticker string" and an empty string is not a ticker; if wrong, the backend's reply would be shown instead (FR-5.18).
- **A13** ASSUMPTION The change % text carries no green/red colouring, because the plan colours only the price flash; if wrong, only CSS and EC-5.16 change.
- **A14** ASSUMPTION The add input is cleared after a successful add (200, added or already present), because a submitted ticker has no further use in the field and the plan names no behaviour; if wrong, only FR-5.18 and TC-5.30 change.
- **A15** ASSUMPTION An add or remove failure with no backend `{error}` text (network error, 5xx, unparseable body) uses the `watchlist-notice` element with the constant `GENERIC_FAILURE_NOTICE = "Request failed. Please try again."`, while `watchlist-add-error` is reserved for backend 400 text; because the plan names no copy; if wrong, only the constant and TC-5.32 change.
- **A16** ASSUMPTION The change % sign is decided after rounding to two decimals, so a tiny negative change that rounds to zero shows `+0.00%`, never `-0.00%`, because the plan names no rule; if wrong, only the format helper, EC-5.16 and TC-5.6 change.
- **D1** DECISION Component layout in section 3.2 (provider and sparkline in the watchlist directory, dot in the header directory, header imports the provider hook) — keeps all files inside Touches; names may change.
- **D2** DECISION `data-testid`/`data-*` hooks in section 3.4 — gives tests stable oracles without relying on CSS class names (CSS modules hash them).
- **D3** DECISION Flash restart by remounting the price element through a changing React `key` plus a re-armed 500ms timeout — restarts the CSS animation reliably and leaves one flash element per ticker.
- **D4** DECISION Sparkline history is kept in the provider per ticker for the whole session even if the ticker leaves the rows, then reused if it returns — avoids a gap if a quote is briefly missing from one event.
- **D5** DECISION Sparkline is an inline SVG polyline drawn by hand, no charting library — keeps the dependency list unchanged (the main chart library choice belongs to Sprint 6).
- **D6** DECISION URLs are relative (`/api/stream/prices`, `/api/portfolio`) — the static export is served by the same FastAPI origin (ADR-002); local `next dev` proxying is out of scope.
- **D7** DECISION Test tooling is Vitest + React Testing Library + jsdom with a fake `EventSource`, created in this sprint (see D13).
- **D8** DECISION (user, 2026-10-10, was Q2) Daily change % is measured against the first price received for that ticker since page load, because the stream has no day-open price. Applies to FR-5.7, TC-5.6.
- **D9** DECISION (user, 2026-10-10, was Q1) The dot is red when `readyState` is CLOSED or when reconnecting has lasted from `RECONNECT_RED_MS = 10000` ms onward (red at 10000 ms); native reconnection continues after red; back to green on the next `open`. Applies to FR-5.10, AC-5.8, EC-5.2, TC-5.10.
- **D10** DECISION (user, 2026-10-10, was A2) The header re-fetches `GET /api/portfolio` every `PORTFOLIO_POLL_MS = 2000` ms. Applies to FR-5.11, AC-5.11, TC-5.15.
- **D11** DECISION (user, 2026-10-10, was Q3) Manual watchlist add and remove UI is in v1 and in this sprint, limited to the plan criteria (FR-5.18, FR-5.19, FR-5.20).
- **D12** DECISION (user, 2026-10-10, was A5/Q4) The panel lists only watchlist tickers from `GET /api/watchlist` (read on mount and after each successful add or remove) and merges live quotes from the SSE stream; unlisted stream quotes are ignored. The quote fields in the `GET /api/watchlist` response are not used for display. Applies to FR-5.4, FR-5.16, FR-5.17.
- **D13** DECISION (user, 2026-10-10, was C1 and C2) `frontend/app/page.tsx` wiring and the test tooling (`frontend/package.json`, `frontend/vitest.config.*`, `frontend/vitest.setup.*`) are in this sprint's Touches. Sprint 10 US-31 extends this suite and must not re-create it (audit S5-F3). TC-5.21 (static-export build) stands.
- **D14** DECISION Tablet-width layout (AC-5.5, AC-5.10, NFR-5.2) has no later E2E (Sprint 10 US-32 has no layout scenario; audit S5-F4). It is covered by the manual review TC-5.23 plus the automated CSS-rule assertion TC-5.28; jsdom does not lay out, so the manual check remains the visual authority.

## 10. Coverage

`python3 .claude/agents/technical-product-manager/skills/tracing-spec-coverage/scripts/check_spec.py planning/specs/sprint-5.md --plan planning/sprint.md --sprint 5` -> `OK`. Status is `ready`: section 9 has no open Q or C.
