# Spec: Sprint 6 — Frontend Trading UI

**Track:** default  **Stories:** US-12, US-13, US-14, US-15, US-16b, US-16c  **Status:** ready
**Sources:** `planning/product-req-document(PRD).md` §5 (EP-3), §6 (FR-6, FR-12, FR-13, FR-14, FR-16 to FR-21b), §7 (NFR-6, NFR-12, NFR-14, NFR-15); `planning/sprint.md` Sprint 6; `planning/specs/sprint-3.md` (§3.1 to §3.3, EC-3.8, S3-F6 note); `planning/specs/sprint-5.md` (§3.3 provider, §3.4 hooks, §3.6, §3.7, FR-5.15, `WatchlistRow.tsx`, `page.tsx`); `agent-docs/idea.md` §2, §7, §8, §10, §12; constitution v1.0.0; user decisions 2026-10-10 (D8 to D11)
**Depends on:** Sprint 3 (`GET /api/portfolio`, `GET /api/portfolio/history`, `POST /api/portfolio/trade`), Sprint 5 (`PriceStreamProvider` / `usePriceStream()` with `quotes`, `history`, `baseline`; `Header`; `WatchlistPanel`; Vitest + React Testing Library tooling already in `frontend/package.json` and `frontend/vitest.config.*`; `frontend/app/page.tsx` wiring; `frontend/components/watchlist/WatchlistRow.tsx` with its remove control; `frontend/package.json` and `frontend/package-lock.json`)
**Touches:** `frontend/components/chart/**`, `frontend/components/heatmap/**`, `frontend/components/positions/**`, `frontend/components/tradebar/**`, `frontend/components/disclaimer/**`, `frontend/components/pnlchart/**`, `frontend/app/page.tsx` (wiring only, D8), `frontend/package.json` and `frontend/package-lock.json` (one charting library, D9), `frontend/components/watchlist/WatchlistRow.tsx` (select-on-click only, D10)

<!-- Status is "ready" only when section 9 has no open Q or C. -->

## 1. User scenarios

**Primary flow (US-12, study a ticker).** The trader clicks a ticker in the watchlist. The main chart shows that ticker's price over time (accumulated since page load from the live stream). Clicking another ticker replaces the chart's subject entirely; nothing of the previous ticker stays on it. Before any click the chart area says to select a ticker.

**Primary flow (US-13 and US-14, review holdings).** The trader looks at the heatmap and the positions table. Each open position is one rectangle whose area is its share of total portfolio value, green when its unrealized P&L is positive and red when negative. The table lists ticker, quantity, average cost, current price, unrealized P&L and % change, with P&L exactly as the backend reports it. With no positions the heatmap and table show empty states. After a full sell the row and the rectangle disappear.

**Primary flow (US-15, trade).** The trader types a ticker and a quantity and presses Buy or Sell. The order goes straight to the backend with no confirmation dialog and fills at the current price. On success the positions, heatmap and P&L chart update. If the backend refuses (not enough cash, selling more than held, unknown ticker, bad quantity), the trader sees the backend's message exactly as sent and nothing else on screen changes. Pressing a button twice quickly sends one order.

**Primary flow (US-16b, US-16c).** A small disclaimer saying money and trades are simulated and this is not financial advice is always on screen, never a dialog, and never has to be dismissed. A line chart plots total portfolio value over time from the stored snapshots.

**Alternate flows.** A failed portfolio or history refresh keeps the last good picture. A very long snapshot history still draws. A network failure on a trade shows a generic notice instead of a backend message.

## 2. Functional requirements

| ID | Requirement | Source |
|---|---|---|
| FR-6.1 | Clicking a ticker MUST select it as the main chart's subject and MUST replace the prior selection entirely (the chart shows only the newly selected ticker's series). End to end: a click on a `WatchlistRow` calls `useSelectedTicker().select(ticker)` (D10), and a click on that row's remove control MUST NOT select (D10) | PRD FR-16; US-12/1-2; D10 |
| FR-6.2 | The heatmap MUST render each open position as a rectangle sized by weight and colored by unrealized-P&L sign (green for positive, red for negative) | PRD FR-17; US-13/1-2 |
| FR-6.3 | The positions table MUST show per row: ticker, quantity, avg cost, current price, unrealized P&L and % change | PRD FR-19; US-14/1 |
| FR-6.4 | The heatmap and positions table MUST take their data from `GET /api/portfolio` (`positions[]`, `total_value`) | PRD FR-12; US-14/2 |
| FR-6.5 | The trade bar MUST provide a ticker input, a quantity input and separate Buy and Sell buttons, and MUST submit instantly with no confirmation dialog | PRD FR-20; US-15/1 |
| FR-6.6 | A Buy or Sell press MUST send `POST /api/portfolio/trade` with JSON `{ticker, quantity, side}` (`side` is `"buy"` or `"sell"`), a market order that the backend fills instantly | PRD FR-6; US-15/1 |
| FR-6.7 | When `POST /api/portfolio/trade` returns 400 `{"error": "<text>"}`, the trade bar MUST show `<text>` verbatim and MUST NOT change the positions, heatmap, P&L chart or any other UI state | PRD FR-14; US-15/2 |
| FR-6.8 | The UI MUST display a persistent, unobtrusive disclaimer that all money and trades are simulated and this is not financial advice | PRD FR-21b; US-16b/1 |
| FR-6.9 | The P&L chart MUST plot `total_value` against `recorded_at` from `GET /api/portfolio/history` as a line chart | PRD FR-18; US-16c/1 |
| FR-6.10 | The main chart MUST draw the selected ticker's price series from `usePriceStream().history[ticker]` (one point per valid stream event since page load, arrival order, no other source and no history endpoint) and MUST draw through `lightweight-charts` (canvas-based, idea.md §10 preferred), the single charting dependency added to `frontend/package.json` (D9), behind `chartAdapter.ts` | PRD FR-16; US-12/1, US-12/3; idea.md §10; A2, D1, D9 |
| FR-6.11 | Before any ticker is selected the main chart area MUST show an empty-state message and draw no series; selecting a ticker that has no stream points yet MUST show the chart with no series (no error) and the series MUST appear as events arrive | US-12/1; A3 |
| FR-6.12 | Each heatmap rectangle's area MUST equal `weight x container area`, where `weight = (quantity * current_price) / total_value` of its position, computed from the same `GET /api/portfolio` response; the cash share (1 minus the sum of weights) is left blank, not drawn; the container width and height are the measured size of the heatmap container after mount, with the fixed fallback `HEATMAP_FALLBACK_SIZE = 400 x 300` when the measured size is 0 (jsdom); the client MUST NOT use any other price source for the weight. When every tile is skipped (`total_value` 0, see EC-6.7) the heatmap MUST show `heatmap-empty` | PRD FR-17; US-13/1; Sprint 3 FR-3.1b |
| FR-6.13 | A position whose `unrealized_pnl` is exactly 0 MUST be drawn in a neutral colour, neither green nor red | PRD FR-17; A4 |
| FR-6.14 | Each heatmap rectangle MUST be labelled with its ticker | PRD FR-17; A4 |
| FR-6.15 | When `positions` is empty, the heatmap MUST show an empty-portfolio state and draw no rectangles | US-13/3 |
| FR-6.16 | Each positions-table cell for quantity, avg cost, current price and unrealized P&L MUST show the value returned by `GET /api/portfolio` unchanged (formatted only; the quantity display rounding of A18 is display-only formatting and is allowed); the client MUST NOT recompute `unrealized_pnl` | US-14/2; PRD FR-12 |
| FR-6.17 | The positions table `% change` column MUST be `(current_price - avg_cost) / avg_cost * 100`, shown with an explicit sign and two decimals, the sign decided after rounding so a value rounding to zero shows `+0.00%` (never `-0.00%`) | US-14/1; A5 |
| FR-6.18 | Money (avg cost, current price, unrealized P&L) MUST be shown as `$` plus thousands separators plus two decimals, negative P&L with a leading minus sign (for example `-$12.50`); a P&L that rounds to zero at two decimals (for example `-0.004`) is shown as `$0.00`, never `-$0.00`; quantity (`formatQuantity`) has no currency symbol, a thousands separator and at most 4 decimals with trailing zeros removed (`1000000` as `1,000,000`, `0.5` as `0.5`, `10.0` as `10`) | US-14/1; Sprint 5 FR-5.15 (same format); A6; A18 |
| FR-6.19 | A position absent from the latest successful `GET /api/portfolio` response (a full sell) MUST have no row in the table and no rectangle in the heatmap, and MUST NOT appear as a zero-quantity row | US-14/3 |
| FR-6.20 | The portfolio data shared by the heatmap, the positions table and the trade bar MUST be fetched on mount and re-fetched every `POSITIONS_POLL_MS = 2000` ms while mounted, and immediately after every successful trade. Stale-response rule: each request carries a sequence number (or `AbortController`); the provider MUST apply a response only if no response from a later-issued request has already been applied; a response that arrives late is therefore discarded, so a poll issued before a trade and answered after the post-trade refresh never overwrites the newer data, while responses that arrive in issue order are all applied however slow they are | PRD FR-12; US-14/2; Constitution IV; A7 |
| FR-6.21 | If a `GET /api/portfolio` refresh fails (network error or non-200), the heatmap and table MUST keep the last successful data and polling MUST continue; before any success they MUST show their empty state, not zeros or an error dialog | US-14/2; A8 |
| FR-6.22 | While a trade request is in flight, both Buy and Sell MUST be disabled and a further press MUST NOT send a second request, including two presses in the same tick before the disabled state renders; the buttons MUST be re-enabled when the request completes (success or failure) | US-15/3 |
| FR-6.23 | A 200 response is a success whatever its body (the trade executed; the body is not needed and an unparseable body is ignored). On a 200 the trade bar MUST clear both `tradebar-error` and `tradebar-notice`, clear the quantity input and trigger the immediate portfolio and history refresh (FR-6.20, FR-6.28); the ticker input MUST keep its value | US-15/1; A9 |
| FR-6.24 | On a failure with no backend `{error}` text (network error, or a non-200 response other than a 400 with an `error` key, for example a 404 or a 5xx, an unparseable body, or a 400 without an `error` key; a 200 is never a failure, FR-6.23) the trade bar MUST show the constant `TRADE_GENERIC_FAILURE = "Trade request failed. Please try again."` (exported from `frontend/components/tradebar/useTrade.ts`) in `tradebar-notice` and MUST NOT change any other UI state; the backend 400 text goes only to `tradebar-error`. At most one of `tradebar-error` and `tradebar-notice` is shown: the latest outcome wins (showing one removes the other), and a new submit clears both | US-15/2; A10 |
| FR-6.25 | The trade bar MUST NOT validate trades on the client: it MUST NOT check the ticker against any list, MUST NOT check cash, holdings or the sign or size of the quantity, and MUST NOT compose or translate an error message for a 400. The only inputs that send no request are an empty ticker (after trimming) and an empty quantity field (the input is `type="number"`, so non-numeric text cannot be entered) | Constitution II; US-15 | 
| FR-6.26 | The trade bar MUST trim surrounding whitespace and convert the ticker to uppercase before sending (D11); this is a transform, not a validation rule; no other transformation | Sprint 3 S3-F6 note; D11 |
| FR-6.27 | The trade bar, heatmap, positions table, main chart, P&L chart and disclaimer MUST NOT send any request other than `GET /api/portfolio`, `GET /api/portfolio/history` and `POST /api/portfolio/trade`, and MUST NOT persist anything in browser storage (localStorage, sessionStorage, cookies, IndexedDB; A16) | Constitution I, II; US-12 to US-16c; A16 |
| FR-6.28 | The P&L chart MUST fetch `GET /api/portfolio/history` on mount, again after every successful trade, and every `HISTORY_POLL_MS = 30000` ms while mounted; a failed fetch MUST keep the last drawn series; with no data (`[]` or never fetched) it MUST show an empty-state message | PRD FR-13, FR-18; US-16c/1; A11 |
| FR-6.29 | The P&L chart MUST draw the snapshots in the order returned (ascending `recorded_at`) and MUST NOT drop, sample or cap points | PRD FR-13, NFR-6; US-16c/2 |
| FR-6.30 | The disclaimer MUST render as static text with the copy `DISCLAIMER_TEXT = "Simulated money only. All trades are simulated and this is not financial advice."` (exported from `frontend/components/disclaimer/Disclaimer.tsx`), on every load, with no dismiss control and no dependency on any request or storage | PRD FR-21b; US-16b/1-4; A12 |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-6.1 | The table and heatmap MUST render only state from a completely received `GET /api/portfolio` response, replacing it as a whole; a response still in flight, failed or discarded (a stale response is one that arrives after a response from a later-issued request was applied; the rule is: apply a response only if no response from a later-issued request has already been applied, FR-6.20) MUST NOT produce a mixed or partial render, and post-trade state MUST show within the immediate refresh, never pre-trade state for a poll interval | Constitution IV; US-14 |
| NFR-6.2 | The trade bar MUST submit through `POST /api/portfolio/trade` only, the endpoint that calls Sprint 3's shared `validate_trade` path; no parallel client-side or alternative validation or execution path may exist | Constitution II; US-15 |
| NFR-6.3 | The disclaimer MUST stay visible and non-blocking: it MUST NOT be a modal or overlay, MUST NOT cover another control, MUST NOT be removable by user action, and MUST be in the same rendered page as the trade bar | PRD NFR-15; Constitution III; US-16b/2-3 |
| NFR-6.4 | The P&L chart MUST render correctly against an unbounded, unpruned snapshot series (no numeric cap; no sampling) | PRD NFR-6; US-16c/2; traces to PRD FR-13 |
| NFR-6.5 | All new components MUST be safe for Next.js static export: no `window`, `fetch`, `EventSource` or canvas access while prerendering; `lightweight-charts` runs only in the browser after mount | Sprint 1 FR-1.12; ADR-002; D5 |
| NFR-6.6 | On unmount every poll timer, in-flight-request callback and chart instance MUST be cleared or disposed, and no state update may happen after unmount | PRD NFR-7 (reliability); D6 |
| NFR-6.7 | The new components MUST stay functional at tablet widths (768px reference): no horizontal page scroll and no overlapping elements; phone widths are not a target and no WCAG level is claimed | PRD NFR-14, NFR-12; Sprint 5 A3 |

**Success criteria:**
- A click on any watchlist row puts exactly that ticker on the main chart; a second click replaces it; clicking a row's remove control removes it without selecting it.
- After a successful trade the table, heatmap and P&L chart reflect it within one second (immediate refresh), and a full sell leaves no trace of the position. A poll answered late never shows pre-trade state (FR-6.20).
- Every backend 400 on a trade is visible on screen character for character, and no failed trade changes any displayed number.
- Two quick presses send exactly one order.
- The disclaimer is on screen on every load and cannot be dismissed, and is rendered by `page.tsx` next to the trade bar.
- `npm run build` in `frontend/` passes with the new components wired into `page.tsx`, and the only `package.json` change is the one charting dependency.
- A snapshot series of 20,000 points draws without error (20,000 is a chosen test size, A17).

## 3. Interfaces and data

### 3.1 Inputs consumed (no backend change)

- `GET /api/portfolio` (Sprint 3 §3.2), 200: `{"cash_balance": 8100.0, "total_value": 10000.0, "positions": [{"ticker":"AAPL","quantity":10.0,"avg_cost":190.0,"current_price":190.0,"unrealized_pnl":0.0}]}`; positions sorted alphabetically by ticker; `[]` when empty.
- `GET /api/portfolio/history` (Sprint 3 §3.3), 200: `[{"total_value": 10000.0, "recorded_at": "2026-10-09T11:59:30.000Z"}, ...]`, ascending, `[]` when empty.
- `POST /api/portfolio/trade` (Sprint 3 §3.1) with `{"ticker":"AAPL","quantity":10,"side":"buy"}`: 200 `{"ticker","side","quantity","price","executed_at"}`; 400 `{"error": "<text>"}`; 500 `{"error": ...}` for a DB/IO failure (Sprint 3 EC-3.18).
- `usePriceStream()` from `frontend/components/watchlist/PriceStreamProvider.tsx` (Sprint 5 §3.3): `{status, quotes, history: Record<string, number[]>, baseline}`. Read-only; this sprint does not change it.

### 3.2 Files (D1; names may be adjusted, directories may not)

```
frontend/components/chart/
  SelectedTickerProvider.tsx  # 'use client'. context { selected: string | null; select(ticker: string): void }; useSelectedTicker()
  MainChart.tsx               # empty state or chart of usePriceStream().history[selected]
  chartAdapter.ts             # thin wrapper over the charting library (mocked in tests)
  chart.module.css
  __tests__/
frontend/components/heatmap/
  Heatmap.tsx                 # reads usePortfolioData(); tiles
  treemap.ts                  # layout(positions, total_value, width, height) -> rects, pure
  heatmap.module.css
  __tests__/
frontend/components/positions/
  PortfolioDataProvider.tsx   # 'use client'. fetch on mount + POSITIONS_POLL_MS poll; refresh()
  PositionsTable.tsx
  format.ts                   # formatMoney, formatQuantity, formatChangePct
  positions.module.css
  __tests__/
frontend/components/tradebar/
  TradeBar.tsx
  useTrade.ts                 # submit(side), inflight guard, error/notice, TRADE_GENERIC_FAILURE
  tradebar.module.css
  __tests__/
frontend/components/disclaimer/
  Disclaimer.tsx              # DISCLAIMER_TEXT
  disclaimer.module.css
  __tests__/
frontend/components/pnlchart/
  PnlChart.tsx                # fetch history, chart, HISTORY_POLL_MS
  pnlchart.module.css
  __tests__/
```

Constants: `POSITIONS_POLL_MS = 2000` (`PortfolioDataProvider.tsx`), `HISTORY_POLL_MS = 30000` (`PnlChart.tsx`), `TRADE_GENERIC_FAILURE`, `DISCLAIMER_TEXT`.

### 3.3 Contexts and hooks

```ts
interface PortfolioPosition { ticker: string; quantity: number; avg_cost: number; current_price: number; unrealized_pnl: number }
interface PortfolioData { cash_balance: number; total_value: number; positions: PortfolioPosition[] }
interface PortfolioDataState {
  data: PortfolioData | null;      // null until first success
  refresh(): Promise<void>;        // issues a request; stale responses discarded (FR-6.20)
  tradeCount: number;              // starts 0; incremented only by notifyTrade()
  notifyTrade(): void;             // called only by useTrade on the 200 path; increments tradeCount and calls refresh()
}
export function PortfolioDataProvider(props: { children: React.ReactNode }): JSX.Element;
export function usePortfolioData(): PortfolioDataState;

interface SelectedTickerState { selected: string | null; select(ticker: string): void }
export function SelectedTickerProvider(props: { children: React.ReactNode }): JSX.Element;
export function useSelectedTicker(): SelectedTickerState;

export function useTrade(): { submit(ticker: string, quantity: number, side: "buy" | "sell"): Promise<void>; inflight: boolean; error: string | null; notice: string | null };
```

`useTrade` calls `usePortfolioData().notifyTrade()` on a 200 only (never on a 400, a non-200 failure or a network error); `notifyTrade()` increments `tradeCount` and refreshes the portfolio, and `PnlChart` refetches history whenever `tradeCount` changes (D3).

### 3.4 DOM test hooks (D2)

- Chart: `main-chart` (container, `data-ticker="<TICKER>"` when selected), `main-chart-empty`. Click-to-select: the existing `WatchlistRow` root element (Sprint 5 test id) is clicked; the selected ticker shows as `main-chart` `data-ticker`.
- Heatmap: `heatmap-empty`; per position `heatmap-tile-<TICKER>` with `data-weight` (the fraction `(quantity*current_price)/total_value`, formatted with six decimals, for example `0.190000`), `data-pnl-sign="positive|negative|zero"`, `data-area` (computed rectangle area in px), and inline `data-color="green|red|neutral"`.
- Positions: `positions-empty`; per row `positions-row-<TICKER>` with cells `positions-qty-<T>`, `positions-avgcost-<T>`, `positions-price-<T>`, `positions-pnl-<T>`, `positions-pct-<T>`.
- Trade bar: `tradebar-ticker`, `tradebar-quantity`, `tradebar-buy`, `tradebar-sell`, `tradebar-error` (backend 400 text, verbatim), `tradebar-notice` (generic failure).
- Disclaimer: `disclaimer`.
- P&L chart: `pnl-chart` (`data-points="<N>"` = number of points handed to the chart), `pnl-chart-empty`.

### 3.5 Treemap layout (D4)

`layout(positions, totalValue, width, height)` returns one rect `{ticker, x, y, w, h}` per position. One rule: each rect's area equals `weight x (width x height)`, with `weight = quantity * current_price / total_value`; rects do not overlap and stay inside the container; because the weights sum to less than 1 (cash is part of `total_value`), the remainder is left blank and not drawn. `Heatmap.tsx` takes `width` and `height` from the measured container after mount (ResizeObserver or `getBoundingClientRect`), falling back to `HEATMAP_FALLBACK_SIZE = 400 x 300` when either is 0 (jsdom), and tests use that fallback. A tile with a skipped position (EC-6.7) is omitted; if every tile is skipped the heatmap shows `heatmap-empty`.

### 3.6 Wiring

- `frontend/app/page.tsx` (D8, wiring only): inside the existing `PriceStreamProvider`, wrap the page content in `SelectedTickerProvider` and `PortfolioDataProvider`; place `MainChart`, `Heatmap`, `PositionsTable`, `TradeBar`, `PnlChart` and `Disclaimer` in the page layout, with `Disclaimer` in the same rendered page as `TradeBar`. No other change to `page.tsx` (no new logic, no new data fetching, Sprint 5 elements and their order kept).
- `frontend/components/watchlist/WatchlistRow.tsx` (D10, select-on-click only): the row root gets an `onClick` calling `useSelectedTicker().select(ticker)`; the remove control's click handler calls `event.stopPropagation()` so removing a ticker does not select it. No other change; all of Sprint 5's own tests (every test file Sprint 5 creates, including `frontend/components/watchlist/__tests__/**`) MUST keep passing unmodified, and rendering `WatchlistRow` without a `SelectedTickerProvider` MUST NOT throw (`useSelectedTicker()` returns a no-op `select` outside a provider, so those tests need no provider).
- `frontend/package.json` and `frontend/package-lock.json` (D9): add `lightweight-charts` to `dependencies` and its lockfile entries; no other dependency, script or version change.

## 4. Acceptance criteria

| ID | Refines | Given / When / Then | Covers |
|---|---|---|---|
| AC-6.1 | US-12/1 | Given a `SelectedTickerProvider` and a history of AAPL points, when `select("AAPL")` is called, then `main-chart` has `data-ticker="AAPL"` and the chart adapter was given exactly the AAPL series | FR-6.1, FR-6.10 |
| AC-6.2 | US-12/2 | Given AAPL is selected, when `select("MSFT")` is called, then `data-ticker="MSFT"`, the adapter's series is the MSFT series only and no AAPL point remains | FR-6.1 |
| AC-6.3 | US-12/3 | Given the chart adapter module, when inspected, then every non-relative import (specifier not starting with `.` or `/`) in `chartAdapter.ts` is `lightweight-charts` or `react`, so no other charting package is used | FR-6.10 |
| AC-6.4 | US-12/1 | Given nothing is selected, when the chart renders, then `main-chart-empty` is shown and no series is drawn; when a ticker with no points is selected, then the chart shows with no series and no error | FR-6.11 |
| AC-6.5 | US-13/1 | Given positions AAPL (10 x 190 = 1900) and MSFT (5 x 400 = 2000) and `total_value` 10000, when the heatmap renders, then the MSFT/AAPL tile `data-area` ratio is 2000/1900 within 1e-6, each tile's area divided by the container area (400 x 300 fallback) equals its weight, and `data-weight` is `0.190000` (AAPL) and `0.200000` (MSFT) | FR-6.2, FR-6.12 |
| AC-6.6 | US-13/2 | Given one position with positive, one with negative and one with zero `unrealized_pnl`, when the heatmap renders, then the tiles are `data-color` green, red and neutral | FR-6.2, FR-6.13 |
| AC-6.7 | US-13/3 | Given `positions: []`, when the heatmap renders, then `heatmap-empty` is shown and no `heatmap-tile-*` exists | FR-6.15 |
| AC-6.8 | US-14/1 | Given a position AAPL qty 10, avg cost 190, price 200, P&L 100, when the table renders, then the row has ticker `AAPL`, quantity `10`, `$190.00`, `$200.00`, `$100.00` and `+5.26%` | FR-6.3, FR-6.17, FR-6.18 |
| AC-6.9 | US-14/2 | Given a response whose `unrealized_pnl` (123.45) differs from `(current_price - avg_cost) * quantity`, when the table renders, then the P&L cell shows `$123.45`, the backend value | FR-6.4, FR-6.16 |
| AC-6.10 | US-14/3 | Given a table showing AAPL and MSFT, when the next response lacks MSFT, then `positions-row-MSFT` and `heatmap-tile-MSFT` are gone and no zero-quantity row exists | FR-6.19 |
| AC-6.11 | US-14/2 | Given the data provider is mounted, when `POSITIONS_POLL_MS` elapses, then `GET /api/portfolio` is requested again and the table and heatmap show the new values | FR-6.20 |
| AC-6.12 | US-15/1 | Given the trade bar, when it renders, then it has a ticker input, a quantity input and separate Buy and Sell buttons and no confirmation dialog appears after pressing Buy | FR-6.5 |
| AC-6.13 | US-15/1 | Given ticker `aapl` and quantity `10`, when Buy is pressed, then exactly one `POST /api/portfolio/trade` is sent with body `{"ticker":"AAPL","quantity":10,"side":"buy"}` and Sell sends the same body with `"side":"sell"` | FR-6.6, FR-6.26 |
| AC-6.14 | US-15/2 | Given the backend returns 400 `{"error":"Insufficient cash: requires $12,500.00, have $10,000.00"}`, when the response arrives, then `tradebar-error` shows that text exactly and the table, heatmap and P&L chart data are unchanged and no refresh was triggered | FR-6.7, FR-6.25 |
| AC-6.15 | US-15/2 | Given 400 responses for an over-sell and for an unknown ticker, when each arrives, then each backend text is shown verbatim and not re-worded | FR-6.7 |
| AC-6.16 | US-15/3 | Given a trade request is pending, when Buy and Sell are pressed again, then both are disabled and no second request is sent; after the response both are enabled | FR-6.22 |
| AC-6.17 | US-15/1 | Given a 200 response, when it arrives, then the quantity input is empty, no error is shown, and `GET /api/portfolio` and `GET /api/portfolio/history` are requested immediately | FR-6.23, FR-6.20, FR-6.28 |
| AC-6.18 | US-15/2 | Given a network error or a 500, when it arrives, then `tradebar-notice` shows `TRADE_GENERIC_FAILURE`, `tradebar-error` is absent and nothing else changes | FR-6.24 |
| AC-6.19 | US-15/1 | Given an empty ticker or an empty quantity, when Buy is pressed, then no request is sent | FR-6.25 |
| AC-6.20 | US-16b/1 | Given the page renders, when inspected, then `disclaimer` contains `DISCLAIMER_TEXT` on first render with no request made | FR-6.8, FR-6.30 |
| AC-6.21 | US-16b/2-3 | Given the disclaimer is shown, when the trader interacts with the trade bar, selects tickers and presses every control, then the disclaimer stays in the DOM, has no dismiss control and is not a modal or overlay | FR-6.30, NFR-6.3 |
| AC-6.22 | US-16b/4 | Given a fresh mount (page refresh) with browser storage empty, when the disclaimer renders, then it is present; it reads no storage and no endpoint | FR-6.30 |
| AC-6.23 | US-16c/1 | Given history `[{10000, t1}, {10050, t2}]`, when the chart renders, then `pnl-chart` has `data-points="2"` and the adapter receives `total_value` against `recorded_at` in that order | FR-6.9, FR-6.29 |
| AC-6.24 | US-16c/2 | Given a series of 20,000 snapshots, when the chart renders, then `data-points="20000"`, nothing is sampled and no error is thrown | FR-6.29, NFR-6.4 |
| AC-6.25 | US-16c/1 | Given `[]`, when the chart renders, then `pnl-chart-empty` is shown | FR-6.28 |
| AC-6.26 | US-12/1 | Given the page tree (`SelectedTickerProvider`, stubbed stream, `MainChart`, `WatchlistPanel` rows), when the trader clicks the AAPL row and then the MSFT row, then `main-chart` shows `data-ticker="AAPL"` then `"MSFT"` with the MSFT series only | FR-6.1 |
| AC-6.27 | US-12/1 | Given a watchlist row, when its remove control is clicked, then the ticker is removed as in Sprint 5 and `main-chart` selection is unchanged (not selected) | FR-6.1 |
| AC-6.28 | US-16b/1 | Given `frontend/app/page.tsx` rendered, when inspected, then `main-chart` (or `main-chart-empty`), `heatmap-empty` (or `heatmap-tile-*`), `positions-empty` (or `positions-row-*`), `tradebar-*`, `pnl-chart` and `disclaimer` are all in the one rendered page, inside `PriceStreamProvider`, `SelectedTickerProvider` and `PortfolioDataProvider`, and Sprint 5's header and watchlist are still present | FR-6.1, FR-6.8, NFR-6.3 |
| AC-6.29 | US-12/3 | Given the Sprint 6 change set, when `frontend/package.json` and `frontend/package-lock.json` are compared with Sprint 5's, then the only added dependency is `lightweight-charts` and nothing else changed | FR-6.10 |

## 5. Edge cases

| ID | Category | Condition | Expected behaviour | Source |
|---|---|---|---|---|
| EC-6.1 | Empty state | Fresh portfolio: `positions: []`, `total_value == cash_balance` | Heatmap and table show empty states, no tiles or rows, no error | FR-6.15, FR-6.21; Sprint 3 EC-3.16 |
| EC-6.2 | Empty state | `GET /api/portfolio` has never succeeded | Heatmap and table show empty states, not zeros or errors; polling continues | FR-6.21 |
| EC-6.3 | Error state | A later `GET /api/portfolio` refresh fails or returns non-200 | Last good table and heatmap stay; polling continues | FR-6.21, NFR-6.1 |
| EC-6.4 | State consistency | A refresh response is still in flight when the previous data is shown | Old data stays until the whole new response arrives, then replaces it at once; no tile or row mixes old and new values | NFR-6.1 |
| EC-6.5 | State change | Full sell removes a position | Row and tile gone after the next successful response; no zero-quantity row | FR-6.19 |
| EC-6.6 | Boundary | A single open position | Heatmap draws one tile; weight is its share of `total_value` (less than 1 because cash is part of the total) | FR-6.12 |
| EC-6.7 | Boundary | `total_value` is 0 or a position has quantity 0 or `avg_cost` 0 (should not occur) | No exception and no `NaN` or `Infinity` shown: the affected tile is skipped and `% change` shows `—`; when `total_value` is 0 every tile is skipped and the heatmap shows `heatmap-empty` | FR-6.12, FR-6.17; A13 |
| EC-6.8 | Boundary | Tiny weight (for example 0.01 of total) | The tile is still drawn at its proportional area; the label may be clipped but the tile stays | FR-6.12, FR-6.14 |
| EC-6.9 | Boundary | `unrealized_pnl` is negative, zero, or a tiny negative that rounds to zero (for example `-0.004`); `% change` is a tiny negative that rounds to `-0.00%` | Negative money shown with a leading minus; a P&L rounding to zero shows `$0.00` (never `-$0.00`); `% change` rounding to zero shows `+0.00%` | FR-6.17, FR-6.18 |
| EC-6.10 | Boundary | Very long ticker or large quantity (for example 1,000,000 shares) | Cells show thousands-separated numbers without breaking the 768px layout | FR-6.18, NFR-6.7 |
| EC-6.11 | Empty state | No ticker selected; selected ticker has no points yet | Empty-state message; chart with no series, series appears as events arrive | FR-6.11 |
| EC-6.12 | State change | Selected ticker is removed from the watchlist (remove control pressed, which does not select) | The chart keeps showing the selected ticker from stream history (the stream may still carry it); no crash | FR-6.1; A3; D10 |
| EC-6.13 | Concurrency | Buy then Sell pressed in the same tick | Only the first request is sent | FR-6.22 |
| EC-6.14 | Concurrency | Trade completes while the 2000 ms poll is in flight | The post-trade refresh is requested immediately. Rule: apply a response only if no response from a later-issued request has already been applied. Responses in issue order: both applied whole, the pre-trade data is rendered first, then the post-trade data replaces it, final state is the later one. Reversed order (the pre-trade poll answers after the post-trade refresh): the older response is discarded and the post-trade state stays; pre-trade state is never shown after the refresh response | NFR-6.1, FR-6.20 |
| EC-6.15 | Input boundary | Lowercase or padded ticker (` aapl `) | Sent as `AAPL` per D11 | FR-6.26 |
| EC-6.16 | Input boundary | Quantity `0`, negative, or fractional (`0.5`) | Sent unchanged; the backend decides (Sprint 3 pinned messages); its 400 text is shown verbatim | FR-6.25, FR-6.7 |
| EC-6.17 | Input boundary | Ticker unknown to the backend (`ZZZZ`) | Backend 400 shown verbatim; no row added | FR-6.7 |
| EC-6.18 | Error state | Trade fails with a network error, or a non-200 response that is a 5xx or has a non-JSON body | `TRADE_GENERIC_FAILURE` in `tradebar-notice`; buttons re-enabled; no other state change | FR-6.24, FR-6.22 |
| EC-6.19 | Error state | Backend 400 with no `error` key | Treated as no backend text: `TRADE_GENERIC_FAILURE` | FR-6.24; A10 |
| EC-6.20 | Error state | `GET /api/portfolio/history` fails | Last series stays; empty state if none; no crash | FR-6.28 |
| EC-6.21 | Boundary | 20,000-point snapshot series | All points drawn, no sampling | FR-6.29, NFR-6.4 |
| EC-6.22 | Boundary | History with a single point, or two points with equal `recorded_at` | Chart renders without error (a single point draws no line) | FR-6.9; A14 |
| EC-6.23 | State consistency | Unmount with a poll, a pending request or a chart instance alive | Timers cleared, chart disposed, no state update afterwards | NFR-6.6 |
| EC-6.24 | State consistency | Static-export prerender (`npm run build`) | Build passes; no browser API or canvas touched at render time | NFR-6.5 |
| EC-6.25 | Concurrency | Page loaded while the stream is still connecting | Main chart empty-state before selection; disclaimer present from first render | FR-6.8, FR-6.11 |
| EC-6.26 | Error state | `POST /api/portfolio/trade` returns 200 with an unparseable or empty body | Treated as success (the trade executed): errors and notices cleared, quantity cleared, immediate portfolio and history refresh, `tradeCount` incremented; no `TRADE_GENERIC_FAILURE` | FR-6.23 |
| EC-6.27 | State change | A 400 is shown, then the next submit fails with a network error (and the reverse) | Only the latest outcome is visible: first `tradebar-error` alone, then `tradebar-notice` alone; a new submit clears both; a 200 clears both | FR-6.23, FR-6.24 |

## 6. Test cases

Frontend tests are component tests (Vitest, React Testing Library, jsdom) using the tooling Sprint 5 created (not re-created here), `vi.useFakeTimers()`, a mocked `fetch` and `vi.mock` of `chartAdapter.ts` (jsdom has no canvas). `PriceStreamProvider` is replaced by a stub that supplies a fixed `usePriceStream()` value where only history is needed. Every test that renders a component using portfolio data mocks `GET /api/portfolio` and every test that renders `PnlChart` mocks `GET /api/portfolio/history`, so no real network call is made. Error-text oracles in trade tests are fixed literals taken from Sprint 3's pinned strings only as documentation; the 400 tests feed an arbitrary mock text and assert it is shown unchanged.

| ID | Type | File | Input / steps | Expected | Covers |
|---|---|---|---|---|---|
| TC-6.1 | unit | `frontend/components/chart/__tests__/MainChart.test.tsx` | Render `MainChart` under `SelectedTickerProvider` with history `{AAPL:[190,191], MSFT:[400]}`; call `select("AAPL")` then `select("MSFT")` | After AAPL: `data-ticker="AAPL"`, adapter series `[190,191]`; after MSFT: `data-ticker="MSFT"`, series `[400]`, no 190 or 191 anywhere in the adapter's last call | FR-6.1, FR-6.10, AC-6.1, AC-6.2 |
| TC-6.2 | unit | same | Render with no selection; then `select("NVDA")` with no history for NVDA; then history gains `[1]` | `main-chart-empty` first; then chart shown with an empty series and no error; then series `[1]` | FR-6.11, AC-6.4, EC-6.11 |
| TC-6.3 | unit | `frontend/components/chart/__tests__/chartAdapter.test.ts` | Read `chartAdapter.ts` source text; collect every import specifier not starting with `.` or `/` | Each is `lightweight-charts` or `react`, and `lightweight-charts` is imported | FR-6.10, AC-6.3 |
| TC-6.4 | unit | `frontend/components/chart/__tests__/SelectedTickerProvider.test.tsx` | Render a consumer; call `select("AAPL")`, `select("MSFT")`; then render `MainChart` with a watchlist that no longer lists AAPL and select AAPL | `selected` is `"AAPL"` then `"MSFT"`, `null` initially; chart still shows AAPL's stream history, no throw | FR-6.1, EC-6.12 |
| TC-6.5 | unit | `frontend/components/heatmap/__tests__/treemap.test.ts` | `layout` with AAPL (qty 10, price 190), MSFT (qty 5, price 400), `totalValue` 10000, 400x300 | Two rects inside 400x300, non-overlapping; `area(MSFT)/area(AAPL)` equals `2000/1900` within 1e-6; each `area / (400*300)` equals its weight (`0.19`, `0.2`) within 1e-6, so the remainder is blank; a single position yields one rect; `total_value` 0 yields no rects | FR-6.12, AC-6.5, EC-6.6 |
| TC-6.6 | unit | `frontend/components/heatmap/__tests__/Heatmap.test.tsx` | Mock portfolio with AAPL (P&L +50), MSFT (P&L -20), NVDA (P&L 0); render in `PortfolioDataProvider`; flush | `heatmap-tile-AAPL` `data-color="green"`, MSFT `red`, NVDA `neutral`; each tile labelled with its ticker; `data-weight` values equal `qty*price/total_value` to six decimals (`0.190000`, `0.200000`); with AAPL (10 x 190) and MSFT (5 x 400) at `total_value` 10000 in the 400x300 fallback, `data-area(MSFT)/data-area(AAPL)` equals `2000/1900` within 1e-6 and `data-area / 120000` equals `data-weight` | FR-6.2, FR-6.13, FR-6.14, FR-6.12, AC-6.5, AC-6.6 |
| TC-6.7 | unit | same | Mock `positions: []`; also `total_value` 0 with a zero-quantity position | `heatmap-empty` for the first and no `heatmap-tile-*`; second case throws nothing, no `NaN` text anywhere, no `heatmap-tile-*`, and `heatmap-empty` is shown (every tile skipped) | FR-6.15, AC-6.7, EC-6.1, EC-6.7 |
| TC-6.8 | unit | `frontend/components/positions/__tests__/PositionsTable.test.tsx` | Mock AAPL qty 10, avg 190, price 200, P&L 100; flush | Cells: `AAPL`, `10`, `$190.00`, `$200.00`, `$100.00`, `+5.26%`; the six columns are present | FR-6.3, FR-6.17, FR-6.18, AC-6.8 |
| TC-6.9 | unit | same | Mock a position whose `unrealized_pnl` is 123.45 but `(price-avg)*qty` is 100; and a loss of -12.5 | P&L cells `$123.45` and `-$12.50`; no recomputed value shown | FR-6.16, FR-6.4, AC-6.9, EC-6.9 |
| TC-6.10 | unit | same | First response AAPL+MSFT; next poll response AAPL only | After the second response `positions-row-MSFT` and `heatmap-tile-MSFT` are absent; AAPL row unchanged; no zero-quantity row | FR-6.19, AC-6.10, EC-6.5 |
| TC-6.11 | unit | `frontend/components/positions/__tests__/PortfolioDataProvider.test.tsx` | Fake timers; mock responses 1 then 2; flush; advance 1999 ms; advance 1 ms | 1 call after mount and at 1999 ms; 2 calls at 2000 ms and the new values shown; a third call only at 4000 ms | FR-6.20, AC-6.11 |
| TC-6.12 | unit | same | Response 1 ok; response 2 rejects; response 3 returns 500; before any success: first fetch rejects | Last good data stays through failures and polling continues; before any success `data` is null and the table and heatmap show their empty states | FR-6.21, EC-6.2, EC-6.3 |
| TC-6.13 | unit | same | Hold the 2nd response pending while the 1st data is shown, then resolve it | The rendered data is the 1st until the 2nd resolves, then the 2nd as a whole | NFR-6.1, EC-6.4 |
| TC-6.14 | unit | same | Render provider, table and trade bar; a poll P1 (pre-trade data) is pending; a trade 200 arrives and `refresh` R2 (post-trade data) is issued. Case A: P1 then R2 resolve in issue order, with a render check between them. Case B: R2 resolves first, then P1 (reversed) | A refresh was requested right after the 200. A: the pre-trade data (P1) is rendered when P1 resolves, then the post-trade data (R2) replaces it when R2 resolves; final state equals R2. B: the table shows the post-trade data when R2 resolves and still shows it after P1 resolves (P1 discarded, no pre-trade flash) | FR-6.20, NFR-6.1, EC-6.14 |
| TC-6.15 | unit | `frontend/components/tradebar/__tests__/TradeBar.test.tsx` | Render `TradeBar`; query controls; type `aapl`, `10`; click Buy (mock 200) then Sell (mock 200) | Controls present; no dialog; two `POST /api/portfolio/trade` calls with bodies `{"ticker":"AAPL","quantity":10,"side":"buy"}` and `{"ticker":"AAPL","quantity":10,"side":"sell"}` | FR-6.5, FR-6.6, FR-6.26, AC-6.12, AC-6.13, EC-6.15 |
| TC-6.16 | unit | same | Mock 400 `{"error":"E-1 text"}` for Buy; positions shown beforehand | `tradebar-error` text is exactly `E-1 text`; table and heatmap DOM unchanged; no extra `GET /api/portfolio`; quantity input keeps its value | FR-6.7, AC-6.14 |
| TC-6.17 | unit | same | 400 bodies for an over-sell (`"S-1"`) and an unknown ticker (`"U-1"`), one after the other | Each shown verbatim, the old one replaced | FR-6.7, AC-6.15, EC-6.17 |
| TC-6.18 | unit | same | Pending POST; click Buy, Buy, Sell in the same tick | `fetch` for POST called once; both buttons `disabled` while pending; enabled again after resolve (success and failure variants) | FR-6.22, AC-6.16, EC-6.13 |
| TC-6.19 | unit | same | Render `TradeBar` and `PnlChart` (history mocked) inside `PortfolioDataProvider` with the Sprint 6 `fetch` mock; mock 200 after an earlier error; spy on `fetch`; read `tradeCount` through a consumer | Error and notice cleared; quantity input empty and ticker input keeps its value; `GET /api/portfolio` and `GET /api/portfolio/history` (observed through `PnlChart`) requested right after; `tradeCount` went from 0 to 1. After a 400 and after a network error `tradeCount` stays 0 and no history refetch happens | FR-6.23, AC-6.17 |
| TC-6.20 | unit | same | POST rejects (network); POST returns 500 with JSON body; POST returns 400 with no `error`; POST returns 500 with an unparseable body; POST returns 200 with an unparseable body; then 400 `{"error":"E-2"}` followed by a network rejection, and the reverse | Rejection, 500 (JSON and unparseable) and error-less 400: `tradebar-notice` text equals `TRADE_GENERIC_FAILURE`, `tradebar-error` absent, other UI unchanged; buttons re-enabled. 200 with unparseable body: success (no notice, no error, quantity cleared, immediate refreshes, `tradeCount` +1). 400 then network failure: only `tradebar-notice` shown; network failure then 400: only `tradebar-error` shown; a new submit clears both before its result | FR-6.23, FR-6.24, AC-6.18, EC-6.18, EC-6.19, EC-6.26, EC-6.27 |
| TC-6.21 | unit | same | Empty ticker + qty; ticker + empty qty; `   ` ticker; then quantities `0`, `-3`, `0.5` with ticker `AAPL` | First three: no request. Last three: each sent unchanged with no client message and the backend's mocked 400 text shown | FR-6.25, AC-6.19, EC-6.16 |
| TC-6.22 | unit | same | Render `TradeBar`, `Heatmap`, `PositionsTable`, `MainChart`, `PnlChart` and `Disclaimer` together under `SelectedTickerProvider`, `PortfolioDataProvider` and a stubbed `PriceStreamProvider`; run the full interaction set (select, trades of every outcome, timers advanced past both polls); spy on `fetch`, `Storage.prototype.setItem`, `document.cookie` setter and `indexedDB.open` | Every `fetch` call is `GET /api/portfolio`, `GET /api/portfolio/history` or `POST /api/portfolio/trade`; none contains `watchlist`, `chat`, `stream`; no storage, cookie or IndexedDB write | FR-6.27, NFR-6.2 |
| TC-6.23 | review | `frontend/components/tradebar/useTrade.ts` | Review check: search the tradebar directory for ticker lists, cash/holdings comparisons, quantity sign checks and message strings other than `TRADE_GENERIC_FAILURE` | None found; the only network call is `POST /api/portfolio/trade` | FR-6.25, NFR-6.2 |
| TC-6.24 | unit | `frontend/components/disclaimer/__tests__/Disclaimer.test.tsx` | Render `Disclaimer`; spy on `fetch`, `Storage.prototype` getItem/setItem; look for buttons | `disclaimer` text equals `DISCLAIMER_TEXT`; no `fetch`, no storage access, no button, no `role="dialog"`/`aria-modal` | FR-6.8, FR-6.30, NFR-6.3, AC-6.20, AC-6.22 |
| TC-6.25 | unit | same | Render `Disclaimer` beside `TradeBar` and `MainChart` stubs; perform trade clicks, selections; re-render (simulated refresh) | `disclaimer` present throughout and after re-render; no dismiss control | FR-6.30, NFR-6.3, AC-6.21 |
| TC-6.26 | unit | `frontend/components/disclaimer/__tests__/disclaimer-css.test.ts` | Read `disclaimer.module.css` | No `position: fixed` covering the viewport, no `z-index` overlay rule, no `pointer-events` blocking rule | FR-6.30, NFR-6.3, AC-6.21 |
| TC-6.27 | unit | `frontend/components/pnlchart/__tests__/PnlChart.test.tsx` | Mock history `[{10000,t1},{10050,t2}]`; render; flush | `pnl-chart` `data-points="2"`; adapter called with values `[10000,10050]` against `[t1,t2]` in order | FR-6.9, FR-6.29, AC-6.23 |
| TC-6.28 | unit | same | Mock history of 20,000 generated snapshots | `data-points="20000"`, adapter received 20,000 points, no throw | FR-6.29, NFR-6.4, AC-6.24, EC-6.21 |
| TC-6.29 | unit | same | Mock `[]`; then a mount where the first fetch rejects; then fetch ok followed by a rejected refetch | `pnl-chart-empty` for `[]` and for never-succeeded; after the rejected refetch the previous series stays | FR-6.28, AC-6.25, EC-6.20 |
| TC-6.30 | unit | same | Fake timers; advance 29999 ms then 1 ms; also a successful trade via `notifyTrade()` (shared `tradeCount`) | Fetch count 1 at 29999 ms and 2 at 30000 ms (`HISTORY_POLL_MS`); an immediate extra fetch after the trade | FR-6.28, AC-6.17 |
| TC-6.31 | unit | same | History with one point; history with two equal `recorded_at` | Renders, no throw | EC-6.22 |
| TC-6.32 | unit | `frontend/components/positions/__tests__/format.test.ts` | `formatMoney(1234.5)`, `formatMoney(-12.5)`, `formatMoney(-0.004)`, `formatMoney(0)`, `formatQuantity(1000000)`, `formatQuantity(0.5)`, `formatQuantity(10)`, `formatQuantity(1.23456)`, `formatChangePct` for (200,190), (99.9996,100), (0 `avg_cost`) | `$1,234.50`, `-$12.50`, `$0.00`, `$0.00`, `1,000,000`, `0.5`, `10`, `1.2346`, `+5.26%`, `+0.00%`, `—` | FR-6.17, FR-6.18, EC-6.7, EC-6.9, EC-6.10 |
| TC-6.33 | unit | `frontend/components/positions/__tests__/PortfolioDataProvider.test.tsx` | Render all Sprint 6 components, `unmount()` with a pending poll, pending fetch and chart instance, then resolve the fetch | `vi.getTimerCount()` is 0; adapter `dispose` called; `console.error` not called | NFR-6.6, EC-6.23 |
| TC-6.34 | integration | `frontend/components/disclaimer/__tests__/static-export.test.ts` | Delete `frontend/out/`, run `npm run build` in `frontend/` with a 120000 ms timeout | Exit 0 with the new components wired into `frontend/app/page.tsx`; `frontend/out/index.html` exists and contains the `disclaimer` test id text `DISCLAIMER_TEXT`; no `window is not defined` or `canvas` error in the output | NFR-6.5, EC-6.24, EC-6.25, AC-6.28 |
| TC-6.35 | unit | `frontend/components/positions/__tests__/layout-css.test.ts` | Read the `*.module.css` of the six directories | No `width`/`min-width` above the 768px equivalent (same rules as Sprint 5 TC-5.28), no `overflow-x: scroll`, containers use `flex-wrap` or `grid` with `minmax`/percent | FR-6.2, FR-6.3, NFR-6.7, EC-6.10 |
| TC-6.36 | review | the six `*.module.css` files (manual, 768px viewport, the built page from TC-6.34) | Load the page at 768px | All six panels and the trade bar fully visible, no horizontal scrollbar, no overlap, disclaimer visible; Sprint 10 has no layout scenario | FR-6.8, NFR-6.7 |
| TC-6.37 | unit | `frontend/components/heatmap/__tests__/Heatmap.test.tsx` | Mock a single position with a small weight (0.01) and a 1,000,000-share position | Both drawn at proportional area; no throw | EC-6.6, EC-6.8, EC-6.10 |
| TC-6.38 | unit | `frontend/components/chart/__tests__/watchlist-select.test.tsx` | Render `WatchlistPanel` (Sprint 5 component, stubbed `PriceStreamProvider`, mocked watchlist fetch with AAPL and MSFT) and `MainChart` under `SelectedTickerProvider`; click the AAPL row, then the MSFT row; also render a bare `WatchlistRow` with no `SelectedTickerProvider` and click it | `data-ticker` is `AAPL` then `MSFT`, adapter series is the MSFT series only; the bare row click throws nothing | FR-6.1, AC-6.26, D10 |
| TC-6.39 | unit | same | Same tree; click the AAPL row's remove control (mocked `DELETE` succeeds); also with MSFT already selected | The remove request is issued as in Sprint 5; `main-chart` `data-ticker` unchanged (still empty state when nothing was selected, still `MSFT` when MSFT was selected); the row click handler is not called | FR-6.1, AC-6.27, EC-6.12 |
| TC-6.40 | unit | `frontend/components/disclaimer/__tests__/page-wiring.test.tsx` | Render the default export of `frontend/app/page.tsx` with `fetch` mocked (portfolio, history, watchlist), `EventSource` stubbed and `chartAdapter` mocked via `vi.mock` (jsdom has no canvas) | `main-chart-empty`, `heatmap-empty` (or tiles), `positions-empty` (or rows), `tradebar-ticker`, `pnl-chart-empty` (or `pnl-chart`), `disclaimer` (with `DISCLAIMER_TEXT`), plus the Sprint 5 header and watchlist panel are all present; clicking a watchlist row then sets `main-chart` `data-ticker`; a trade 200 refreshes the table without a reload | FR-6.1, FR-6.8, AC-6.28, NFR-6.3 |
| TC-6.41 | unit | `frontend/components/chart/__tests__/package-deps.test.ts` | Read `frontend/package.json`; compare the keys of `dependencies`, `devDependencies` and `scripts` with the baseline read from the repository's pre-change `frontend/package.json` (git HEAD at the start of the Sprint 6 branch, e.g. via `git show`), not a hard-coded literal | `lightweight-charts` is in `dependencies`; `recharts` is absent; the only key not in the baseline is `lightweight-charts`; `package-lock.json` has a `node_modules/lightweight-charts` entry | FR-6.10, AC-6.29, D9 |
| TC-6.42 | integration | All Sprint 5 tests (the existing suite, every test file Sprint 5 creates) | Run `npm test` in `frontend/` after the `WatchlistRow.tsx`, `page.tsx` and `package.json` edits, with no change to Sprint 5 test files | Every Sprint 5 test still passes | FR-6.1, AC-6.28, D8, D10 |

## 7. Constitution and non-functional checks

| Principle / NFR | How this sprint meets it | Verified by |
|---|---|---|
| I. Fixed v1 Scope, No Silent Expansion | Only the six PRD items of EP-3 (FR-16 to FR-19, FR-20, FR-21b) are built; no new endpoint, no limit orders, no shorting, no analytics; the three Touches additions (`page.tsx`, `package.json`, `WatchlistRow.tsx`) are user-approved and limited to wiring, one dependency and select-on-click (D8 to D10) | TC-6.22, TC-6.41, TC-6.42 |
| II. One Shared Validation Path | The trade bar sends only `POST /api/portfolio/trade` and performs no validation; backend 400 text is shown verbatim; ticker trim and uppercase (D11) is a transform, not a rule | TC-6.16, TC-6.17, TC-6.21, TC-6.22, TC-6.23 |
| III. Simulated Money, Honest Framing | Persistent non-blocking disclaimer; no UI copy in this sprint presents the product as real trading or advice | TC-6.24, TC-6.25, TC-6.26; review check of UI strings |
| IV. Data Integrity Over Features | Table and heatmap render only whole committed responses; failures change nothing; no client-side math on money except display `%` and heatmap area derived from the same response | TC-6.9, TC-6.10, TC-6.13, TC-6.16 |
| V. Single-User Simplicity by Design | No auth, session or user id in any request | review check |
| VI. Test-Gated Delivery | Vitest component tests for every story using the Sprint 5 tooling; static-export build of the wired page; Sprint 5's own tests re-run; 768px CSS and manual check | TC-6.1 to TC-6.42 |
| VII. Process Fit for a Solo Build | No analytics or telemetry | review check |
| NFR-6 unbounded history | No cap or sampling on the P&L series | TC-6.28 |
| NFR-14 tablet widths | 768px reference | TC-6.35, TC-6.36 |

## 8. Out of scope

- Any edit to Sprint 5 files beyond the three user-approved ones: `WatchlistRow.tsx` (select-on-click with `stopPropagation` on the remove control only), `frontend/app/page.tsx` (providers and placement only) and `frontend/package.json` plus `package-lock.json` (one dependency, `lightweight-charts`). The rest of Sprint 5 (header, watchlist panel, `PriceStreamProvider`) stays as is, and Sprint 5's tests must keep passing
- Simulated-money copy in the header or chat, watchlist panel, header and SSE connection dot (Sprint 5)
- Making the header refresh immediately after a trade; it keeps its Sprint 5 2000 ms poll, so it may lag a trade by up to 2 s (Sprint 5 owns the header)
- Chat panel and AI actions (Sprints 7-8)
- Playwright E2E for trade, chart and heatmap flows (Sprint 10)
- Docker build, dev-server proxy (Sprint 9)
- A price-history endpoint, wall-clock timestamps in the stream history, or persistence of the main chart's series (v2 or a separate decision)
- Candlesticks, indicators, timeframes, order types other than market, confirm dialogs, trade-history table, tooltips on the heatmap beyond the label (PRD §9)
- Phone-width optimisation and WCAG conformance (PRD NFR-14, NFR-12)
- Authentication, multi-tenancy, analytics (v2, PRD §9)
- Ticker normalisation in the backend trade path (Sprint 3 keeps it case-as-typed)

## 9. Open items

- **A2** ASSUMPTION The main chart draws price against event order (arrival index), not wall-clock time, because `usePriceStream().history` stores prices without timestamps and Sprint 5's provider is outside Touches; if wrong, the provider would need to store timestamps.
- **A3** ASSUMPTION No ticker is selected on load (empty-state message); the selection survives the ticker being removed from the watchlist; because the plan names neither; if wrong, only FR-6.11 and EC-6.12 change.
- **A4** ASSUMPTION Heatmap tiles are labelled with the ticker and a position with exactly 0 P&L is neutral grey; the plan names only green and red; if wrong, only FR-6.13, FR-6.14 and AC-6.6 change.
- **A5** ASSUMPTION Positions `% change` is the position's return vs cost, `(current_price - avg_cost) / avg_cost * 100`, because the PRD names the column but not its base (the daily watchlist % uses a different base, Sprint 5 FR-5.7); if wrong, FR-6.17 and TC-6.8 change.
- **A6** ASSUMPTION Money format matches Sprint 5 (`$` plus thousands separators plus two decimals), negatives as `-$12.50`; if wrong, only `format.ts` and its oracles change.
- **A7** ASSUMPTION The positions and heatmap data poll every 2000 ms (the same value Sprint 5 uses for the header) plus an immediate refresh after each trade; because the PRD gives no refresh rule; if wrong, only `POSITIONS_POLL_MS` and TC-6.11 change.
- **A8** ASSUMPTION A failed portfolio refresh keeps the last good data silently; before any success the empty state shows; because the plan names no failure behaviour (same rule as Sprint 5 FR-5.14); if wrong, FR-6.21 changes.
- **A9** ASSUMPTION After a successful trade the quantity input is cleared and the ticker input is kept; because the plan names no behaviour; if wrong, FR-6.23 and TC-6.19 change.
- **A10** ASSUMPTION A trade failure with no backend `{error}` text (network error, 5xx, 400 without an `error` key) shows `TRADE_GENERIC_FAILURE = "Trade request failed. Please try again."` in a separate `tradebar-notice` element; because the plan covers only the backend 400; if wrong, only FR-6.24, EC-6.18, EC-6.19 and TC-6.20 change.
- **A11** ASSUMPTION The P&L chart refetches history on mount, after each trade and every 30000 ms (the backend snapshot interval, PRD FR-13); because the PRD gives no refresh rule; if wrong, only `HISTORY_POLL_MS` and TC-6.30 change.
- **A12** ASSUMPTION The disclaimer copy is `Simulated money only. All trades are simulated and this is not financial advice.` and sits as a small static footer line; because the PRD fixes the meaning, not the words; if wrong, only `DISCLAIMER_TEXT` and its oracle change.
- **A13** ASSUMPTION Impossible data (`total_value` 0, `avg_cost` 0, quantity 0) is skipped or shown as `—` rather than rendering `NaN`; because the backend should never send it; if wrong, FR-6.12 and EC-6.7 change.
- **A14** ASSUMPTION A single-point or duplicate-time history draws without error and is not special-cased in the UI; because the plan names no rule; if wrong, EC-6.22 changes.
- **A16** ASSUMPTION The browser-storage ban applies to all Sprint 6 components (nothing is persisted in localStorage, sessionStorage, cookies or IndexedDB), because v1 state lives in SQLite (Constitution IV) and the plan names no client persistence; if wrong, narrow the ban to the disclaimer (FR-6.30) and change FR-6.27 and TC-6.22.
- **A17** ASSUMPTION 20,000 snapshots is a chosen test size (about 7 days at 30 s intervals), not a PRD figure; the requirement is "no cap, no sampling" (NFR-6.4); if wrong, only the number in AC-6.24, TC-6.28 and EC-6.21 changes.
- **A18** ASSUMPTION Quantity display (`formatQuantity`) shows at most 4 decimals with trailing zeros trimmed and a thousands separator (`1.23456` as `1.2346`); this display-only rounding is allowed under FR-6.16 ("formatted only"); because the PRD gives no quantity format; if wrong, only `formatQuantity` and TC-6.32 change.
- **D1** DECISION Component layout in section 3.2; the charting library is `lightweight-charts` (D9) behind `chartAdapter.ts`, so tests can mock a single module; the heatmap is a hand-built treemap (no library).
- **D2** DECISION `data-testid` and `data-*` hooks in section 3.4 — stable oracles that do not depend on hashed CSS-module class names.
- **D3** DECISION `PortfolioDataProvider` (positions directory) owns the portfolio fetch for the heatmap, table and trade bar, and exposes `tradeCount` plus `notifyTrade()` (called only on a 200) that `PnlChart` watches to refetch history — one request path for three consumers, no cross-directory file edits.
- **D4** DECISION Treemap layout is a pure function in `treemap.ts` (squarified or slice-and-dice, engineer's choice) tested on area ratios — jsdom does no layout, so proportionality is asserted on computed rects.
- **D5** DECISION Charts are created in an effect after mount through the adapter, never at render time — keeps static export safe.
- **D6** DECISION Providers and hooks clear timers and ignore late responses after unmount via a mounted flag or `AbortController` — avoids state updates after unmount.
- **D7** DECISION The header (Sprint 5) is not changed to refresh after a trade; its 2000 ms poll applies — it is outside Touches (section 8).
- **D8** DECISION (user, 2026-10-10; was C1) Sprint 6 may edit `frontend/app/page.tsx` for wiring only: providers and component placement (section 3.6). Verified by TC-6.34, TC-6.40, TC-6.42.
- **D9** DECISION (user, 2026-10-10; was C2) Sprint 6 adds exactly one charting library to `frontend/package.json` and `frontend/package-lock.json`; the spec picks `lightweight-charts` (canvas-based, idea.md §10 preferred; Recharts not added). Verified by TC-6.3, TC-6.41.
- **D10** DECISION (user, 2026-10-10; was C3) Sprint 6 may add a minimal select-on-click to `frontend/components/watchlist/WatchlistRow.tsx`, with `stopPropagation` on the remove control so removing does not select. Verified by TC-6.38, TC-6.39, TC-6.42.
- **D11** DECISION (user, 2026-10-10; was Q1, option A1) The trade bar trims and uppercases the ticker before `POST /api/portfolio/trade`; transform only, no validation rule. Verified by TC-6.15, TC-6.21.

## 10. Coverage
`python3 .claude/agents/technical-product-manager/skills/tracing-spec-coverage/scripts/check_spec.py planning/specs/sprint-6.md --plan planning/sprint.md --sprint 6` -> `OK`. Status is `ready`: C1 to C3 and Q1 were answered by the user on 2026-10-10 and are recorded as D8 to D11; section 9 holds no open Q or C.
