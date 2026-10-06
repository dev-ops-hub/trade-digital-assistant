# UX decisions

Every decision is `Proposed` until the project owner sets it to `Accepted` or `Rejected`. A changed decision is never deleted: it becomes `Superseded by UXD-<n>`.

| ID | Title | Status | Screens |
|---|---|---|---|
| UXD-1 | Dark vs light theme default | Proposed | S01 |
| UXD-2 | Status bar placement | Proposed | S01 |
| UXD-3 | Price direction indicator form | Proposed | S01 |
| UXD-4 | Stale marker form | Proposed | S01 |
| UXD-5 | Remove control placement and style | Proposed | S01 |
| UXD-6 | Add-ticker form placement | Proposed | S01 |
| UXD-7 | Flash animation approach | Proposed | S01 |
| UXD-8 | Empty watchlist state | Proposed | S01 |

---

## UXD-1: Dark vs light theme default

**Status:** Proposed  **Cost to reverse:** medium  **Trace:** PRD §1 (learner persona P-1), PRD §4 P-1, ASSUMPTION A1

**Context.** The product is a trading workstation. Trading terminals are conventionally dark. However, P-1 is a learner, not a power trader, and a light theme can be easier to read in a well-lit room. The PRD names no brand aesthetic. daisyUI ships `light` and `dark` built-in themes; the default theme is toggled with `data-theme` on `<html>`.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen): dark theme (`data-dark` default) | Familiar trading-terminal feel; green/red flash colours read more naturally against dark surfaces; aligns with the `data-dashboard` reference | Learners may be less comfortable with dark UIs than experienced traders |
| B: light theme (`data-light` default) | More accessible in bright environments; larger AA contrast headroom for body text | Green-on-white and red-on-white flash colours require careful contrast tuning; departs from trading conventions |

**Decision.** Default to the daisyUI `dark` built-in theme with the `data-theme="dark"` attribute on `<html>`.

**Rationale.** The product is framed as a trading workstation and the primary output (price table) is data-dense; dark-background terminals are the established pattern and reduce glare from a continuously updating table. daisyUI `dark` provides well-tested semantic colours for success and error states that already meet AA contrast on dark surfaces. Theme switching is a future enhancement (Sprint 8 accessibility pass) and does not need to be in scope now.

**Consequences.** The token table in `design-tokens.md` documents all colour roles for the dark theme only. Sprint 8 can add a light-mode toggle by swapping `data-theme`. Each design check in README.md must be verified against the dark palette.

---

## UXD-2: Status bar placement

**Status:** Proposed  **Cost to reverse:** low  **Trace:** FR-2.29, FR-2.41, NFR-2.9, NFR-2.16, Constitution III

**Context.** The constitution requires the data-source label to be persistent on every view (FR-2.29) and the connection indicator to be visible at all times (FR-2.41). Sprint 3 will add a trade ticket and a positions table to the same page; the status bar must stay visible as page content grows.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen): fixed top header bar containing label + indicator | Always visible regardless of scroll; a single bar pairs the two mandatory status items so neither can be accidentally removed; matches the way trading terminals keep status in a toolbar | Reduces vertical content area by ~40 px |
| B: inline above the watchlist table | No fixed-height cost; simpler layout | Scrolls out of view; violates FR-2.29 (persistent on every view) |

**Decision.** Place both the data-source label and the connection indicator in a fixed-position header bar at the top of the viewport.

**Rationale.** FR-2.29 requires a persistent label; a fixed header is the canonical way to implement "always visible" on a single-page layout. Pairing the label and the indicator in one bar (A) is also the least surprising position for a user coming from trading tools. The viewport cost is small and the content area still accommodates a full table.

**Consequences.** The header bar is designed in S01. Sprints 3 and beyond must not add a second fixed header that would obscure it. Body content gets `pt-[header-height]` padding.

---

## UXD-3: Price direction indicator form

**Status:** Proposed  **Cost to reverse:** low  **Trace:** FR-2.32, NFR-2.11, Constitution III, NFR-8

**Context.** Constitution III and NFR-2.11 forbid relying on colour alone for direction. Each price event must be accompanied by an arrow or sign. The spec requires green for up and red for down (FR-2.32). Two presentation choices: a text character (▲/▼/—) or an inline SVG icon. This decision applies to the direction indicator in the price cell only; connection indicator and data-source label dots use the daisyUI `status` component (that choice follows automatically from daisyUI's component vocabulary and is not a decision here).

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen): inline SVG `ChevronUp` / `ChevronDown` / minus from lucide, `currentColor`, paired with the flash colour | Crisp at all resolutions; scales without blurring; matches `brand-and-operations.md` icon-system rule (lucide, `currentColor`) | Adds SVG markup to each cell; requires explicit `aria-hidden` |
| B: Unicode text arrow ▲ / ▼ / — | No dependency; inherits font colour | Rendering varies across platforms; does not satisfy `components/icon-system.md` governed icon rule |

**Decision.** Use lucide `ChevronUp` / `ChevronDown` / minus (`Minus`) inline SVG icons in the price cell, coloured with `currentColor` (so they inherit the flash colour), with `aria-hidden="true"` because direction is also conveyed by the change-% text.

**Rationale.** The `brand-and-operations.md` rules mandate lucide as the icon set and forbid Unicode substitutes; this is a binding guideline from `agent-docs/ux-designer`. The non-colour cue is met because each arrow is a visible shape independent of colour, satisfying NFR-2.11. `aria-hidden` avoids double-announcing direction (the change-% text "+0.20%" is already screen-readable). The connection dots and data-source dot use daisyUI `status status-{success|warning|error} status-sm` which is the purpose-built daisyUI component for online/offline-style indicators and requires no extra dependency.

**Consequences.** The `lucide-react` package must be added to `frontend/package.json` if not already present. The icon renders at 16 px inside a table cell. The `status` component needs no additional dependency.

---

## UXD-4: Stale marker form

**Status:** Proposed  **Cost to reverse:** low  **Trace:** FR-2.43, NFR-2.16, Constitution III, NFR-8

**Context.** When the stream is disconnected every price must show a visible stale marker (FR-2.43) that is text, not colour alone (NFR-2.16). The marker must clear when the stream reconnects (FR-2.44).

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen): daisyUI `badge badge-warning badge-sm badge-soft` with text "stale" beside the price string | Semantic colour (`warning`) communicates caution without being alarming; `badge` component is readable on dark backgrounds; the word "stale" is self-describing without colour | Adds 40 px to the price cell width; slightly noisier table when all rows are stale |
| B: italic "stale" text appended to the price | No extra component | No semantic colour differentiation; harder to spot at a glance |
| C: whole-row background tint | Easy to see all stale rows at once | Colour-only cue; violates NFR-2.16 |

**Decision.** Use a daisyUI `badge badge-warning badge-sm badge-soft` labelled "stale" in the price cell, appearing only when the row is stale.

**Rationale.** The badge provides a non-colour cue (the text "stale") plus semantic colour (warning amber) that works on the dark surface, satisfying NFR-2.16. It is compact and row-local, so reconnecting a single ticker clears only that row's badge (FR-2.44). Option C is ruled out by NFR-2.16.

**Consequences.** The price cell in `WatchlistTable` must conditionally render the badge; this is captured in the states table of S01.

---

## UXD-5: Remove control placement and style

**Status:** Proposed  **Cost to reverse:** low  **Trace:** FR-2.25, FR-2.27, NFR-8, Constitution III (destructive token rule)

**Context.** Each watchlist row needs a remove control. The control must be keyboard-operable (FR-2.27) and must use the destructive token (brand-and-operations rule: destructive action uses `action.destructive`, never `action.primary`).

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen): `btn btn-error btn-ghost btn-xs` icon button with lucide `X`, `aria-label="Remove TICKER"` in the rightmost table column | Keyboard-focusable `<button>`; destructive styling via `btn-error`; icon-only keeps the table compact | Icon-only requires `aria-label` for screen readers |
| B: text "Remove" `btn btn-error btn-xs` | More obvious affordance | Takes more column width; makes a narrow table worse |

**Decision.** Use a `btn btn-error btn-ghost btn-xs` icon button with `aria-label="Remove {TICKER}"` in the last column.

**Rationale.** The destructive token rule (brand-and-operations.md, token-by-intent) mandates `btn-error` for remove, not `btn-primary`. The ghost variant keeps the button visually quiet in the table without losing semantic colour on hover/focus. `aria-label` satisfies the screen-reader requirement. `btn-xs` fits a table row.

**Consequences.** Each row's `aria-label` is dynamically set to the ticker, so remove actions are unambiguous for keyboard users who Tab through a long list.

---

## UXD-6: Add-ticker form placement

**Status:** Proposed  **Cost to reverse:** low  **Trace:** FR-2.24, FR-2.26, FR-2.27, NFR-2.8

**Context.** The add form must be visible without scrolling so the learner can try tickers immediately. The inline error (FR-2.26) must appear next to the form, as text (NFR-2.8).

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen): form row above the watchlist table, full width | Immediate discovery; error text appears inline without covering the table | Takes vertical space above the table |
| B: form in a floating FAB / modal | Saves vertical space | Hides the action; extra interaction step; error inside modal obscures list |

**Decision.** Place the add form in a full-width row above the table, with the error appearing inline to the right of the submit button.

**Rationale.** For a learner exploring the app for the first time, discoverability of the add form matters more than saving vertical space. FR-2.26 requires the error to show "next to the form"; an inline row layout makes this natural.

**Consequences.** The page layout has three stacked sections: fixed header, add-form row, watchlist table. Sprint 3's trade ticket will sit below the watchlist table.

---

## UXD-7: Flash animation approach

**Status:** Proposed  **Cost to reverse:** low  **Trace:** FR-2.32, FR-2.40, NFR-2.12, NFR-2.13, Constitution III

**Context.** Each price update must flash green for up and red for down, fading over ~500 ms (FR-2.32). When the user prefers reduced motion (FR-2.40), the flash must not run; instead a static direction arrow stays visible.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen): CSS `@keyframes` applied via a short-lived class on the price cell (`animate-flash-up` / `animate-flash-down`), removed after 500 ms; `@media (prefers-reduced-motion: reduce)` sets `animation: none` | Isolated to the cell; 500 ms duration; framework-agnostic; no timer in JS beyond the class-swap | The class must be re-added on the *next* event even if direction unchanged, requiring the React component to reset it (unmount/remount or key change) |
| B: inline React `style` with a JS `setTimeout` that clears the colour | Simple; no CSS class juggling | Requires JS timer in the render path; violates NFR-2.13 ("no timer in the path") |

**Decision.** Use a CSS keyframe animation triggered by a short-lived class on the price cell. The component adds the class in the same render pass as the price update (satisfying NFR-2.13) and removes it after 550 ms (slightly longer than the animation so the fade completes).

**Rationale.** NFR-2.13 requires the price to render "with no timer, debounce or throttle in the path". The flash class is applied in the same render as the price; the removal timer starts after the render, not before. `prefers-reduced-motion: reduce` in the global CSS sets `animation-duration: 0.01ms` on these classes, leaving the direction arrow as the only cue (FR-2.40).

**Consequences.** Two keyframe animations (`flash-up`: bg fades from `bg-success/30` to transparent; `flash-down`: `bg-error/30`) are added to the global CSS. The token `motion.flash-duration` is set to `500ms`.

---

## UXD-8: Empty watchlist state

**Status:** Proposed  **Cost to reverse:** low  **Trace:** FR-2.1 (never empty on first start), EC-2.25 (can be emptied), FR-2.48

**Context.** The spec allows the learner to remove all 10 tickers, leaving an empty watchlist (EC-2.25). The stream then sends heartbeats only; the UI should still show the header, add form and a helpful empty-state message.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen): replace the table body with a centred empty-state text row inside the table wrapper: "Your watchlist is empty. Add a ticker above to get started." | In-context; learner knows exactly where to act; does not remove the table chrome | None material |
| B: hide the table entirely | Slightly simpler | Removes the column headers, which are reference content when adding the first ticker back |

**Decision.** Keep the table chrome visible and replace the `<tbody>` with a single `<tr>` containing a centred message: "Your watchlist is empty. Add a ticker above to get started."

**Rationale.** Keeping the table chrome (column headers) visible gives the learner a reference frame for what columns will appear. The empty-state formula from `brand-and-operations.md` ("explain the value → guide to first action") is followed directly.

**Consequences.** The `WatchlistTable` component accepts a `tickers` prop; when it is empty it renders the message row instead of data rows.
