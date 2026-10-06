# Trade Digital Assistant: UX design

**Status:** draft  **Track:** default  **Sources:** `planning/product-req-document(PRD).md` §1–§7, `planning/constitution.md` v1.0.0, `planning/specs/sprint-2.md`, `agent-docs/idea.md`, `agent-docs/ux-designer/README.md` (empty)  **Stack constraint:** Next.js static export, daisyUI 5 + Tailwind CSS 4, single page on port 8000

---

## 0. Summary

This document covers the Sprint 2 user interface only: the simulated price stream, watchlist management, the data-source label and the connection indicator. It does not cover Sprint 3 (trade ticket, positions table) or Sprint 6 (chat panel). The primary user is a trading learner (P-1) who opens the page to watch simulated prices move and to practise adding and removing tickers. The single screen — the watchlist page — leads with the price table as the dominant element in a fixed-header, single-column layout. The two design decisions most worth the owner's attention are UXD-1 (dark vs light theme) and UXD-3 (lucide icon set as the direction cue).

---

## 1. Users and constraints

| Item | Content | Basis |
|---|---|---|
| Primary user | P-1 Learner: a person learning to trade at their own machine, building a small simulated portfolio over several sessions | PRD §4 |
| Secondary user | P-2 Demo operator: fast start, deterministic mock LLM, clear mode label | PRD §4 |
| Main task and decision | Watch prices update; decide which tickers to follow; understand when data is simulated vs real | PRD §2 (problem statement), US-1 to US-5 |
| Device and width range | Desktop primary (≥ 1024 px). Tablet (768–1023 px) and mobile (≤ 640 px) are supported with horizontal scroll on the table. Windows is P2. | PRD §8 stack constraint, NFR-4; ASSUMPTION A1 |
| Constitution rule: honest labelling | The UI MUST persistently show "Simulated prices" or "Data source unknown"; "Real market data" is never shown unless the backend confirms it | Constitution III, FR-2.28–FR-2.31 |
| Constitution rule: non-colour cues | Direction (up/down/flat) and stale state MUST each carry a text or shape cue in addition to colour | Constitution III, NFR-2.11, NFR-2.16 |
| Constitution rule: "no price" text | A ticker with no price MUST show "no price", never 0 | Constitution III, FR-2.38 |
| Constitution rule: destructive token | Remove actions use `action.destructive` / `btn-error`, never `btn-primary` | `brand-and-operations.md` token-by-intent rule |
| Constitution rule: no emoji | No emoji anywhere in UI, code or copy | `brand-and-operations.md` absolute rule |
| Constitution rule: keyboard operability | Add form and remove controls MUST be operable by keyboard alone | NFR-8, FR-2.27 |
| Constitution rule: AA contrast | All text and UI elements MUST meet WCAG 2.2 AA contrast | NFR-8, NFR-2.9, NFR-2.12 |
| Constitution rule: live region | Connection state changes MUST be announced via `role="status"` | NFR-2.15 |

### Assumptions

| ID | Assumption | Why it matters | Basis |
|---|---|---|---|
| A1 | Desktop (≥ 1024 px) is the primary width; mobile is secondary | Drives column strategy; mobile uses horizontal scroll rather than hiding columns | PRD §4 P-1 "sits at their own machine" |
| A2 | No brand style, visual identity or colour palette is specified | Dark theme (UXD-1) is the designer's choice; owner must confirm or reject | `agent-docs/ux-designer/README.md` is empty |
| A3 | lucide-react is not yet installed in `frontend/package.json` | Must be added as a dependency in Sprint 2 | No existing frontend code to verify against |
| A4 | The Sprint 1 UI shell uses no CSS framework yet | daisyUI 5 + Tailwind CSS 4 are introduced in Sprint 2 as the design system | PRD §8 (stack to be confirmed by Sprint 1 deliverable); Sprint 2 spec lists `frontend/package.json` in Touches |

---

## 2. Information architecture

```mermaid
flowchart TB
    Root["<html data-theme='dark'>"]
    Root --> Layout["layout.tsx (daisyUI theme, global CSS)"]
    Layout --> Page["page.tsx (PriceStreamProvider wraps all)"]
    Page --> Header["Fixed header bar"]
    Header --> Label["DataSourceLabel"]
    Header --> Indicator["ConnectionIndicator (role=status)"]
    Page --> Main["Main content (pt = header-height)"]
    Main --> AddForm["AddTickerForm (input + submit + inline error)"]
    Main --> Table["WatchlistTable (table of tickers)"]
    Table --> Row["WatchlistRow × N (price, change %, remove)"]
    Page --> Context["PriceStreamProvider / usePriceStreamContext"]
    Context -.->|"ticks, connection, lastEvent, mode"| Label
    Context -.->|"ticks, connection, lastEvent, mode"| Indicator
    Context -.->|"ticks, connection, lastEvent, mode"| Table
```

The page uses one `EventSource` to `/api/stream/prices` through the `PriceStreamProvider`. Every component that reads prices calls `usePriceStreamContext()` and never `usePriceStream` directly (FR-2.55). The watchlist state (the list of tickers and whether it is empty) lives in `page.tsx` and is passed as props to `WatchlistTable` and as `watchlistEmpty: boolean` to `PriceStreamProvider` (FR-2.54).

---

## 3. Key flows

### Flow 1 — First-open, prices populate

```mermaid
flowchart LR
    Open["User opens page"] --> Connect["EventSource opens"]
    Connect --> Reconnecting["Indicator: Reconnecting"]
    Reconnecting --> Open2["onopen fires"]
    Open2 --> Connected["Indicator: Connected"]
    Connected --> Snapshot["Snapshot events arrive (no flash)"]
    Snapshot --> Prices["Table populated with 10 tickers, 0.00% each"]
    Prices --> CycleEvents["Cycle events: prices flash up/down"]
```

### Flow 2 — Add a ticker

```mermaid
flowchart LR
    Type["User types 'BRK-B' in input"] --> Submit["Press Enter or click Add"]
    Submit --> Loading["Button: loading state"]
    Loading --> Request["POST /api/watchlist {ticker: 'BRK-B'}"]
    Request -- 201 --> NewRow["New row appears, input clears"]
    Request -- 400 --> Error["Inline error shows server message, input stays"]
```

### Flow 3 — Remove a ticker

```mermaid
flowchart LR
    Focus["Tab to or click remove icon for AAPL"] --> Activate["Press Enter or click"]
    Activate --> Delete["DELETE /api/watchlist/AAPL"]
    Delete -- 200 --> Gone["Row disappears"]
    Delete -- 404 --> NoChange["Row stays (should not happen in normal flow)"]
```

### Flow 4 — Stream drops

```mermaid
flowchart LR
    Drop["EventSource: onerror or CLOSED"] --> Stale["All price cells: stale badge appears"]
    Stale --> Recon["Indicator: Reconnecting"]
    Recon --> Retry["Hook reopens EventSource after 3 s"]
    Retry -- connects --> Clear["Stale badges clear, indicator: Connected"]
    Retry -- fails --> Recon
```

### Flow 5 — Silence timeout (non-empty watchlist)

```mermaid
flowchart LR
    StreamOpen["Stream open, events arriving"] --> Silence["> 5 s of no events"]
    Silence --> Close["Hook: close stream"]
    Close --> Stale2["All prices stale, Indicator: Reconnecting"]
    Stale2 --> Reopen["EventSource reopened"]
    Reopen -- events arrive --> Clear2["Stale badges clear, indicator: Connected"]
```

---

## 4. Screen inventory

| ID | Screen | Purpose | FRs covered | Priority | File |
|---|---|---|---|---|---|
| S01 | Watchlist page | Watch prices, manage watchlist, see data-source and connection status | FR-2.1, FR-2.3, FR-2.4, FR-2.9, FR-2.13–FR-2.47, FR-2.54, FR-2.55 | P0 | [screens/S01-watchlist-page.md](screens/S01-watchlist-page.md) |

### FRs with no direct UI

| FR | Reason | Handled by |
|---|---|---|
| FR-2.2 | Cash is DB-level only in Sprint 2; no cash figure on-screen until Sprint 3 | Backend seed check |
| FR-2.5, FR-2.6 | Stream event shape; no UI | `usePriceStream.ts` logic |
| FR-2.7, FR-2.8 | Simulator price floor and cycle speed; no UI | Backend simulator |
| FR-2.10, FR-2.11, FR-2.12 | Price persistence, seed prices, money representation; no UI | Backend store |
| FR-2.18 | Server-side only: no unhandled 500 | Backend watchlist route |
| FR-2.48 | Heartbeat comment; no UI effect beyond the silence rule (FR-2.47) | `usePriceStream.ts` |
| FR-2.49, FR-2.50, FR-2.51, FR-2.52, FR-2.53 | Backend/provider interfaces; no direct UI | Backend market module |
| NFR-2.2, NFR-2.3, NFR-2.4, NFR-2.5, NFR-2.6, NFR-2.7 | Server-side non-functional; no direct UI | Backend |
| NFR-2.14 | Decimal arithmetic; no UI | `format.ts` + backend |
| NFR-2.17 | Server-side subscription release; no UI | Backend stream handler |

---

## 5. Design system summary

**Layout grid:** single-column, centred `max-w-5xl` content area, `px-8` horizontal padding on desktop, `px-4` on mobile. Fixed header bar 40 px tall; body content gets `pt-12` to clear it.

**Colour roles (dark theme):**
- `base-100`: page background (near-black)
- `base-200`: header bar, table header row (slightly elevated surface)
- `base-content`: all body text
- `success`: up-tick flash, gain text, "Connected" dot
- `error`: down-tick flash, loss text, "Disconnected" dot, remove button hover
- `warning`: stale badge, "Reconnecting" dot
- `primary`: add button, focus rings

**Type scale:** display (18 px/600), label (12 px/500, caps-style for status items), body (14 px/400), body-mono (14 px, tabular-nums for prices), caption (12 px/400 for errors and headers), badge (11 px/500). No custom web font.

**Spacing rhythm:** 4 px base unit (`space-1` through `space-16`). Table cells: `px-3 py-2`. Section gap: `mb-4`. Header: `px-6 py-2`.

**Component set:** daisyUI `table table-sm`, `input input-sm`, `btn btn-primary btn-sm` (add), `btn btn-error btn-ghost btn-xs` (remove), `badge badge-warning badge-sm badge-soft` (stale), `status status-{success|warning|error} status-sm` (connection dots). All component choices use their `*-sm` or `*-xs` variant to keep the table compact. lucide-react provides `ChevronUp`, `ChevronDown`, `Minus` icons for price direction (UXD-3); connection dots use daisyUI `status`, no lucide dependency needed there.

**Flash animation:** two CSS keyframe classes (`animate-flash-up`, `animate-flash-down`) applied and removed per price update in the same render pass. Disabled under `prefers-reduced-motion: reduce`.

Detail in [design-tokens.md](design-tokens.md).

---

## 6. Accessibility

**Keyboard order:** add-form input → add button → row 1 remove → row 2 remove → ... All controls are native `<button>` and `<input>` elements; no custom keyboard handling.

**Colour-independence:** every colour cue is paired with a text or shape cue (Constitution III, NFR-2.11, NFR-2.16). See the colour-independence table in S01 § 6.

**Target sizes:** all interactive elements ≥ 32 px tall (daisyUI `btn-sm`, `input-sm`), meeting WCAG 2.5.8 minimum of 24 px. `UNVERIFIED` — requires inspection of the rendered button dimensions.

**Reduced motion:** flash animations suppressed by `prefers-reduced-motion: reduce`; static direction arrows remain. `UNVERIFIED` — requires manual browser test.

**Screen-reader notes:**
- Connection indicator: `role="status"` so each state change is announced politely (NFR-2.15).
- Inline add error: `role="alert"` so the rejection reason is announced immediately (NFR-2.8).
- Direction icons: `aria-hidden="true"` to avoid double-announcing.
- Remove buttons: `aria-label="Remove {TICKER}"` to disambiguate.

**Live update note:** price updates do NOT get announced via a live region. A 2 Hz update rate for 10 tickers would produce 20 announcements per second, which is unusable. The data is available visually; screen-reader users can navigate the table manually.

---

## 7. Content and copy

**Voice (three adjectives):**
- *Clear* — "Simulated prices" not "Data source: Simulator mode active". Words are plain.
- *Honest* — "Data source unknown" rather than defaulting to "Simulated prices" when the mode cannot be confirmed. The constitution requires this.
- *Concise* — "Add" not "Add ticker to watchlist". "no price" not "Price data not available".

**Error formula (from `brand-and-operations.md`):** what happened → (optionally) why → how to fix.
- Example add-form error: "AAPL is already on your watchlist." (what happened; fix is implicit: choose a different ticker).

**Glossary:**
- Use: "watchlist", "ticker", "simulated prices", "price", "change since start", "stale"
- Avoid: "portfolio" (Sprint 3+), "symbol" (backend term, use "ticker" in copy), "real-time" (always false in simulator mode), "gain"/"loss" (Sprint 3; Sprint 2 shows change % only)

**Standing labels (exact, from constitution and spec):**
- `"Simulated prices"` — FR-2.29
- `"Data source unknown"` — FR-2.30
- `"Connected"` — FR-2.41
- `"Reconnecting"` — FR-2.41
- `"Disconnected"` — FR-2.41
- `"Change since start"` — FR-2.34
- `"no price"` — FR-2.38

---

## 8. Responsive rules

| Width | Layout change |
|---|---|
| ≥ 1024 px (desktop) | Full layout; table with all 4 columns; add form in one row (input left, button right) |
| 768–1023 px (tablet) | Same layout; `table-sm` already applied; no column changes |
| ≤ 640 px (mobile) | Add form stacks vertically (input full-width, button full-width below); table is `overflow-x-auto` with all columns; header bar wraps to two lines if needed |
| All widths | Fixed header always visible; `pt-12` on the page body clears it |
