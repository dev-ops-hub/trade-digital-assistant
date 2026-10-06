# S01 — Watchlist page

**Status:** draft  **FRs:** FR-2.1, FR-2.9, FR-2.13–FR-2.27, FR-2.28–FR-2.31, FR-2.32–FR-2.40, FR-2.41–FR-2.47, FR-2.54, FR-2.55  **Constitution:** II, III, NFR-8  **Decisions:** UXD-1, UXD-2, UXD-3, UXD-4, UXD-5, UXD-6, UXD-7, UXD-8

---

## 1. Purpose

The learner opens this page to see a live-feeling watchlist of simulated prices, understand whether prices are real or simulated, add or remove tickers, and judge when prices are stale. Good outcomes: the learner confidently reads the watchlist, adds a personal ticker, and immediately notices a connectivity problem through the indicator rather than puzzling over frozen numbers.

---

## 2. Wireframe

### Desktop (≥ 1024 px)

```text
+===================================================================+
|  TOP BAR (sticky, full-width, base-200 bg, ~40 px tall)           |
|  Left: [• Simulated prices]         Right: [• Connected]          |
+===================================================================+
|                                                                   |
|  MAIN CONTENT (pt = top-bar height; px-8; max-w-5xl centred)      |
|                                                                   |
|  WATCHLIST SECTION                                                |
|  +---------------------------------------------------------+      |
|  | [Ticker symbol input]               [Add button]       |      |
|  | [inline error text, if any]                            |      |
|  +---------------------------------------------------------+      |
|                                                                   |
|  +-------------------------------------------------------+       |
|  | Ticker | Price             | Change since start |     |       |
|  +--------+-------------------+--------------------+-----+       |
|  | AAPL   | 190.38 [chevron]  | +0.20%            | [x] |       |
|  | GOOGL  | 174.90 [chevron]  | -0.06%            | [x] |       |
|  | MSFT   | 420.00 [minus]    |  0.00%            | [x] |       |
|  | NVDA   | 119.85 [stale]    | +0.05%            | [x] |       |
|  | BRK-B  | no price          | no price           | [x] |       |
|  +-------------------------------------------------------+       |
|  (empty state: "Your watchlist is empty. Add a ticker above       |
|  to get started." shown in tbody when tickers = [])               |
|                                                                   |
|  SPRINT 3 PLACEHOLDER                                             |
|  +-------------------------------------------------------+       |
|  | Trade Ticket and Positions Table (Sprint 3)           |       |
|  | (min-height 240 px; no interaction in Sprint 2)       |       |
|  +-------------------------------------------------------+       |
|                                                                   |
|  SPRINT 5/6 PLACEHOLDER                                           |
|  +-------------------------------------------------------+       |
|  | Chat panel (Sprint 5/6)                               |       |
|  | Not financial advice.                                 |       |
|  | (min-height 320 px; no interaction in Sprint 2)       |       |
|  +-------------------------------------------------------+       |
|                                                                   |
+===================================================================+
```

Notes on the placeholders:
- The Sprint 3 and Sprint 5/6 placeholder `div`s are present in Sprint 2's `page.tsx` so that later sprints can fill them in without restructuring the page. They carry border outlines and descriptive text in Sprint 2.
- FR-2.51 ("Not financial advice" note) is placed in the Sprint 5/6 placeholder zone so its position is settled in Sprint 2. The note itself has no interaction until the chat panel is built.
- `PriceStreamProvider` wraps all four zones (top bar, watchlist, Sprint 3 placeholder, Sprint 5/6 placeholder) so Sprint 3 components can call `usePriceStreamContext()` without changing the provider mount point (FR-2.54).

### Narrow (≤ 640 px)

```text
+==============================================+
|  TOP BAR (sticky, full-width, ~40 px)        |
|  [• Simulated prices]  [• Connected]         |
+==============================================+
|  WATCHLIST SECTION (px-4)                    |
|  [Ticker symbol input, full width]           |
|  [Add button, full width]                    |
|  [inline error, full width]                  |
+----------------------------------------------+
|  WATCHLIST TABLE (overflow-x-auto, table-sm) |
|  Ticker | Price | Change since start |       |
|  (horizontal scroll if needed)               |
+----------------------------------------------+
|  SPRINT 3 PLACEHOLDER (min-h 240px)          |
+----------------------------------------------+
|  SPRINT 5/6 PLACEHOLDER (min-h 320px)        |
|  Not financial advice.                       |
+----------------------------------------------+
```

---

## 3. Regions and components

### 3.1 Header bar

| Region | Contents | Data shown (source field) | FR | Notes |
|---|---|---|---|---|
| App title | Text "Trade Digital Assistant" | — | — | `text.display`, `base-content` |
| Data-source label | Text from `DataSourceLabel` component | `mode` field from `GET /api/watchlist` response and from each SSE event | FR-2.28, FR-2.29, FR-2.30 | Constitution III: must be persistent |
| Connection indicator | Text + coloured dot from `ConnectionIndicator` component | Derived from `EventSource` state in `usePriceStream` | FR-2.41 | |

#### DataSourceLabel — copy map

| `mode` value | Label text displayed | daisyUI `status` colour | Notes |
|---|---|---|---|
| `"simulator"` | Simulated prices | `status-success` (green) | FR-2.29: exact wording required |
| missing / null / unknown / fetch failure | Data source unknown | `status-warning` (amber) | FR-2.30: never show "Real market data" |

The dot is a daisyUI `<span class="status status-{color} status-sm" aria-hidden="true">`. The `aria-label` on the wrapper provides the full label for screen readers:
```html
<span aria-label="Data source: Simulated prices">
  <span class="status status-success status-sm" aria-hidden="true"></span>
  <span>Simulated prices</span>
</span>
```

#### ConnectionIndicator — state map

| State | Text | daisyUI `status` colour | Notes |
|---|---|---|---|
| `Connected` | Connected | `status-success` (green) | FR-2.41; live region `role="status"` |
| `Reconnecting` | Reconnecting | `status-warning` (amber) | FR-2.41 |
| `Disconnected` | Disconnected | `status-error` (red) | FR-2.41 |

The indicator container has `role="status"` (`aria-live="polite"`) so every state change is announced to screen readers (NFR-2.15). The dot is a daisyUI `<span class="status status-{color} status-sm" aria-hidden="true">` — it is supplementary; the word text carries the meaning (NFR-2.16). No extra icon dependency needed.

Example markup:
```html
<span role="status" aria-live="polite" class="flex items-center gap-2">
  <span class="status status-success status-sm" aria-hidden="true"></span>
  <span>Connected</span>
</span>
```

### 3.2 Add-ticker form

| Region | Contents | Data shown | FR | Notes |
|---|---|---|---|---|
| Input | `<input type="text">`, daisyUI `input input-sm`, placeholder "Ticker symbol, e.g. BRK-B" | User-typed string | FR-2.13, FR-2.27 | `aria-label="Ticker symbol"` |
| Submit button | `<button>` daisyUI `btn btn-primary btn-sm`, label "Add" | — | FR-2.24, FR-2.27 | Keyboard: Enter key in the input triggers submit |
| Inline error | `<p role="alert">` `text-error text-sm`, rendered only when the last add was rejected | Server's `{"error": "..."}` message | FR-2.26, NFR-2.8 | Cleared on any new submission attempt; `role="alert"` announces immediately |

### 3.3 Watchlist table

daisyUI `table table-sm` inside `overflow-x-auto`.

| Region | Contents | Data shown (source field) | FR | Notes |
|---|---|---|---|---|
| Ticker column | Ticker symbol text | `ticker` from `GET /api/watchlist` and `ticks` context | FR-2.1 | Upper-case, monospace-ish `font-mono` |
| Price column | Formatted price string + direction icon + optional stale badge | `price` field (from SSE `ticks[ticker]`) | FR-2.32, FR-2.38, FR-2.43, UXD-3, UXD-4 | See state table |
| Change column header | "Change since start" (simulator mode) or "Change since start" until Sprint 4 | mode from context | FR-2.34 | Header is `<th>` |
| Change % column | Formatted `change_pct` from SSE event | `change_pct` string from `ticks[ticker]` via `format.ts` | FR-2.35, FR-2.38, FR-2.39 | See state table; uses `tabular-nums` |
| Remove column | Icon button, `aria-label="Remove {TICKER}"` | — | FR-2.25, FR-2.27, UXD-5 | `btn btn-error btn-ghost btn-xs` |

#### States table — price cell

| State | What user sees | Notes |
|---|---|---|
| Default (no tick yet) | "no price" in `text-muted` | FR-2.38: never 0 |
| Connected, up tick | Price string in `text-success`, chevron-up icon, flash class `animate-flash-up` | FR-2.32; icon aria-hidden |
| Connected, down tick | Price string in `text-error`, chevron-down icon, flash class `animate-flash-down` | FR-2.32 |
| Connected, flat tick | Price string in `base-content`, minus icon, no flash class | FR-2.33 |
| Stale (stream not Connected) | Price string (last known), `badge badge-warning badge-sm badge-soft` labelled "stale" | FR-2.43, NFR-2.16: "stale" text, not colour only |
| No price + stale | "no price" text, `badge badge-warning badge-sm badge-soft` labelled "stale" | FR-2.38, FR-2.43 |

#### States table — change-% cell

| State | What user sees | Notes |
|---|---|---|
| No tick | "no price" in `text-muted` | FR-2.38 |
| Gain (change > 0) | `+0.20%` in `text-success` | FR-2.35; `+` sign always shown for gains |
| Loss (change < 0) | `-0.06%` in `text-error` | FR-2.35; `-` sign always shown for losses |
| Zero (rounds to 0) | `0.00%` in `base-content`, no sign | FR-2.39: never shows `-0.00%` or `+0.00%` |

#### States table — connection indicator (in header)

| Component state | Text | Colour | Icon | aria live |
|---|---|---|---|---|
| Connected | "Connected" | `success` | Wifi | Announced on change |
| Reconnecting | "Reconnecting" | `warning` | WifiOff | Announced on change |
| Disconnected | "Disconnected" | `error` | WifiOff | Announced on change |

#### States table — whole table (stale mode)

When the stream leaves `Connected` state, every row's price cell gets the stale badge and the "stale" word; no row is cleared while offline. When the stream reconnects, all badges clear (FR-2.44).

#### States table — empty watchlist (EC-2.25)

When `tickers` is empty, the `<tbody>` shows a single full-width row: "Your watchlist is empty. Add a ticker above to get started." Column headers remain (UXD-8).

### 3.4 Interactive elements

| Element | Hover | Focus | Active | Disabled | Loading | Error |
|---|---|---|---|---|---|---|
| Add button | `btn-primary` hover state (daisyUI built-in, slightly lighter) | 2 px `primary/80` focus ring, 2 px offset | Depressed (daisyUI `btn-active`) | `btn-disabled`, `aria-disabled="true"`, `tabindex="-1"` while request in flight | Spinner icon replaces chevron, button disabled | n/a (error shows inline below) |
| Ticker input | `input-primary` border on hover | `input-primary` focus ring (daisyUI built-in) | n/a | n/a | n/a | `input-error` border class when last submit failed |
| Remove button | Ghost fills with `error` bg tint | 2 px `error/60` focus ring, 2 px offset | Depressed | n/a | n/a | n/a |
| Table row | `bg-base-300` row tint | n/a (rows are not focusable; remove button inside row handles keyboard) | n/a | n/a | n/a | n/a |

---

## 4. Interactions

### 4.1 Adding a ticker

1. User types a ticker symbol in the input (e.g. "brk-b") and presses Enter or clicks "Add".
2. The submit button enters a loading state (spinner, disabled).
3. The frontend sends `POST /api/watchlist` with `{"ticker": "brk-b"}`.
4. **Success (201):** The input clears, the error message clears (if any), the new row appears at the end of the table (non-seed) or in its seed position. The add button re-enables.
5. **Failure (400):** The input stays populated with the typed value. The inline error text renders the server's `{"error": "..."}` message. The input gets `input-error` border. The add button re-enables. No state change on the watchlist (FR-2.26, NFR-2.7).

### 4.2 Removing a ticker

1. User clicks or keyboard-activates the remove icon button in a row (labelled "Remove AAPL").
2. `DELETE /api/watchlist/AAPL` is sent.
3. **Success (200):** The row disappears from the table immediately with no reload (FR-2.25).
4. **Failure (404 — ticker not on list — should not happen in normal use):** No change to the UI; the row stays.

### 4.3 Stream connects (page load or reconnect)

1. `PriceStreamProvider` opens one `EventSource` to `/api/stream/prices`.
2. The connection indicator changes to "Reconnecting" while the stream is opening.
3. On `onopen`: indicator becomes "Connected". All stale badges clear.
4. Snapshot events arrive (previous_price == price, direction == flat): the price cells populate with no flash (FR-2.49). The "no price" placeholder clears for each ticker.
5. Subsequent cycle events arrive: prices update in the same render pass as each event (NFR-2.13). Flash classes are applied and removed.

### 4.4 Stream disconnects

1. `EventSource` fires `onerror` or `readyState === CLOSED`.
2. Indicator changes to "Reconnecting" (the hook closes and reopens). Every price cell gains the stale badge (FR-2.43).
3. After 3 s the hook opens a new `EventSource` (D6 in spec). During the wait, indicator remains "Reconnecting".
4. If reconnect succeeds: indicator becomes "Connected", stale badges clear.
5. If after 5 s of stream silence (non-empty watchlist): hook detects via the silence reference time and marks Reconnecting, closes and reopens (FR-2.47).

### 4.5 Keyboard navigation

Tab order on the page (top to bottom, left to right):
1. Skip-to-content link (Sprint 8; noted here as a future gap)
2. App title (not focusable; decorative)
3. Add-ticker input
4. Add button
5. Row 1 remove button
6. Row 2 remove button
7. ... (one focus stop per row)

Enter on the add input submits the form (no need to Tab to the button). Each remove button has a distinct `aria-label` so screen-reader users know which ticker they are removing without reading the whole row.

---

## 5. Copy

| Where | Text | Why this wording |
|---|---|---|
| App title | Trade Digital Assistant | Product name (PRD §1) |
| Data-source label (simulator) | Simulated prices | Constitution III, FR-2.29: exact wording required |
| Data-source label (unknown) | Data source unknown | FR-2.30: neutral; never implies real or simulated |
| Connection indicator | Connected | FR-2.41: exact wording required |
| Connection indicator | Reconnecting | FR-2.41: exact wording required |
| Connection indicator | Disconnected | FR-2.41: exact wording required |
| Input placeholder | Ticker symbol, e.g. BRK-B | Teaches valid format by example; matches the spec's accepted format (FR-2.14) |
| Add button | Add | Verb-first (brand-and-operations.md voice rule) |
| Remove button (aria-label) | Remove {TICKER} | Screen-reader users hear "Remove AAPL" — unambiguous |
| Change column header | Change since start | FR-2.34: exact wording required in simulator mode |
| Price cell (no price) | no price | FR-2.38: exact wording required; lower case to match spec |
| Change % cell (no price) | no price | FR-2.38 |
| Stale badge | stale | FR-2.43, NFR-2.16: text conveys meaning independent of colour |
| Empty watchlist | Your watchlist is empty. Add a ticker above to get started. | Empty-state formula: explain situation, guide to action |
| Inline add error | (server's error message verbatim) | FR-2.26: show the server's message, not a client paraphrase |
| Not-financial-advice note | Not financial advice | FR-2.51 (Sprint 6 adds the chat panel; this note will appear in the chat panel, not on the watchlist page — no action in Sprint 2) |

---

## 6. Responsive and accessibility

### Responsive rules

| Width | Change |
|---|---|
| ≥ 1024 px (desktop) | Full layout: header bar, full-width add form, full table with all columns |
| 768–1023 px (tablet) | Same layout; `table-sm` sizing already applied |
| ≤ 640 px (mobile) | Add form stacks (input full-width, then button full-width). Table uses `overflow-x-auto`; all columns preserved but scroll horizontally if needed. Header bar wraps label and indicator to a second line if viewport too narrow |

### Keyboard order

See interaction 4.5. Tab stops: add-form input → add button → remove buttons in table order. No tab stop on the table rows themselves (rows are not interactive; only the remove button inside each row is).

### ARIA and screen reader

| Element | ARIA attribute / role | Reason |
|---|---|---|
| Connection indicator container | `role="status"` | Announces state changes to AT (NFR-2.15); `aria-live="polite"` implied by `role="status"` |
| Inline error paragraph | `role="alert"` | Immediate announcement of add-form rejection (NFR-2.8); `aria-live="assertive"` implied |
| Direction icons (chevrons) | `aria-hidden="true"` | Direction is also conveyed by the change-% text; double-announcing confuses |
| Remove button | `aria-label="Remove {TICKER}"` | Disambiguates the icon button for screen readers (UXD-5) |
| Add input | `aria-label="Ticker symbol"` | Provides a name when no visible `<label>` wraps it |
| Stale badge | No special ARIA; the word "stale" is in the DOM text | Screen reader reads "stale" alongside the price |
| "no price" text | Plain text in cell | Read naturally by screen readers |

### Colour-independence check

| Cue | Colour version | Non-colour version |
|---|---|---|
| Price direction up | Green cell background flash | Chevron-up icon (UXD-3) |
| Price direction down | Red cell background flash | Chevron-down icon (UXD-3) |
| Stale state | Amber badge bg | Word "stale" in badge text (UXD-4) |
| Connection: Connected | Green dot | Word "Connected" |
| Connection: Reconnecting | Amber dot | Word "Reconnecting" |
| Connection: Disconnected | Red dot | Word "Disconnected" |
| Add form error | Red input border | `role="alert"` error text below form |
| Gain change % | Green text | "+" prefix in the string |
| Loss change % | Red text | "-" prefix in the string |

### Reduced motion

When `prefers-reduced-motion: reduce` is set:
- The flash keyframe duration becomes 0.01 ms (effectively off). The cell does not flash.
- The direction icon (chevron) stays visible as a static indicator (FR-2.40).
- Status transitions (indicator colour changes) use a 100 ms simple colour change, not an animation.

### Target sizes

All interactive elements (Add button, remove buttons, input) are rendered at `btn-sm` / `input-sm` which yields at least 32 px tall × 32 px wide, exceeding the 24×24 px minimum (WCAG 2.5.8).

---

## 7. Rationale

- **Who and what leads.** The primary user (P-1, learner) comes to this page to watch prices move. The watchlist table is the lead element (UXD-1: dark theme for a trading-terminal feel; the table fills the viewport). The header's two status items are the second and third attention anchors — the learner needs to know the data is simulated (Constitution III, FR-2.29) and whether the connection is live (FR-2.41) before trusting any number in the table.

- **Why the regions sit where they do.** The fixed header (UXD-2) ensures the data-source label and the connection indicator are never scrolled out of view, satisfying the "persistent on every view" requirement of FR-2.29 even as the table grows. The add form sits above the table (UXD-6) so the learner can always see it without scrolling, and the error message appears in place rather than in a modal. The table body fills the remaining vertical space.

- **What was left out, and why.** The trade ticket and positions table are Sprint 3 scope (PRD §5, EP-2); they do not appear in this screen. Cash balance is not shown in Sprint 2 per FR-2.2 (DB-level only until Sprint 3). Sparklines (US-6) are P1 and deferred. The "not financial advice" note (FR-2.51) belongs to the chat panel introduced in Sprint 6.

- **Rules that shaped it.** Constitution III drove the mandatory data-source label, the non-colour-only direction and stale cues (NFR-2.11, NFR-2.16), and the "no price" text (FR-2.38). Constitution III and NFR-8 drove the `role="status"` live region on the connection indicator, the `role="alert"` on the error, and the keyboard-only remove path. UXD-3 (lucide icons) is mandated by the `brand-and-operations.md` icon-system rule found in `agent-docs/ux-designer`.

- **Trade-offs.** A dark theme (UXD-1) is harder to use in bright-room conditions; this is a deliberate trade of learner comfort in varied environments for the trading-terminal feel that reinforces the simulated-market framing. A light theme can be added in Sprint 8 as a toggle. The table's horizontal scroll on mobile preserves all columns rather than hiding change % or the remove button; for a learner on a phone this is acceptable — the primary device is a desktop or laptop (PRD §4 P-1 context: "sits at their own machine").

---

## 8. Open items

- **Q1** [USER] No brand preference is stated in `agent-docs/ux-designer/README.md` (empty). The dark theme (UXD-1) is `Proposed` and awaits the owner's acceptance or rejection. If rejected, the token file needs to be revised for the light palette.
- **Q2** [USER] No preferred width range or primary device is stated in the PRD beyond "sits at their own machine". The design assumes a desktop-primary layout (min 1024 px) with tablet/mobile as secondary. This is ASSUMPTION A1. If the owner has a narrower primary target, the table column strategy changes.
- **UNVERIFIED** All contrast pairs in `design-tokens.md` are marked `UNVERIFIED`; they must be measured against the built daisyUI dark theme before Sprint 2 is considered done. See README.md verification table.
- **UNVERIFIED** `prefers-reduced-motion` behaviour must be verified in a browser with the setting enabled.
