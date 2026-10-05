# Sprint 2 UI Design — Simulated prices, price stream and watchlist

**Date**: 2026-10-06
**Sprint**: 2 (stories S2-1 to S2-5)
**Status**: draft
**Constitution**: v1.0.0 read
**PRD sections**: §1, §4, §5 EP-1, §6 FR-1 to FR-13, §7 NFR-7, NFR-8
**Sprint spec**: planning/specs/sprint-2.md sections 1–5 are the primary source; this document is self-contained for the implementer.

---

## Guideline files read

| File | What it constrained |
|---|---|
| `agent-docs/ux-designer/README.md` | Empty; no house brand or visual-taste constraints. |
| `.claude/skills/daisyui/SKILL.md` | Component vocabulary; discovery protocol applied before every component choice. |
| `.claude/skills/daisyui/colors/SKILL.md` | Semantic color names; no `dark:` with daisyUI names; `primary` for one leading element; `base-*` for most of the page; fixed Tailwind colors allowed only for SVG/chart series. |
| `.claude/skills/daisyui/config/SKILL.md` | No prefix configured; class names are unprefixed. |
| `.claude/skills/daisyui/components/table.md` | `table table-zebra` structure with `overflow-x-auto` wrapper. |
| `.claude/skills/daisyui/components/button.md` | `btn` class rules; `btn-primary` for the Add action (the one leading element per screen). |
| `.claude/skills/daisyui/components/input.md` | `input` class; `input-error` modifier for error state. |
| `.claude/skills/daisyui/components/badge.md` | `badge badge-warning badge-soft badge-sm` for stale marker. |
| `.claude/skills/daisyui/components/alert.md` | `alert alert-error alert-soft` for inline add-form error. |
| `.claude/skills/daisyui/components/status.md` | `status` dot for ConnectionIndicator. |

**component library**: daisyUI 5.7.x found at project scope (`.claude/skills/daisyui/`). Used throughout.

---

## 1. Page Layout

### 1.1 ASCII Wireframe

```
+===================================================================+
|  TRADE DIGITAL ASSISTANT                                          |
+===================================================================+
| [badge: Simulated prices]        [status dot] Connected           |  <- top bar
+-------------------------------------------------------------------+
|                                                                   |
|  WATCHLIST                                                        |
|  +---------+-------+   +-----+                                   |
|  | e.g. BRK-B      |   | Add |   <- AddTickerForm                |
|  +---------+-------+   +-----+                                   |
|  [error message, if any, inline below the form row]              |
|                                                                   |
|  +---------------------------------------------------------------+|
|  | Ticker | Price        | Change since start | Dir | Remove     ||  <- WatchlistTable
|  +--------+--------------+--------------------+-----+------------+|
|  | AAPL   | 190.38       | +0.20%             |  ▲  | Remove AAPL||
|  | GOOGL  | 175.12       | +0.07%             |  ▲  | Remove GOOGL|
|  | MSFT   | 420.84       | +0.20%             |  ▲  | Remove MSFT||
|  | AMZN   | 185.37       | +0.20%             |  ▲  | Remove AMZN||
|  | TSLA   | 250.50       |  0.00%             |  —  | Remove TSLA||
|  | NVDA   | 119.76       | -0.10%             |  ▼  | Remove NVDA||
|  | META   | 499.00       | -0.20%             |  ▼  | Remove META||
|  | JPM    | 200.40       | +0.20%             |  ▲  | Remove JPM ||
|  | V      | 275.55       | +0.20%             |  ▲  | Remove V   ||
|  | NFLX   | 649.00       | -0.15%             |  ▼  | Remove NFLX||
|  | BRK-B  | no price     | no price           |  —  | Remove BRK-B|
|  +---------------------------------------------------------------+|
|                                                                   |
|  [Empty state: shown instead of table when watchlist is empty]   |
|  "No tickers on watchlist"                                        |
|                                                                   |
+===================================================================+
|  [ Sprint 3 placeholder ]                                         |
|  Trade Ticket and Positions Table land here.                      |
|  Reserved: min-height 240 px.                                     |
+===================================================================+
|  [ Sprint 5 placeholder ]                                         |
|  Chat panel lands here.                                           |
|  "Not financial advice." note will appear in this panel.          |
|  Reserved: min-height 320 px.                                     |
+===================================================================+
```

### 1.2 Layout Structure — Prose

The Sprint 2 page (`frontend/src/app/page.tsx`) is a single-column layout with three horizontal zones stacked top to bottom:

**Zone 1 — Top bar (always visible)**
A slim sticky bar spanning full width. Left-aligned: the `DataSourceLabel`. Right-aligned: the `ConnectionIndicator`. Both are always visible; they cannot scroll off screen. Uses `base-200` background to visually separate it from the page body.

**Zone 2 — Watchlist zone**
The main content area. `AddTickerForm` sits above the table (or empty-state message). The `WatchlistTable` fills the remaining horizontal width with `overflow-x-auto` so it scrolls on narrow viewports without breaking the layout. The table is the only content in Sprint 2.

**Zone 3 — Sprint 3 placeholder**
A `div` with a visible border and placeholder text: "Trade Ticket and Positions Table (Sprint 3)". Minimum height 240 px so the implementer can see the reserved space. No interaction.

**Zone 4 — Sprint 5 placeholder**
A `div` with a visible border and the text: "Chat panel (Sprint 5). Not financial advice." The "not financial advice" note is placed here now per Constitution III / FR-51 so its position is settled. Minimum height 320 px.

**Context provider placement**
`PriceStreamProvider` wraps every component in Zone 1, Zone 2, and the two placeholder zones. It is mounted once in `page.tsx`. The prop `watchlistEmpty` is derived from the watchlist state owned by `page.tsx`.

**Responsive behaviour**
Desktop-first (NFR-2.11). The table is the only element that may need horizontal scroll on narrow viewports; `overflow-x-auto` on the table wrapper handles this. The top bar remains on a single line down to approximately 480 px by letting the label text wrap; the indicator always appears.

---

## 2. Component Specs

### 2.1 DataSourceLabel (`frontend/src/components/status/DataSourceLabel.tsx`)

#### Anatomy

```
+-------------------------------+
| [indicator dot] Label text    |
+-------------------------------+
```

Parts:
- **Dot**: a small filled circle coloured to reinforce the state. MUST NOT be the sole signal.
- **Label text**: the human-readable data-source description. This carries the meaning; the dot is supplementary.

#### daisyUI components used

- Dot: `<span class="status status-success status-sm">` (Connected/simulator) or `<span class="status status-warning status-sm">` (Data source unknown).
- Wrapper: `<span>` with `flex items-center gap-2` utility classes.

#### States and exact copy

| State | Mode value | Dot class | Label text (exact) |
|---|---|---|---|
| Simulator known | `"simulator"` | `status status-success status-sm` | Simulated prices |
| Unknown / fallback | anything else: `undefined`, `null`, `""`, `"real"`, unrecognised string, failed fetch | `status status-warning status-sm` | Data source unknown |

Rule (FR-2.29, FR-2.30, Constitution III): the only permitted label strings are "Simulated prices" and "Data source unknown". The string "Real market data" MUST NOT appear in Sprint 2 under any condition.

The mode source (D1, sprint-2 spec §9): the component receives `mode: string | undefined` as a prop. The page-level component that calls `usePriceStreamContext()` passes `mode` down. On initial load before any event, the mode comes from `GET /api/watchlist`; after that it is updated from each SSE event's `mode` field. Anything that is not the exact string `"simulator"` renders "Data source unknown".

#### Token and style notes

| Property | Token | Note |
|---|---|---|
| Background | `bg-base-200` on the top bar | Inherited from the top bar |
| Label text colour | `text-base-content` | Reads well on `base-200` |
| Dot — simulator | `status-success` | Green tint |
| Dot — unknown | `status-warning` | Amber tint |
| Text size | default (`text-sm`) | Fits the top bar |
| Contrast target (label text on `base-200`) | 4.5:1 minimum | UNVERIFIED — see Verification still to run |

Meaning in words, not colour alone: the dot colour is a visual accent only. The label text ("Simulated prices" / "Data source unknown") carries the full meaning independently. A user who cannot see colour reads the label alone and is not misled. (Constitution III, NFR-2.9)

#### Keyboard and focus behaviour

This component is display-only; it has no focusable elements. No focus state needed.

#### ARIA

```html
<span aria-label="Data source: Simulated prices">
  <span class="status status-success status-sm" aria-hidden="true"></span>
  <span>Simulated prices</span>
</span>
```

The `aria-label` on the wrapper gives screen readers the complete label in one announcement. The dot `<span>` is `aria-hidden` because its meaning is already in the text. The component is not a live region; the data-source label changes only on mode change, not on every price event.

---

### 2.2 ConnectionIndicator (`frontend/src/components/status/ConnectionIndicator.tsx`)

#### Anatomy

```
+------------------------------+
| [status dot] State text      |
+------------------------------+
```

Parts:
- **Dot**: `status` component coloured by connection state.
- **State text**: mandatory text label alongside the dot.
- **Live region wrapper**: the whole component is `role="status"` / `aria-live="polite"` so state changes are announced to assistive technology (FR-2.46, NFR-2.15).

#### daisyUI components used

- Dot: `<span class="status {COLOR} status-sm" aria-hidden="true">` where `{COLOR}` is one of the state colours below.
- Wrapper: `<span role="status" aria-live="polite" class="flex items-center gap-2">`.

#### States and exact copy

| State | Dot colour class | Text (exact) |
|---|---|---|
| Connected | `status-success` | Connected |
| Reconnecting | `status-warning` | Reconnecting |
| Disconnected | `status-error` | Disconnected |

Rule (FR-2.41, Constitution III, NFR-2.16): meaning MUST NOT rely on colour alone. The text label is mandatory in every state. A colourblind or monochrome user reads "Reconnecting" and is fully informed.

#### Stale relationship

When the state is anything other than "Connected", the `WatchlistTable` shows stale markers on every row (FR-2.43, FR-2.44). The `ConnectionIndicator` itself does not render stale markers — it only shows connection state.

#### Token and style notes

| Property | Token | Note |
|---|---|---|
| Text colour | `text-base-content` | |
| Dot — Connected | `status-success` | Green |
| Dot — Reconnecting | `status-warning` | Amber |
| Dot — Disconnected | `status-error` | Red |
| Contrast target (text on `base-200`) | 4.5:1 minimum | UNVERIFIED |
| Contrast target (dot colours on `base-200`) | supplementary only; text carries meaning | UNVERIFIED |

#### Keyboard and focus behaviour

Display-only; no focusable elements.

#### ARIA

```html
<span role="status" aria-live="polite" class="flex items-center gap-2">
  <span class="status status-success status-sm" aria-hidden="true"></span>
  <span>Connected</span>
</span>
```

`role="status"` with `aria-live="polite"` announces state changes after the current speech finishes. This must fire once per state transition, not once per price event (EC-2.29). The dot is `aria-hidden` because its meaning is in the text.

---

### 2.3 WatchlistTable (`frontend/src/components/watchlist/WatchlistTable.tsx`)

#### Anatomy

```
Wrapper div (overflow-x-auto)
  table.table.table-zebra
    thead
      tr
        th: Ticker
        th: Price
        th: Change since start      <- exact header text in simulator mode (FR-2.34)
        th: Dir
        th: <visually hidden "Actions">
    tbody
      tr (per ticker)
        td: Ticker symbol
        td: Price cell (flash target)
        td: Change cell
        td: Direction indicator
        td: Remove button
    tfoot (optional, for empty state trigger)
  div.empty-state (rendered instead of the table when no tickers)
```

#### daisyUI components used

- Table: `<table class="table table-zebra">` inside `<div class="overflow-x-auto">`.
- Remove button: `<button class="btn btn-ghost btn-sm btn-error">Remove [TICKER]</button>`. Ghost style keeps it visually light while the error colour signals a destructive action. Not `btn-primary` — that is reserved for the Add action.
- Stale marker: `<span class="badge badge-warning badge-soft badge-xs">stale</span>` appended inside the price cell when connection is not "Connected".

#### Column definitions

| # | Header | Data source | Display format | Empty / null format |
|---|---|---|---|---|
| 1 | Ticker | `ticker` field | Uppercase string, e.g. AAPL | — (always present) |
| 2 | Price | `price` from last tick | Two-decimal string, e.g. "190.38"; stale badge appended when stale | "no price" (never 0) |
| 3 | Change since start | `change_pct` from last tick | String from backend + "%" suffix, e.g. "+0.20%"; "0.00%" when change_pct is "0.00" | "no price" (when price is null) |
| 4 | Dir | `direction` from last tick | ▲ (up), ▼ (down), — (flat or no tick) | — |
| 5 | (Actions) | — | Remove button per row | — |

The column 5 header is visually hidden (`<th class="sr-only">Actions</th>`) to avoid an empty header cell while still giving assistive technology a column label.

The change column header reads "Change since start" in simulator mode (FR-2.34, Constitution III). It reads "Daily change" in real-data mode. Sprint 2 always shows "Change since start" because the simulator is the only mode (FR-2.31). The implementer MUST derive the header from the `mode` value, not hardcode it, so Sprint 4 needs only to add real-data mode support.

#### States

**Normal row (Connected, price present)**

```
| AAPL   | 190.38       | +0.20%             | ▲ | [Remove AAPL] |
```

Price cell: plain text, no badge.

**Flash up (lasts 500 ms)**

Price cell gains class `price-flash-up` and the ▲ arrow is shown inline beside the price text. After 500 ms the class is removed. The Direction column's ▲ also updates and remains as a static indicator after the flash fades. (FR-2.32, NFR-2.11)

**Flash down (lasts 500 ms)**

Price cell gains class `price-flash-down` and ▼ arrow shown inline. (FR-2.32)

**Flat event**

No flash class added. Direction column shows —. (FR-2.33)

**Stale (not Connected)**

All rows: a `badge badge-warning badge-soft badge-xs` with text "stale" is inserted into each price cell, right after the price text:

```
| AAPL   | 190.38 [stale]  | +0.20%  | ▲ | [Remove AAPL] |
```

The stale badge is visible text, not a colour-only signal (Constitution III, NFR-2.16). The last known price is displayed alongside it. Price is never shown as 0 or blank (FR-2.43).

When connection returns to "Connected", the badge is removed from every row (FR-2.44).

**No price (ticker just added, first event pending)**

```
| BRK-B  | no price        | no price | — | [Remove BRK-B] |
```

Both price and change cells show the literal string "no price". Direction shows —. No stale badge (because this is a "never received a price" state, distinct from a stale connection state — EC-2.26).

**Empty watchlist**

The `<table>` is replaced with a `<p>` containing the exact text "No tickers on watchlist" (EC-2.25). This element is centred in the watchlist area.

#### Flash CSS classes

These are custom classes placed in `frontend/src/app/globals.css` (or equivalent global stylesheet). They use daisyUI CSS variables so the colours follow the active theme.

```css
@keyframes price-flash-up {
  from { background-color: oklch(var(--color-success) / 0.25); }
  to   { background-color: transparent; }
}
@keyframes price-flash-down {
  from { background-color: oklch(var(--color-error) / 0.25); }
  to   { background-color: transparent; }
}

.price-flash-up {
  animation: price-flash-up 500ms ease-out forwards;
}
.price-flash-down {
  animation: price-flash-down 500ms ease-out forwards;
}

@media (prefers-reduced-motion: reduce) {
  .price-flash-up,
  .price-flash-down {
    animation: none;
  }
}
```

Under `prefers-reduced-motion: reduce`: no animation runs. The direction arrow in the Direction column stays as a static indicator of the last known direction (FR-2.40, EC-2.28).

The arrow text inside the price cell during a flash (▲ or ▼) is also shown under reduced motion because it is rendered in the same render pass as the price update; only the background colour animation is suppressed.

#### Inline direction arrow in the price cell

During a flash (or under reduced-motion), the price cell renders:

```html
<td class="price-flash-up">
  190.38
  <span aria-hidden="true" class="ml-1 text-success">▲</span>
</td>
```

The arrow is `aria-hidden` in the price cell because the Direction column's `<td>` is the single announced source of direction information. Using `text-success` / `text-error` here matches the semantic colour of the flash. Under reduced motion the class on the `<td>` is absent but the arrow span still renders.

#### Token and style notes

| Element | Token / class | Note |
|---|---|---|
| Table background | `base-100` (via `table`) | |
| Zebra stripe | `table-zebra` | `base-200` alternate rows |
| Header text | `text-base-content` | |
| Row text | `text-base-content` | |
| Up flash background | `oklch(var(--color-success) / 0.25)` | 25% success tint; UNVERIFIED contrast |
| Down flash background | `oklch(var(--color-error) / 0.25)` | 25% error tint; UNVERIFIED contrast |
| Up arrow colour | `text-success` | Must accompany the flash (NFR-2.11) |
| Down arrow colour | `text-error` | Must accompany the flash (NFR-2.11) |
| Stale badge | `badge badge-warning badge-soft badge-xs` | |
| Remove button | `btn btn-ghost btn-sm btn-error` | |
| "no price" text | `text-base-content opacity-50` | Muted but legible |
| Direction column — up | ▲ `text-success` | Static indicator |
| Direction column — down | ▼ `text-error` | Static indicator |
| Direction column — flat | — `text-base-content` | |
| Contrast target (all text) | 4.5:1 minimum on background | UNVERIFIED |

Contrast notes: The flash tint is a very light overlay (25% opacity) on the row background; the price text must remain readable through the flash. The `text-success` / `text-error` colours on `base-100` / `base-200` backgrounds need 4.5:1 (AA) minimum. These are UNVERIFIED — see Verification still to run. The `*-content` pairing on daisyUI badges is designed for contrast but is not measured here.

#### Keyboard and focus behaviour

The Remove button (`btn btn-ghost btn-sm btn-error`) is the only focusable element per row. It is reachable by Tab. It must have a visible focus ring (NFR-2.8). daisyUI `btn` provides a focus ring via the `:focus-visible` pseudoclass. No additional focus style is required, but the implementer should verify visibility in the target browser (UNVERIFIED).

Activating the Remove button with Enter or Space removes the ticker without a page reload (FR-2.25, FR-2.27).

#### ARIA

```html
<div class="overflow-x-auto" role="region" aria-label="Watchlist">
  <table class="table table-zebra">
    <thead>
      <tr>
        <th scope="col">Ticker</th>
        <th scope="col">Price</th>
        <th scope="col">Change since start</th>
        <th scope="col">Dir</th>
        <th scope="col" class="sr-only">Actions</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td>AAPL</td>
        <td class="price-flash-up">
          190.38
          <!-- stale badge inserted here when not Connected -->
          <!-- up arrow span inserted here during flash -->
        </td>
        <td>+0.20%</td>
        <td aria-label="Direction: up">▲</td>
        <td>
          <button class="btn btn-ghost btn-sm btn-error"
                  aria-label="Remove AAPL">
            Remove AAPL
          </button>
        </td>
      </tr>
    </tbody>
  </table>
</div>
```

`scope="col"` on every `<th>` lets screen readers associate headers with cells. The Direction `<td>` has `aria-label="Direction: up"` so screen readers read "Direction: up" rather than the bare symbol ▲. The Remove button's visible text is "Remove [TICKER]" and its `aria-label` matches — the accessible name is the full button text.

The price cell is not a live region; individual price cells MUST NOT have `aria-live`. Announcing every price update (approximately 2 per second per ticker) would flood assistive technology and is not required. The connection state change (ConnectionIndicator) is the only live region.

---

### 2.4 AddTickerForm (`frontend/src/components/watchlist/AddTickerForm.tsx`)

#### Anatomy

```
form
  label (visually hidden "Ticker symbol")
  input.input (text, placeholder "e.g. BRK-B")
  button.btn.btn-primary "Add"
  [error div — conditionally rendered]
```

#### daisyUI components used

- Input: `<input type="text" class="input input-bordered" ...>` in idle/active state; `<input type="text" class="input input-bordered input-error" ...>` in error state.
- Add button: `<button class="btn btn-primary" type="submit">Add</button>`. This is `btn-primary` because adding a ticker is the primary action on the Sprint 2 page (one `primary` per screen, daisyUI color rule 10).
- Error message: `<div role="alert" class="alert alert-error alert-soft sm:alert-horizontal mt-2">{error text}</div>`. This is the server's exact error message displayed inline.

#### States

**Idle**

```
[e.g. BRK-B          ] [Add]
```

Input: `input input-bordered`, value empty. No error visible.

**Active (user typing)**

Same as idle; standard browser focus styles apply. The input should show a visible focus ring (NFR-2.8, daisyUI `input` uses `:focus-visible` ring automatically).

**Submitting (awaiting server response)**

Add button shows a loading state: `<button class="btn btn-primary" disabled aria-disabled="true">Add</button>` with a loading spinner inside (`<span class="loading loading-spinner loading-sm"></span>`). Input is not disabled (user can read what they typed). After the response arrives the button returns to its normal state.

**Success**

The input value is cleared. The new ticker row appears in the table (FR-2.24). No success message is shown — the row appearing in the table is the confirmation. The form returns to idle state.

**Error (server 400)**

```
[BRK-B               ] [Add]
[!] AAPL is already on the watchlist
```

Input retains the value the user typed (they may wish to correct and resubmit).
Input gains `input-error` class.
Error `div` renders with `role="alert"` and the server's exact error string (FR-2.26).
Error is conveyed by the `role="alert"` and the text — not by colour alone (NFR-2.8).
The Add button is re-enabled.

When the user modifies the input value (any keystroke), the error message clears.

#### Token and style notes

| Element | Token / class | Note |
|---|---|---|
| Input idle | `input input-bordered` | Standard field styling |
| Input error | `input input-bordered input-error` | Red border; still readable |
| Add button | `btn btn-primary` | One primary element per screen |
| Add button (loading) | `btn btn-primary` + disabled + loading spinner | |
| Error container | `alert alert-error alert-soft` | Inline below the form row |
| Error text colour | `error-content` (via `alert-error`) | Designed to contrast with `error` bg |
| Input background | `base-100` (default) | |
| Placeholder text | `text-base-content opacity-40` | Muted |
| Contrast target (input text on `base-100`) | 4.5:1 minimum | UNVERIFIED |
| Contrast target (error text on `alert-error` bg) | 4.5:1 minimum | UNVERIFIED |

#### Keyboard and focus behaviour

- Tab to the input, type, press Enter submits the form (or Tab to the Add button and press Enter/Space).
- On submit: if the input is empty, no request is sent and focus stays on the input.
- On success: focus returns to the input (so the user can add another ticker without reaching again).
- On error: focus stays on the input; the error message is announced by `role="alert"`.
- The input must have a visible focus ring. daisyUI's `input` provides `:focus-visible` styling.
- Tab order: input → Add button. The error container is not focusable.

(FR-2.27, NFR-2.8)

#### ARIA

```html
<form aria-label="Add ticker to watchlist" novalidate>
  <div class="flex items-start gap-2">
    <label for="add-ticker-input" class="sr-only">Ticker symbol</label>
    <input
      id="add-ticker-input"
      type="text"
      class="input input-bordered"
      placeholder="e.g. BRK-B"
      autocomplete="off"
      autocorrect="off"
      autocapitalize="characters"
      spellcheck="false"
      aria-describedby="add-ticker-error"
      aria-invalid="false"
    />
    <button class="btn btn-primary" type="submit">Add</button>
  </div>
  <div
    id="add-ticker-error"
    role="alert"
    class="alert alert-error alert-soft mt-2"
    hidden
  >
    <!-- server error text rendered here; hidden attribute removed when error present -->
  </div>
</form>
```

`aria-invalid="true"` is set on the input when the error state is active. `aria-describedby="add-ticker-error"` associates the error with the input so screen readers announce the error when the input is focused. `role="alert"` on the error container announces the error immediately when it appears, without the user needing to navigate to it. `autocapitalize="characters"` prompts mobile keyboards to uppercase input (UX convenience; server still normalises server-side, FR-2.13).

---

### 2.5 Page Wrapper (`frontend/src/app/page.tsx`)

#### Anatomy

```
html[data-theme="dark"]
  body
    PriceStreamProvider[watchlistEmpty]
      main
        header.top-bar (sticky)
          DataSourceLabel[mode]
          ConnectionIndicator[connection]
        section.watchlist-zone
          AddTickerForm[onAdd, onRemove, tickers]
          WatchlistTable[tickers, ticks, connection] | EmptyState
        aside.sprint3-placeholder
          "Trade Ticket and Positions Table (Sprint 3)"
        aside.sprint5-placeholder
          "Chat panel (Sprint 5). Not financial advice."
```

#### Responsibilities of `page.tsx`

- Owns the watchlist state (the list of tickers and their order). This is derived from `GET /api/watchlist` on load and updated optimistically on add/remove.
- Derives `watchlistEmpty: boolean` and passes it to `PriceStreamProvider`.
- Reads `{ ticks, connection, mode }` from `usePriceStreamContext()` in a page-level connector component and passes values down to `DataSourceLabel`, `ConnectionIndicator`, and `WatchlistTable` as props.
- The table, label and indicator are prop-driven and do not call `usePriceStreamContext()` directly — this keeps their unit tests independent of the provider (FR-2.54, D17 in sprint-2 spec §9).

#### Theme

The app uses `data-theme="dark"` on `<html>` (aligned with "Tailwind dark theme" from PRD §8 / idea.md). This is set once in `layout.tsx` or directly on the `<html>` element.

ASSUMPTION A1 (sprint-2 design): the dark theme is the only theme in Sprint 2. Light-mode support is deferred. If the product owner later requires a light theme or a theme toggle, this must be revisited. (See Q-UX-1 below.)

#### Layout tokens

| Element | Class | Rationale |
|---|---|---|
| Top bar | `bg-base-200 px-4 py-2 flex items-center justify-between sticky top-0 z-10` | Elevated surface, sticky |
| Page body | `bg-base-100 min-h-screen` | Standard page base |
| Watchlist zone | `max-w-5xl mx-auto px-4 py-6` | Centred, comfortable max-width |
| Placeholder zones | `border border-dashed border-base-300 rounded-box p-4 my-4 min-h-[240px] text-base-content opacity-50` | Visually distinct but unobtrusive |
| Sprint 5 placeholder | Same as above with `min-h-[320px]` | |

---

## 3. Design Tokens

This section maps design intent to daisyUI semantic tokens. The theme is the built-in `dark` theme. The table below constitutes the design-token specification for Sprint 2.

### 3.1 Colour mapping

| Intent | daisyUI token | Role |
|---|---|---|
| Page background | `base-100` | Main surface |
| Elevated surface (top bar, table header) | `base-200` | |
| Raised UI (card, modal if any) | `base-300` | |
| Body text | `base-content` | On `base-100` or `base-200` |
| Primary action (Add button) | `primary` | One per screen |
| Price up flash (background) | `success` at 25% opacity | Flash tint |
| Price up symbol / text | `success` | ▲ arrow, `text-success` |
| Price down flash (background) | `error` at 25% opacity | Flash tint |
| Price down symbol / text | `error` | ▼ arrow, `text-error` |
| Connection — Connected | `success` | `status-success` |
| Connection — Reconnecting | `warning` | `status-warning` |
| Connection — Disconnected | `error` | `status-error` |
| Stale badge | `warning` | `badge-warning badge-soft` |
| Simulator label dot | `success` | `status-success` |
| Unknown label dot | `warning` | `status-warning` |
| Add-form error | `error` | `alert-error alert-soft` |
| Remove button | `error` ghost | `btn-ghost btn-error` |
| "no price" text | `base-content` at 50% opacity | Muted but present |

### 3.2 Typography

| Use | Tailwind class | Note |
|---|---|---|
| Table cell — price | `font-mono text-sm` | Monospace aligns decimal points |
| Table cell — change | `font-mono text-sm` | Same |
| Table cell — ticker | `font-semibold text-sm` | |
| Label text (DataSourceLabel) | `text-sm` | |
| Indicator text (ConnectionIndicator) | `text-sm` | |
| Form input | `text-sm` | daisyUI `input` default |
| Error message | `text-sm` | daisyUI `alert` default |
| Placeholder zone text | `text-sm italic` | |

### 3.3 Custom theme block (CSS)

The dark theme needs no variables overridden for Sprint 2. Use the built-in `dark` theme as-is.

If a custom theme is added later (Q-UX-1), the following CSS structure applies (all variables are required, per the config skill):

```css
@plugin "daisyui" {
  themes: dark --default --prefersdark;
}
```

For Sprint 2 this is sufficient. The `@plugin "daisyui/theme"` block with custom variables is reserved for Sprint 4 when real-data mode lands and may require distinct branding.

### 3.4 Flash animation CSS (full spec)

Location: `frontend/src/app/globals.css`

```css
@keyframes price-flash-up {
  from { background-color: oklch(var(--color-success) / 0.25); }
  to   { background-color: transparent; }
}
@keyframes price-flash-down {
  from { background-color: oklch(var(--color-error) / 0.25); }
  to   { background-color: transparent; }
}

.price-flash-up {
  animation: price-flash-up 500ms ease-out forwards;
}
.price-flash-down {
  animation: price-flash-down 500ms ease-out forwards;
}

@media (prefers-reduced-motion: reduce) {
  .price-flash-up,
  .price-flash-down {
    animation: none;
  }
}
```

Note: `oklch(var(--color-success) / 0.25)` uses the CSS variable provided by the daisyUI dark theme. If the variable name differs from this pattern in the installed version, the implementer must align with the actual variable name. ASSUMPTION A2: daisyUI 5.7.x exposes `--color-success` as an OKLCH channel set compatible with `oklch(L C H / alpha)` syntax; verify against the installed build.

---

## 4. User Flows

### 4.1 Primary flow: open page, watch prices, add a ticker, remove a ticker

1. **User opens the page** at `http://127.0.0.1:8000`.
   - `page.tsx` renders; `PriceStreamProvider` mounts.
   - `GET /api/watchlist` is called; the response contains `mode: "simulator"` and the 10 default tickers with their last-known prices.
   - `DataSourceLabel` shows "Simulated prices" with a green dot.
   - `ConnectionIndicator` starts as "Reconnecting" (stream not yet open).
   - `WatchlistTable` shows the 10 tickers with prices from the `GET /api/watchlist` response (no flash on load, as these are initial values).

2. **Stream connects** (within ~2 s of page open, FR-2.3).
   - `ConnectionIndicator` transitions to "Connected" (announced by `role="status"` live region).
   - Price events begin arriving. Each `up` event: price cell flashes green with ▲ for 500 ms. Each `down` event: red with ▼. Each `flat` event: no flash, direction column shows —.
   - The "Change since start" column updates in real time from the `change_pct` field of each SSE event.

3. **User adds a ticker** (e.g. BRK-B).
   - User tabs to the input or clicks it.
   - Types "BRK-B".
   - Presses Enter (or Tab to Add button and Enter).
   - The Add button shows loading state.
   - `POST /api/watchlist` returns 201.
   - The input clears. Focus returns to the input.
   - BRK-B appears at the bottom of the table (after the 10 seed tickers) showing "no price" in the price and change cells, and — in the direction column.
   - Within 2 s (FR-2.20) a price event arrives for BRK-B. The price and change cells update. The first event is flat (no flash, per FR-2.49 snapshot semantics).
   - Subsequent events may flash normally.

4. **User removes a ticker** (e.g. NFLX).
   - User tabs to the "Remove NFLX" button or clicks it.
   - `DELETE /api/watchlist/NFLX` is called.
   - On 200, the NFLX row disappears immediately from the table (no reload, FR-2.25).
   - If NFLX had no open position, its price events stop arriving (FR-2.21).

### 4.2 Alternate: rejected add (duplicate or bad format)

1. User submits a ticker already on the watchlist (e.g. "AAPL").
2. `POST /api/watchlist` returns `400 {"error": "AAPL is already on the watchlist"}`.
3. The input retains "AAPL" and gains `input-error` styling (red border).
4. An `alert alert-error alert-soft` div appears below the form with the server's exact error text.
5. `role="alert"` announces the error to screen readers immediately.
6. The table is unchanged; no row is added or removed.
7. The user corrects the input; the error clears on the first keystroke.

For a bad format (e.g. "AAPL1"), the same flow applies with the server's 400 error message.

### 4.3 Alternate: stream drops and recovers

1. The backend stops or the network drops.
2. `EventSource` fires an error.
3. `ConnectionIndicator` transitions to "Reconnecting" (yellow dot + "Reconnecting"), announced by the live region.
4. Every price cell in `WatchlistTable` gains the stale badge: "190.38 [stale]". Last known prices are retained. No cell shows 0 or blank.
5. `usePriceStream` attempts to reopen the stream every 3 s (D6).
6. If the silence timer fires (more than 5 s since the last event, with a non-empty watchlist), the indicator shows "Reconnecting" and the stream is closed and reopened (FR-2.47).
7. When the backend returns and the stream reconnects, `ConnectionIndicator` shows "Connected" (announced).
8. Stale badges clear from all rows immediately. No page reload.

### 4.4 Alternate: reduced motion

1. User has `prefers-reduced-motion: reduce` set.
2. Price events arrive as normal.
3. No background colour animation occurs on any price cell.
4. The direction arrow (▲, ▼, or —) in the Direction column updates as a static text indicator.
5. The inline arrow in the price cell (rendered on every tick) is also visible statically.
6. All other behaviour is unchanged.

### 4.5 Alternate: mode unknown (fetch fails or unrecognised)

1. `GET /api/watchlist` fails or returns a `mode` field that is not the string `"simulator"`.
2. `DataSourceLabel` shows "Data source unknown" with an amber dot.
3. The label never shows "Real market data".
4. If subsequent SSE events carry `mode: "simulator"`, the label updates to "Simulated prices".
5. If all events have an unrecognised mode, the label stays "Data source unknown" for the session.

---

## 5. Accessibility Contract

### 5.1 WCAG 2.2 AA checklist

| Criterion | Component | Requirement | Pass / Fail criteria | Status |
|---|---|---|---|---|
| 1.3.1 Info and Relationships | WatchlistTable | Table headers must be associated with cells | `scope="col"` on all `<th>` elements | Structural — implementer to verify |
| 1.3.3 Sensory Characteristics | ConnectionIndicator | State MUST NOT rely on colour alone | "Connected" / "Reconnecting" / "Disconnected" text always present | Pass (by design) |
| 1.3.3 Sensory Characteristics | WatchlistTable | Direction MUST NOT rely on colour alone | ▲ ▼ — symbols in Direction column and in price cell during flash | Pass (by design) |
| 1.3.3 Sensory Characteristics | DataSourceLabel | Source MUST NOT rely on colour alone | Label text carries full meaning | Pass (by design) |
| 1.3.3 Sensory Characteristics | WatchlistTable | Stale state MUST NOT rely on colour alone | "(stale)" text badge present | Pass (by design) |
| 1.3.3 Sensory Characteristics | AddTickerForm | Error MUST NOT rely on colour alone | Error text in `role="alert"` container | Pass (by design) |
| 1.4.1 Use of Colour | All | Meaning never from colour alone | All states carry text labels or symbols | Pass (by design) |
| 1.4.3 Contrast (Minimum) | DataSourceLabel | Text contrast >= 4.5:1 on background | `text-base-content` on `base-200` | UNVERIFIED |
| 1.4.3 Contrast (Minimum) | ConnectionIndicator | Text contrast >= 4.5:1 | `text-base-content` on `base-200` | UNVERIFIED |
| 1.4.3 Contrast (Minimum) | WatchlistTable — body text | Text contrast >= 4.5:1 | `text-base-content` on `base-100` / `base-200` (zebra) | UNVERIFIED |
| 1.4.3 Contrast (Minimum) | WatchlistTable — up arrow text | `text-success` on flash/base background | daisyUI dark `success` colour on `base-100` | UNVERIFIED |
| 1.4.3 Contrast (Minimum) | WatchlistTable — down arrow text | `text-error` on flash/base background | daisyUI dark `error` colour on `base-100` | UNVERIFIED |
| 1.4.3 Contrast (Minimum) | WatchlistTable — stale badge | `warning-content` on `warning` soft bg | daisyUI badge pair | UNVERIFIED |
| 1.4.3 Contrast (Minimum) | AddTickerForm — error text | `error-content` on `error` soft bg | daisyUI alert pair | UNVERIFIED |
| 1.4.3 Contrast (Minimum) | AddTickerForm — input text | `base-content` on `base-100` | | UNVERIFIED |
| 2.1.1 Keyboard | WatchlistTable — Remove | Keyboard operable | `<button>` reachable by Tab, activatable by Enter/Space | Pass (by design; Tab order from DOM structure) |
| 2.1.1 Keyboard | AddTickerForm | Keyboard operable | Input reachable by Tab; Enter submits | Pass (by design) |
| 2.4.3 Focus Order | Page | Logical focus order | Top bar first, then form, then table rows | Implementer to verify DOM order matches visual order |
| 2.4.7 Focus Visible | AddTickerForm — input | Visible focus ring | daisyUI `input` `:focus-visible` ring | UNVERIFIED in browser |
| 2.4.7 Focus Visible | AddTickerForm — button | Visible focus ring | daisyUI `btn` `:focus-visible` ring | UNVERIFIED in browser |
| 2.4.7 Focus Visible | WatchlistTable — Remove buttons | Visible focus ring | daisyUI `btn` `:focus-visible` ring | UNVERIFIED in browser |
| 4.1.2 Name, Role, Value | ConnectionIndicator | Live region | `role="status"` + `aria-live="polite"` present | Pass (by design) |
| 4.1.2 Name, Role, Value | AddTickerForm — error | Live region | `role="alert"` present | Pass (by design) |
| 4.1.2 Name, Role, Value | WatchlistTable — Remove | Accessible name | `aria-label="Remove [TICKER]"` or matching visible text | Pass (by design) |
| 4.1.2 Name, Role, Value | AddTickerForm — input | Programmatic label | `<label for="add-ticker-input">` with `sr-only` | Pass (by design) |
| 1.4.13 Content on Hover | All | No hover-only content | No tooltips or hover-only elements in Sprint 2 | Pass (by design) |

### 5.2 Reduced motion

FR-2.40: when `prefers-reduced-motion: reduce` is set, the 500 ms CSS animation is disabled and the last direction arrow remains as a static indicator. This satisfies WCAG 2.3.3 Animation from Interactions (AAA, not required but honoured).

### 5.3 Announcements

Screen readers MUST hear:
- Connection state changes (once per transition, not per price event).
- Form submission errors (immediately on appearance, via `role="alert"`).

Screen readers MUST NOT hear:
- Every price update (price cells are not live regions).
- Direction arrow characters (they are `aria-hidden` in the price cell; the Direction column's `aria-label` carries the meaning).

---

## 6. Open Questions

| ID | Tag | Question | Impact | Assumption used |
|---|---|---|---|---|
| Q-UX-1 | [USER] | Is the dark theme the only theme for Sprint 2 and the foreseeable future? The PRD (§8 / idea.md) says "Tailwind dark theme" but does not specify whether a light mode or theme toggle is required. | If a light mode is required, all UNVERIFIED contrast values must be re-checked against the light palette, and the `@plugin "daisyui"` block needs both themes. | ASSUMPTION A1: dark theme only. Design built against `data-theme="dark"`. |
| Q-UX-2 | [USER] | Should the "not financial advice" note in the Sprint 5 placeholder be styled differently (e.g. smaller, muted) from how it will appear in the final chat panel? Or is the placeholder text sufficient until Sprint 5 lands? | Affects only Sprint 2's placeholder zone appearance; low impact. | ASSUMPTION A3: plain placeholder text is sufficient. The note will be restyled in Sprint 5. |
| Q-UX-3 | [PM] | The sprint-2 spec describes the `WatchlistTable` "no price" state as distinct from the stale state. Should a ticker that has never received a price (e.g. just added, first event pending) show a loading indicator (skeleton / spinner) rather than the static "no price" text? | Affects the AddTickerForm success flow — users may be confused if BRK-B shows "no price" after a successful add. | ASSUMPTION A4: "no price" text as specified in FR-2.38 / EC-2.26. No skeleton. |
| Q-UX-4 | [PM] | The change column formula `(price - baseline) / baseline` can produce values like "+0.20%" after only one or two cycles from start. Is it desirable to show "0.00%" at the very start (before any cycle event) rather than computing change from the snapshot price? | Covered by spec (FR-2.36: every ticker reads 0.00% at start); this is a clarification for the implementer. | No gap — FR-2.36 is clear. Listed here for implementer attention only. |

---

## 7. Compliance Statement

| Constitution Principle | How this design meets it | Conflict? |
|---|---|---|
| I. Explicit Consent for AI Changes | Sprint 2 has no AI path; no proposal, confirm or reject controls appear. | No conflict. |
| II. Core Features Survive Failure | The layout reserves space for the chat panel (Sprint 5) without depending on it. The watchlist and price stream are independent of any LLM. | No conflict. |
| III. Honest Data Display | "Simulated prices" label persistent in the top bar on every view. "Data source unknown" shown when mode is missing or unrecognised — never "Real market data". "Change since start" column header derived from mode (not hardcoded). Stale markers on every price row when connection is not Connected. "no price" shown for null prices, never 0. Direction shown by ▲/▼/— symbols alongside every colour cue. | No conflict. All MUST rules met by design. |
| IV. Money Integrity | The design displays price and change values as strings from the backend. It performs no decimal arithmetic in the UI (FR-2.35 computation is done server-side, D4). No float conversion occurs in the change % display path (`format.ts` consumes the backend string). | No conflict. |
| V. Atomic, Idempotent, Server-Validated | The UI sends add/remove requests and shows the server's response. It does not enforce format rules client-side as a substitute for server-side validation (NFR-2.6). The error display shows the server's exact message, not a client-constructed one. | No conflict. |
| VI. Local-Only, Secret-Safe | No secrets appear in the UI. No MASSIVE_API_KEY or OPENROUTER_API_KEY values are shown. The "not financial advice" placeholder note does not inadvertently disclose any data. | No conflict. |
| VII. Testable by Design | Every component is prop-driven; `WatchlistTable`, `DataSourceLabel`, `ConnectionIndicator`, and `AddTickerForm` each accept explicit props and do not call context hooks directly, enabling unit tests without the provider (FR-2.54, D17). The `PriceStreamProvider` is tested separately. | No conflict. |
| Additional: NFR-8 (Accessibility) | Keyboard-operable: Add form and Remove buttons are standard `<button>` and `<input>` elements reachable by Tab. AA contrast: targets stated for every text element; all marked UNVERIFIED pending browser render. Color-not-alone: every state has a text or symbol companion. | No conflict by design. Contrast values are UNVERIFIED — see Verification still to run. |
| Additional: NFR-7 (Honesty of display) | Every stale, missing, and unknown state has a distinct visible marker in words. No silent defaults. | No conflict. |

---

## 8. Verification Still to Run

These checks cannot be performed without a running browser build. They MUST be completed before the Sprint 2 UI is accepted.

| Check | What to verify | Component | Target |
|---|---|---|---|
| V-1 | Contrast ratio: `text-base-content` on `base-200` (top bar text) | DataSourceLabel, ConnectionIndicator | >= 4.5:1 (UNVERIFIED) |
| V-2 | Contrast ratio: `text-base-content` on `base-100` (table body text) | WatchlistTable | >= 4.5:1 (UNVERIFIED) |
| V-3 | Contrast ratio: `text-base-content` on `base-200` (zebra rows) | WatchlistTable | >= 4.5:1 (UNVERIFIED) |
| V-4 | Contrast ratio: `text-success` on `base-100` / flashed background | WatchlistTable — up arrow | >= 4.5:1 (UNVERIFIED) |
| V-5 | Contrast ratio: `text-error` on `base-100` / flashed background | WatchlistTable — down arrow | >= 4.5:1 (UNVERIFIED) |
| V-6 | Contrast ratio: `warning-content` text on `badge-warning badge-soft` background | WatchlistTable — stale badge | >= 4.5:1 (UNVERIFIED) |
| V-7 | Contrast ratio: `error-content` text on `alert-error alert-soft` background | AddTickerForm — error | >= 4.5:1 (UNVERIFIED) |
| V-8 | Visible focus ring on input, Add button, Remove buttons | All interactive elements | Ring must be visible at 2:1 contrast minimum vs adjacent colours (WCAG 2.4.11 — AA) |
| V-9 | `prefers-reduced-motion: reduce` — no animation on flash; static arrow visible | WatchlistTable | No animation fires; ▲/▼ static |
| V-10 | `role="status"` live region announces state changes exactly once per transition, not per price event | ConnectionIndicator | 1 announcement per transition |
| V-11 | Single `EventSource` opened for the whole page | `PriceStreamProvider` | Exactly 1 instance; no duplication on reconnect |
| V-12 | daisyUI CSS variable name `--color-success` is a valid OKLCH channel set (for flash animation `oklch(var(...) / 0.25)`) | globals.css | Flash renders with the expected colour |
| V-13 | Tab order matches visual order (top bar → form → table rows) | Page | Screen reader and keyboard navigate in expected order |

---

## 9. Decisions

| ID | Decision | Basis |
|---|---|---|
| UXD-1 | Dark theme (`data-theme="dark"`) is the default in Sprint 2. | PRD §8 / idea.md "Tailwind dark theme"; ASSUMPTION A1. |
| UXD-2 | `btn-primary` is used only for the Add Ticker button (the one primary action on the Sprint 2 page). The Remove button uses `btn-ghost btn-error`. | daisyUI color rule 10: `primary` for the one leading element per screen. |
| UXD-3 | Direction is shown in two places: a Direction column (static, always visible) and an inline arrow in the price cell during a flash. This satisfies "direction MUST NOT rely on colour alone" while the flash is active and after it fades. | Constitution III; FR-2.32; NFR-2.11. |
| UXD-4 | Stale state is a `badge badge-warning badge-soft badge-xs` with the text "stale" inside the price cell, rather than a full-row background tint. A text badge is the most accessible non-colour signal and is easy to clear on reconnect. | Constitution III; NFR-2.16; FR-2.43. |
| UXD-5 | The "not financial advice" note is placed in the Sprint 5 placeholder zone today, so its position and vertical weight are established before Sprint 5 code lands. | Constitution III / FR-51 (note must be visible in the chat panel; reserving the space now prevents layout surprises). |
| UXD-6 | Price cells are NOT live regions (`aria-live`). Screen-reader announcement of every price tick (~2/s per ticker) would be unusable. Connection state changes (once per transition) ARE announced via the live region. | NFR-2.15; EC-2.29; usability judgement. |
| UXD-7 | The `AddTickerForm` clears the input and returns focus to it on success, so the user can immediately add another ticker without any mouse interaction. | FR-2.27; NFR-2.8; ASSUMPTION A5 (no explicit spec rule on post-success focus). |
| UXD-8 | The error message in `AddTickerForm` is dismissed on the first keystroke in the input (not on blur). This prevents the error from persisting visibly while the user types a correction. | FR-2.26; ASSUMPTION A6. |
| UXD-9 | `WatchlistTable` and the form receive state as props and do not call `usePriceStreamContext()` directly. A page-level connector reads the context and passes values down. | FR-2.54; sprint-2 spec D17; enables unit tests without the provider. |
