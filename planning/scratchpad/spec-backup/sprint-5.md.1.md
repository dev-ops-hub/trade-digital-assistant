# Spec: Sprint 5 — Frontend Watchlist & Header UI

**Track:** default  **Stories:** US-11, US-16  **Status:** draft
**Sources:** `planning/product-req-document(PRD).md` §5 (EP-3), §6 (FR-12, FR-15, FR-21, FR-21b), §6 Edge Cases (EC-10), §7 (NFR-2, NFR-7, NFR-14); `planning/sprint.md` Sprint 5; `agent-docs/idea.md` §2, §6, §10, §12; constitution v1.0.0
**Depends on:** Sprint 2 (`GET /api/stream/prices` SSE: one `data:` event about every 500ms carrying a JSON array of `{ticker, price, previous_price, timestamp, change_direction}`; the server never closes the connection, native `EventSource` reconnects), Sprint 3 (`GET /api/portfolio` returning `{cash_balance, total_value, positions:[...]}`, snake_case), Sprint 1 (S1-5 Next.js skeleton with `output: 'export'`, npm, Node 20)
**Touches:** `frontend/components/watchlist/**`, `frontend/components/header/**` (from the sprint plan). Files this spec additionally needs outside Touches are raised as C1 and C2, not assumed.

<!-- Status is "ready" only when section 9 has no open Q or C. -->

## 1. User scenarios

**Primary flow (US-11, the trader scans the market).** The trader opens the app. Within about half a second the watchlist panel fills with one row per streamed ticker: symbol, current price, daily change %, and a small sparkline. Each time a price moves, the price cell flashes green (up) or red (down) and the flash fades over about 500ms. The sparkline starts empty at page load and grows as updates arrive; reloading the page empties it again. The panel is usable on a tablet-width screen.

**Primary flow (US-16, the trader knows where they stand).** The header shows total portfolio value and cash balance, taken straight from `GET /api/portfolio`, and a small dot showing whether the live price stream is connected. If the network drops, the dot changes colour while the browser's built-in reconnect retries, and it returns to green when the stream recovers.

**Alternate flows.** A fresh portfolio shows cash and total value both at the starting balance with no positions. If the stream sends a garbled event, the screen keeps showing the last good data. If `GET /api/portfolio` fails, the header keeps its last values. Two price moves inside 500ms restart the flash instead of stacking or glitching.

## 2. Functional requirements

| ID | Requirement | Source |
|---|---|---|
| FR-5.1 | The watchlist panel MUST show, for each ticker, the symbol, the current price, the daily change %, a green/red price flash on change and a sparkline | PRD FR-15; US-11/1 |
| FR-5.2 | The header MUST show total portfolio value, cash balance and a connection-status dot | PRD FR-21; US-16/1-2 |
| FR-5.3 | The header's total value and cash MUST be sourced from `GET /api/portfolio` (`total_value`, `cash_balance`) and displayed exactly as returned, with no client-side recalculation of the total | PRD FR-12; US-16/1 |
| FR-5.4 | The watchlist panel MUST render one row per ticker present in the most recent valid SSE event, in the order the tickers appear in that event | PRD FR-4, FR-15; A5 |
| FR-5.5 | When a ticker's `price` in a new event differs from the price last received for that ticker, its price cell MUST flash green if the price rose and red if it fell; an unchanged price MUST NOT flash | PRD FR-15; US-11/1 |
| FR-5.6 | A new price change arriving while a flash is still fading MUST restart the flash (and its 500ms fade) from the beginning, in the colour of the new change, with exactly one flash active per ticker | US-11/4 |
| FR-5.7 | The daily change % shown per ticker MUST be `(price - baseline) / baseline * 100`, shown with an explicit sign and two decimals, where the baseline is the first price received for that ticker since page load (provisional, see Q2) | PRD FR-15; US-11/1; Q2 |
| FR-5.8 | The sparkline for each ticker MUST be accumulated on the client from the received events (one point per valid event, in arrival order), MUST start empty at page load, and MUST NOT be persisted or reloaded from anywhere (no storage, no history endpoint) | PRD FR-15; US-11/2 |
| FR-5.9 | The frontend MUST open exactly one `EventSource` on `/api/stream/prices`, shared by the watchlist panel and the header dot, and MUST rely on the browser's native reconnection: no custom retry, backoff or re-creation of the `EventSource` after an error | PRD NFR-7; FR-4 |
| FR-5.10 | The connection dot MUST be green when the `EventSource` is open, yellow when it is connecting (before the first open, or after an error while the browser is retrying) and red when the `EventSource` is closed (`readyState` CLOSED); it MUST return to green on the next `open` event (provisional, see Q1) | PRD FR-21, EC-10; US-16/2; Q1 |
| FR-5.11 | The header MUST fetch `GET /api/portfolio` on mount and re-fetch it on a fixed interval while mounted, so total value follows price moves | PRD FR-21 ("live total portfolio value"); A2 |
| FR-5.12 | An SSE event that is not valid JSON, is not an array, or contains an element without a string `ticker` and numeric `price`, MUST NOT crash the UI: an invalid event is ignored whole, an invalid element inside an otherwise valid array is skipped, and the last good state stays on screen | PRD NFR-7; EC-10 (robustness); A6 |
| FR-5.13 | Before the first valid event the watchlist panel MUST show an empty-state message instead of rows; before the first successful portfolio response the header MUST show a placeholder (`—`) for total value and cash | A7 |
| FR-5.14 | If a `GET /api/portfolio` request fails (network error or non-200), the header MUST keep the last successfully fetched values and keep polling; it MUST NOT show zeros or an error dialog | A7 |
| FR-5.15 | Prices MUST be shown with two decimals; money (total value, cash) MUST be shown as `$` plus thousands separators plus two decimals (for example `$10,000.00`) | A4 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-5.1 | The flash MUST fade over about 500ms using a CSS transition or animation of 500ms | PRD NFR-2; US-11 |
| NFR-5.2 | The watchlist panel and the header MUST remain functional (all content visible, no horizontal page scroll, no overlapping elements) at tablet widths, with a 768px viewport as the reference; phone widths are not a target | PRD NFR-14; A3 |
| NFR-5.3 | The dot MUST change colour in the same render pass as the `EventSource` `open`/`error` event that causes the change, with no polling of connection state | PRD NFR-7; US-16/2 |
| NFR-5.4 | On unmount the shared `EventSource` MUST be closed and all timers (flash timeouts, portfolio poll) MUST be cleared, leaving no leaked connection or timer | PRD NFR-7 (reliability) |
| NFR-5.5 | The components MUST be safe for Next.js static export: no `EventSource`, `fetch` or `window` access while prerendering; they run only in the browser after mount | Sprint 1 FR-1.12; ADR-002 |

**Success criteria:**
- With the stream running, each streamed ticker shows symbol, price, signed daily change % and a growing sparkline within one second of page load.
- Every price change produces exactly one visible flash that is gone about 500ms after the last change.
- The header's total value and cash equal the last `GET /api/portfolio` response character for character after formatting.
- The dot shows the stream's real state through a drop and a recovery without any custom reconnect code.

## 3. Interfaces and data

### 3.1 Inputs consumed (no backend change)

- `GET /api/stream/prices` (Sprint 2), `text/event-stream`. Each `data:` payload is a JSON array: `[{"ticker":"AAPL","price":190.12,"previous_price":190.0,"timestamp":"2026-10-10T12:00:00.000Z","change_direction":"up"}, ...]`. Opened with `new EventSource("/api/stream/prices")` (relative URL, same origin as the static export served by FastAPI).
- `GET /api/portfolio` (Sprint 3), 200: `{"cash_balance": 8100.0, "total_value": 10000.0, "positions": [{"ticker":"AAPL","quantity":10.0,"avg_cost":190.0,"current_price":190.0,"unrealized_pnl":0.0}]}`. Only `cash_balance` and `total_value` are read this sprint.
- No call to `POST /api/watchlist` or `DELETE /api/watchlist/{ticker}` is made this sprint (see Q3).

### 3.2 Files (D1; names may be adjusted, directories may not)

```
frontend/components/watchlist/
  PriceStreamProvider.tsx   # 'use client'. Owns the single EventSource; React context
  WatchlistPanel.tsx        # the panel (table/grid of rows)
  WatchlistRow.tsx          # one ticker: symbol, price cell with flash, change %, sparkline
  Sparkline.tsx             # inline SVG polyline from number[]
  watchlist.module.css      # flash keyframes/transition 500ms, tablet layout
  __tests__/                # component tests (TC-5.x)
frontend/components/header/
  Header.tsx                # total value, cash, dot
  ConnectionDot.tsx
  usePortfolio.ts           # fetch on mount + fixed-interval poll
  header.module.css
  __tests__/
```

### 3.3 Provider context (watchlist directory, consumed by the header dot)

```ts
type ConnectionStatus = "connected" | "reconnecting" | "disconnected"; // green | yellow | red

interface StreamQuote { ticker: string; price: number; previous_price: number; timestamp: string; change_direction: "up" | "down" | "flat" }

interface PriceStreamState {
  status: ConnectionStatus;
  quotes: StreamQuote[];                     // latest valid event, event order (FR-5.4)
  history: Record<string, number[]>;         // per ticker, price per valid event since page load (FR-5.8)
  baseline: Record<string, number>;          // first price seen per ticker (FR-5.7)
}
export function PriceStreamProvider(props: { children: React.ReactNode }): JSX.Element;
export function usePriceStream(): PriceStreamState;
```

### 3.4 DOM test hooks (D2)

- Connection dot: `data-testid="connection-dot"` with `data-status="connected|reconnecting|disconnected"` and an `aria-label` equal to the status word.
- Header: `data-testid="header-total-value"`, `data-testid="header-cash"`.
- Watchlist: `data-testid="watchlist-row-<TICKER>"` per row, `data-testid="price-<TICKER>"` for the price cell with `data-flash="up|down|none"`, `data-testid="change-pct-<TICKER>"`, `data-testid="sparkline-<TICKER>"`, `data-testid="watchlist-empty"` for the empty state.

### 3.5 Flash mechanism (D3)

On a price change the price cell gets `data-flash="up|down"` and a React `key` derived from a per-ticker change counter, so React remounts the element and the CSS animation restarts. A 500ms timeout resets `data-flash` to `none`; a new change cancels and re-arms the timeout.

### 3.6 Wiring (outside Touches, see C2)

`frontend/app/page.tsx` (a Sprint 1 placeholder) must wrap `<Header />` and `<WatchlistPanel />` in `<PriceStreamProvider>`. This is the only app-level change and is held until C2 is answered.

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
| AC-5.8 | US-16/2 | Given the shared `EventSource` is connecting, when it fires `open`, then the dot is green; when it then fires `error` while retrying, then the dot is yellow; when it fires `open` again, then the dot is green again; when it fires `error` with `readyState` CLOSED, then the dot is red | FR-5.10, NFR-5.3 |
| AC-5.9 | US-16/2 | Given a native reconnect after a drop, when the connection error fires, then the app creates no second `EventSource` and runs no retry timer of its own | FR-5.9 |
| AC-5.10 | US-16/3 | Given a 768px viewport, when the header renders, then total value, cash and dot are all visible without horizontal scroll or overlap | FR-5.2, NFR-5.2 |
| AC-5.11 | US-16/1 | Given the header is mounted, when the poll interval elapses, then `GET /api/portfolio` is requested again and the displayed values update to the new response | FR-5.11 |
| AC-5.12 | US-11/1 | Given a malformed event, when it arrives, then the previous rows, prices and sparklines remain unchanged and no error is thrown | FR-5.12 |

## 5. Edge cases

| ID | Category | Condition | Expected behaviour | Source |
|---|---|---|---|---|
| EC-5.1 | Network | SSE drops (network blip) after events were flowing | Dot turns yellow; the last prices stay on screen; on the browser's reconnect `open` event the dot is green and rows update again; no second `EventSource`, no duplicated sparkline points | FR-5.9, FR-5.10; PRD EC-10 |
| EC-5.2 | Network | `EventSource` ends in CLOSED (browser gives up, for example a non-200 response) | Dot red; last data stays on screen; no custom reconnect is attempted | FR-5.9, FR-5.10; Q1 |
| EC-5.3 | Concurrency | Two price changes for one ticker within 500ms | Flash restarts, one flash at a time, one pending timeout, final state `none` 500ms after the last change | FR-5.6 |
| EC-5.4 | Concurrency | Price changes for several tickers in the same event | Each ticker flashes independently with its own timer and colour | FR-5.5, FR-5.6 |
| EC-5.5 | Empty state | Fresh portfolio (no positions): `positions: []`, `total_value == cash_balance` | Header shows the same dollar amount for both, with no error and no placeholder | FR-5.3; Sprint 3 EC-3.16 |
| EC-5.6 | Empty state | No event received yet | Panel shows the empty-state message; header shows `—` until the portfolio response arrives; dot yellow | FR-5.13, FR-5.10 |
| EC-5.7 | Input boundary | Malformed event: not JSON, JSON but not an array, or an element missing `ticker` or numeric `price` | Whole event ignored (or the bad element skipped); last good state kept; no crash; dot unchanged; no sparkline point added for skipped data | FR-5.12 |
| EC-5.8 | Input boundary | Unchanged price repeated in consecutive events (cache not updated between cycles) | No flash; a sparkline point is still appended per valid event | FR-5.5, FR-5.8 |
| EC-5.9 | Input boundary | First event for a ticker | No flash (nothing to compare); change % is `+0.00%`; sparkline has one point (no line drawn) | FR-5.5, FR-5.7, FR-5.8 |
| EC-5.10 | Input boundary | Ticker present in earlier events but absent from the latest valid event | Its row is removed; its sparkline data is kept for the session in case it returns | FR-5.4; D4 |
| EC-5.11 | Error state | `GET /api/portfolio` fails or returns non-200 | Last good header values stay; polling continues; no zeros; dot unaffected | FR-5.14 |
| EC-5.12 | Error state | `GET /api/portfolio` has never succeeded | Header shows `—` for total value and cash | FR-5.13 |
| EC-5.13 | Boundary | Very long session (sparkline arrays grow with every event) | No cap is applied, matching "since page load" (growth about 7,200 points per ticker per hour); render cost stays one SVG polyline | FR-5.8; A8 |
| EC-5.14 | State consistency | Component unmounts (route change, test teardown) with a flash timer or poll pending | `EventSource` closed, timers cleared, no state update after unmount | NFR-5.4 |
| EC-5.15 | State consistency | Static-export prerender (`npm run build`) | Build passes; no browser API touched at render time | NFR-5.5 |
| EC-5.16 | Boundary | Negative or zero daily change | Shown as `-1.25%` or `+0.00%` respectively (explicit sign), red/green is NOT applied to the % text by this spec | FR-5.7; A4 |

## 6. Test cases

Frontend tests are component tests (Vitest, React Testing Library, jsdom) using a fake `EventSource` class installed on `globalThis` that the test drives (`emitOpen()`, `emitMessage(data)`, `emitError(readyState)`), `vi.useFakeTimers()` and a mocked `fetch`. The tooling is raised as C1.

| ID | Type | File | Input / steps | Expected | Covers |
|---|---|---|---|---|---|
| TC-5.1 | unit | `frontend/components/watchlist/__tests__/WatchlistPanel.test.tsx` | Render panel in provider; emit one event with AAPL 190.12 and MSFT 410.00 | Rows `watchlist-row-AAPL`, `watchlist-row-MSFT` in that order; `price-AAPL` text `190.12`; `change-pct-AAPL` `+0.00%`; a `sparkline-AAPL` element exists | FR-5.1, FR-5.4, FR-5.15, AC-5.1, EC-5.9 |
| TC-5.2 | unit | same | Emit AAPL 190.00, then 190.50, then 190.20, then 190.20 again (advance 600ms between to clear flashes) | After 190.50 `data-flash="up"`; after 190.20 `down`; after the repeated 190.20 `none` | FR-5.5, AC-5.2, EC-5.8 |
| TC-5.3 | unit | same | Emit AAPL 190.00 then 190.50; advance 499ms, then 1ms | At 499ms `data-flash="up"`; at 500ms `none` | FR-5.5, NFR-5.1, AC-5.3 |
| TC-5.4 | unit | same | Emit AAPL 190.00, 190.50 (t=0, flash up, grab element E1), advance 300ms, emit 190.20 | `data-flash="down"`; the price element is a new node (`!== E1`); advance 400ms (t=700): still `down`; advance 100ms (t=800): `none`; exactly one price element for AAPL throughout | FR-5.6, AC-5.6, EC-5.3 |
| TC-5.5 | unit | same | One event where AAPL rises and MSFT falls | `price-AAPL` `up`, `price-MSFT` `down`; after 500ms both `none` | FR-5.5, FR-5.6, EC-5.4 |
| TC-5.6 | unit | same | Emit AAPL 100.00, then 101.00, then 99.00 | `change-pct-AAPL` is `+0.00%`, then `+1.00%`, then `-1.00%` (baseline 100.00 = first price) | FR-5.7, EC-5.16 |
| TC-5.7 | unit | `frontend/components/watchlist/__tests__/Sparkline.test.tsx` | Render `Sparkline` with `[]`, `[5]`, `[1,2,3]` | `[]` and `[5]`: SVG present, no polyline path with a segment; `[1,2,3]`: polyline with 3 points, first point lowest y-value mapped to the bottom, last to the top | FR-5.8, AC-5.4 |
| TC-5.8 | unit | `frontend/components/watchlist/__tests__/PriceStreamProvider.test.tsx` | Emit 3 events for AAPL (190.0, 190.1, 190.1) then read `usePriceStream().history.AAPL`; unmount and render a fresh provider | `[190.0, 190.1, 190.1]` in order; fresh provider history is `{}` and `localStorage`/`sessionStorage` were never written | FR-5.8, AC-5.4, EC-5.8 |
| TC-5.9 | unit | same | Render provider; count `EventSource` constructions; emit open, error(CONNECTING), open | Exactly 1 construction with URL `/api/stream/prices`; no `setTimeout`/`setInterval` created by the provider other than flash timers (spy shows none on error) | FR-5.9, AC-5.9, EC-5.1 |
| TC-5.10 | unit | `frontend/components/header/__tests__/ConnectionDot.test.tsx` | Render header in provider; initial; `emitOpen()`; `emitError(0)`; `emitOpen()`; `emitError(2)` | `data-status` sequence: `reconnecting`, `connected`, `reconnecting`, `connected`, `disconnected`; each change visible synchronously after the emit within `act` | FR-5.10, NFR-5.3, AC-5.8, EC-5.2, EC-5.6 |
| TC-5.11 | unit | same | Drop sequence: open, 3 valid events, error(0), then reconnect open and 1 more event | Rows from the earlier events stay during the error; sparkline has 4 points after recovery (no reset, no duplicates); still 1 `EventSource` constructed | EC-5.1, FR-5.9, FR-5.10 |
| TC-5.12 | unit | `frontend/components/header/__tests__/Header.test.tsx` | Mock `fetch` -> 200 `{cash_balance: 8100.0, total_value: 10000.0, positions: []}`; render Header; flush promises | `header-total-value` text `$10,000.00`, `header-cash` text `$8,100.00`; `fetch` called with `/api/portfolio` | FR-5.2, FR-5.3, FR-5.15, AC-5.7 |
| TC-5.13 | unit | same | Mock `fetch` -> `{cash_balance: 10000.0, total_value: 10000.0, positions: []}` | Both fields show `$10,000.00`; no `—`, no error text | EC-5.5, FR-5.3 |
| TC-5.14 | unit | same | Mock `fetch` with a payload whose `total_value` (12345.67) is not the sum of anything shown; render | Header shows `$12,345.67` exactly (value passed through, not recomputed from stream prices) | FR-5.3 |
| TC-5.15 | unit | same | Render with `fetch` pending; then resolve; then advance fake timers by the poll interval with a second response `total_value` 10050.0 | Pending: both fields `—`; after resolve: values; after interval: `fetch` called twice and total shows `$10,050.00` | FR-5.11, FR-5.13, AC-5.11, EC-5.6, EC-5.12 |
| TC-5.16 | unit | same | First `fetch` 200 with 10000.0; second `fetch` rejects (network error); third returns 500 | After each failure the header still shows `$10,000.00`; polling continues (fetch call count increases); no thrown error | FR-5.14, EC-5.11 |
| TC-5.17 | unit | `frontend/components/watchlist/__tests__/PriceStreamProvider.test.tsx` | Emit: `not json`; `{"ticker":"AAPL"}` (object, not array); `[{"ticker":"AAPL"}]` (no price); `[{"ticker":"AAPL","price":"x"}]`; then a valid event; then `[{"ticker":"MSFT","price":410}, {"bogus":1}]` | Invalid events leave prior state untouched and throw nothing; the mixed array adds MSFT and skips the bogus element; no sparkline point added for skipped data | FR-5.12, AC-5.12, EC-5.7 |
| TC-5.18 | unit | `frontend/components/watchlist/__tests__/WatchlistPanel.test.tsx` | Render with no events; then emit a valid event | `watchlist-empty` present before; absent and rows present after | FR-5.13, EC-5.6 |
| TC-5.19 | unit | same | Emit event with AAPL and MSFT, then one with AAPL only, then one with AAPL and MSFT | MSFT row disappears after the second event; returns after the third and its history array still holds its earlier points | FR-5.4, EC-5.10 |
| TC-5.20 | unit | `frontend/components/watchlist/__tests__/PriceStreamProvider.test.tsx` | Render provider and Header, trigger a flash and a pending poll timer, `unmount()` | Fake `EventSource.close` called once; `vi.getTimerCount()` is 0; no React state-update warning | NFR-5.4, EC-5.14 |
| TC-5.21 | integration | `frontend/components/watchlist/__tests__/static-export.test.ts` | Run `npm run build` in `frontend/` with Header and Panel wired (after C2) | Exit 0; `frontend/out/index.html` exists; no `EventSource is not defined` / `window is not defined` error | NFR-5.5, EC-5.15 |
| TC-5.22 | unit | `frontend/components/watchlist/__tests__/watchlist-css.test.ts` | Read `watchlist.module.css` text | Contains a flash `animation` or `transition` duration of `500ms` for both the up and down colours; no other duration is used for the flash | NFR-5.1, AC-5.3 |
| TC-5.24 | unit | `frontend/components/watchlist/__tests__/PriceStreamProvider.test.tsx` | Emit 7,200 valid events for AAPL with alternating prices | `history.AAPL` has length 7,200 (no cap); render of `Sparkline` completes and produces one polyline element | FR-5.8, EC-5.13 |
| TC-5.23 | review | `frontend/components/header/header.module.css`, `frontend/components/watchlist/watchlist.module.css` (review check, manual browser at 768px; automated layout E2E is Sprint 10) | Load the built page at a 768px-wide viewport with the simulator stream running | All header items and all ten watchlist rows fully visible, no horizontal page scrollbar, no overlapping text; no fixed width in the two CSS files wider than 768px | NFR-5.2, AC-5.5, AC-5.10 |

## 7. Constitution and non-functional checks

| Principle / NFR | How this sprint meets it | Verified by |
|---|---|---|
| I. Fixed v1 Scope, No Silent Expansion | Only the watchlist panel and header of US-11 and US-16 are built; no add/remove controls, trade bar, chart, chat or analytics (Q3 raises the add/remove gap) | review check against section 8 |
| II. One Shared Validation Path | Not applicable: this sprint sends no trade or watchlist mutation | review check (no `POST`/`DELETE` calls in the two directories) |
| III. Simulated Money, Honest Framing | The persistent disclaimer (FR-21b) is owned by Sprint 6 (US-16b); this sprint adds no copy that presents the product as real trading or financial advice | review check of UI strings |
| IV. Data Integrity Over Features | The header reads totals from `GET /api/portfolio` and never recomputes them, so it cannot disagree with the backend ledger; the UI writes nothing | TC-5.12, TC-5.14 |
| V. Single-User Simplicity by Design | No auth, session or user-id handling in any request | review check |
| VI. Test-Gated Delivery | Vitest component tests for flash, sparkline, dot, header polling, malformed events and cleanup; build check for static export; layout checked at 768px (Playwright E2E is Sprint 10) | TC-5.1..TC-5.23 |
| VII. Process Fit for a Solo Build | No analytics, tracking or instrumentation added | review check |
| NFR-2 flash 500ms | CSS duration 500ms plus 500ms timer reset | TC-5.3, TC-5.22 |
| NFR-7 native reconnect | One `EventSource`, no custom retry | TC-5.9, TC-5.10, TC-5.11 |
| NFR-14 tablet widths | 768px reference, no phone optimisation | TC-5.23 |

## 8. Out of scope

- Watchlist add and remove controls in the UI (Sprint 4 section 8 assigns them to Sprint 5, but US-11 and US-16 have no such criteria; raised as Q3, not built)
- Simulated-money disclaimer (FR-21b), main chart, heatmap, positions table, trade bar, P&L chart (Sprint 6)
- Refreshing the header immediately after a trade (Sprint 6 owns the trade bar; this sprint refreshes only on the poll interval)
- Ticker-case convention for the trade bar (Sprint 3 note S3-F6; Sprint 6 decides)
- Chat panel and AI features (Sprints 7-8)
- Dev-server proxying of `/api/*` to port 8000 and Docker build of the frontend (Sprint 9)
- Playwright E2E, including SSE-drop E2E and layout E2E (Sprint 10)
- Phone-width optimisation and WCAG conformance (PRD NFR-14, NFR-12)
- Persisting sparkline history, daily open prices or any backend change to provide them (v2 or a separate decision under Q2)
- Authentication, multi-tenancy, analytics (v2, PRD §9)

## 9. Open items

- **C1** CONFLICT Constitution Principle VI and `agent-docs/idea.md` §12 require frontend component tests for this sprint, and Sprint 1 TC-1.19 confirms "no dedicated frontend test framework exists yet", but the sprint's **Touches** list only `frontend/components/watchlist/**` and `frontend/components/header/**`; adding Vitest, React Testing Library and jsdom needs edits to `frontend/package.json` (and a test config file such as `frontend/vitest.config.ts`) outside Touches. Test files themselves sit under `__tests__/` inside Touches. Needs a ruling: allow those config files in this sprint (assumed by section 6), or assign the test tooling to another sprint.
- **C2** CONFLICT The sprint plan says the components are consumed by the app, but wiring `<PriceStreamProvider>`, `<Header />` and `<WatchlistPanel />` into `frontend/app/page.tsx` (a Sprint 1 file) is outside **Touches**. Needs a ruling: allow the minimal `frontend/app/page.tsx` edit (and `'use client'` handling) in this sprint, or leave the wiring to Sprint 6. TC-5.21 depends on it.
- **Q1** [NEEDS CLARIFICATION] The dot must go green -> yellow -> red -> green on recovery (PRD EC-10, US-16/2), but a native `EventSource` only reaches `readyState` CLOSED when the browser gives up, and then it never reconnects; during an ordinary network drop it stays in "connecting" (yellow) while retrying. When should the dot be red? Options: (a) red only when `readyState` is CLOSED, so red cannot recover without a page reload (provisional default used in FR-5.10); (b) red when reconnecting has lasted longer than a stated number of seconds, while native retry continues and a later `open` returns it to green (needs the user to name the number). Impact: UX.
- **Q2** [NEEDS CLARIFICATION] PRD FR-15 asks for "daily change %", but the stream carries only `previous_price` (the previous tick) and no day-open or previous-close price, and no endpoint provides one. What should the daily change % be measured against? Options: (a) the first price received since page load (provisional default in FR-5.7); (b) the previous tick's `previous_price` (always tiny); (c) a new backend field for the session's starting price (a Sprint 1-2 change). Impact: scope and UX.
- **Q3** [NEEDS CLARIFICATION] Sprint 4 section 8 says "frontend watchlist add/remove UI (Sprint 5)", but US-11 and US-16 contain no add or remove criteria and the PRD epic EP-3 FRs read here do not show them either. Should add and remove controls be part of Sprint 5 (the sprint plan and stories would then need new criteria), or belong to another sprint? Nothing is built for this under Principle I until answered. Impact: scope.
- **A1** ASSUMPTION A ticker's flash colour comes from comparing the new `price` with the last price received for that ticker, not from `change_direction`, because the server resends the last quote (with its old `change_direction`) when a cycle has no new tick; if wrong (flash should follow `change_direction`), repeated events would re-flash falsely.
- **A2** ASSUMPTION The header re-fetches `GET /api/portfolio` every 2 seconds while mounted (a single named constant), because the PRD asks for "live" total value but gives no refresh rule and no push channel for portfolio data exists; if wrong, change the constant, or the user may prefer a different trigger (for example refetch when the stream delivers an event).
- **A3** ASSUMPTION Tablet width is referenced at 768px, because the PRD gives no pixel value; if wrong, only the review viewport in TC-5.23 changes.
- **A4** ASSUMPTION Display formats: prices with two decimals (`190.12`); money as `$` with thousands separators and two decimals (matching Sprint 3's error-message money format); change % with explicit sign and two decimals; because the PRD gives no formats; if wrong, only `format` helpers and the text oracles change.
- **A5** ASSUMPTION The panel lists every ticker present in the stream, because the panel has no other data source (there is no `GET /api/watchlist` call in scope). Sprint 2 streams watchlist tickers only while Sprint 4 FR-4.12 says open-position tickers outside the watchlist stay in the streamed union; if the backend streams non-watchlist tickers they would also show as rows; if wrong, a watchlist read endpoint is needed (product manager to reconcile Sprint 2 FR-2.15 with Sprint 4 FR-4.12).
- **A6** ASSUMPTION An invalid SSE event or element is silently ignored (no on-screen error), because the PRD gives no malformed-stream behaviour and a garbled event must not remove good data; if wrong, an error indicator would need a design.
- **A7** ASSUMPTION Pre-data and failure states: an empty-state message in the panel, `—` in the header, and keep-last-value after a failed portfolio fetch, because the PRD names none; if wrong, only the copy and these display rules change.
- **A8** ASSUMPTION Sparkline arrays are not capped, because FR-15 says "since page load" and no limit is given; if wrong (memory over a long session), a cap needs a stated size.
- **D1** DECISION Component layout in section 3.2 (provider and sparkline in the watchlist directory, dot in the header directory, header imports the provider hook) — keeps all files inside Touches; names may change.
- **D2** DECISION `data-testid`/`data-*` hooks in section 3.4 — gives tests stable oracles without relying on CSS class names (CSS modules hash them).
- **D3** DECISION Flash restart by remounting the price element through a changing React `key` plus a re-armed 500ms timeout — restarts the CSS animation reliably and leaves one flash element per ticker.
- **D4** DECISION Sparkline history is kept in the provider per ticker for the whole session even if the ticker leaves the rows, then reused if it returns — avoids a gap if a quote is briefly missing from one event.
- **D5** DECISION Sparkline is an inline SVG polyline drawn by hand, no charting library — keeps the dependency list unchanged (the main chart library choice belongs to Sprint 6).
- **D6** DECISION URLs are relative (`/api/stream/prices`, `/api/portfolio`) — the static export is served by the same FastAPI origin (ADR-002); local `next dev` proxying is out of scope.
- **D7** DECISION Test tooling assumed Vitest + React Testing Library + jsdom with a fake `EventSource`; verify against `frontend/package.json` and follow existing tooling if C1 resolves differently.

## 10. Coverage

`python3 .claude/agents/technical-product-manager/skills/tracing-spec-coverage/scripts/check_spec.py planning/specs/sprint-5.md --plan planning/sprint.md --sprint 5` -> `OK`. Status stays `draft` until C1, C2, Q1, Q2 and Q3 are answered.
