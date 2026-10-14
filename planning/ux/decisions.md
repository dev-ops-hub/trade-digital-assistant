# UX decisions

Every decision is `Proposed` until the project owner sets it to `Accepted` or `Rejected`. A changed decision is never deleted: it becomes `Superseded by UXD-<n>`.

| ID | Title | Status | Screens |
|---|---|---|---|
| UXD-1 | One terminal screen (S01) with reserved-region extension model | Accepted | S01 |
| UXD-2 | Dark-only "terminal" theme, no light/dark toggle | Accepted | S01 |
| UXD-3 | Dense 12-column shell: header + watchlist rail + main stage + chat dock + disclaimer strip | Accepted | S01 |
| UXD-4 | Total portfolio value is the lead element | Accepted | S01 |
| UXD-5 | Compact terminal density class (table-xs, tabular numerals, tight rows) | Accepted | S01 |
| UXD-6 | daisyUI component vocabulary per region | Accepted | S01 |
| UXD-7 | Price flash is a background tint, 500 ms, restart-on-change, success/error | Accepted | S01 |
| UXD-8 | Connection dot always carries a text label (no colour alone) | Accepted | S01 |
| UXD-9 | Backend error text surfaced verbatim in an inline slot (no reword, no toast, no client validation) | Accepted | S01 |
| UXD-10 | Sparkline is a hand-drawn inline SVG, trend-coloured, sign carried in its accessible name | Accepted | S01 |
| UXD-11 | Main chart is the client-accumulated SSE series rendered large; selection wears the `primary` accent | Accepted | S01 |
| UXD-12 | Heatmap is a DOM-rectangle treemap: area = weight, tint = P&L sign, signed $ on every tile | Accepted | S01 |
| UXD-13 | Positions table renders backend fields verbatim (no client recalc); P&L/% neutral text with an explicit sign | Accepted | S01 |
| UXD-14 | Trade bar: no confirmation, disabled while in-flight, ticker trimmed/uppercased; Buy = secondary, Sell = neutral, side carried by the word | Accepted | S01 |
| UXD-15 | P&L chart is a neutral single-series total-value line with a zero/cost reference; unbounded series rendered lazily | Accepted | S01 |
| UXD-16 | Disclaimer strip: persistent, non-dismissible, exact copy (constitution III) | Accepted | S01 |
| UXD-17 | Chat dock envelope-rendering contract: message verbatim, confirmations/failures as distinct inline blocks, persistence notice, non-200 keeps typed text | Accepted | S01 |
| UXD-18 | Watchlist row is click-to-select (remove control does not trigger selection); selection = `primary` accent | Accepted | S01 |

---

## UXD-1: One terminal screen (S01) with reserved-region extension model

**Status:** Accepted  **Cost to reverse:** high  **Trace:** ADR-002 (static export, no routing); PRD §2 (single-page Bloomberg-style terminal); FR-15, FR-21 (this sprint), FR-16–FR-21b (Sprint 6), FR-22–FR-28 (Sprint 8)

**Context.** The product is a self-hosted, single-user, single-page trading terminal with no login and no route changes (idea.md §10; PRD §1–2). Sprint 5 designs only the watchlist panel (US-11) and header (US-16), but Sprint 6 and Sprint 8 will add five more regions and the chat dock into the same page. The screen inventory must be honest about that: one page that later sprints fill in place.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | One screen `S01-terminal.md`; reserved regions drawn in the wireframe as muted placeholders, each tagged with its owning sprint, content left undesigned | Matches the real product (one SPA); gives Sprint 6/8 a clean, pre-agreed grid to fill; no invented screens to re-justify | The wireframe shows grey boxes that are not yet designed, which can read as unfinished |
| B | One screen per story (S01 watchlist, S02 header) | Each story is independently reviewable | Contradicts the single-page reality; forces arbitrary splits that Sprint 6 would have to re-merge |

**Decision.** The inventory is exactly one screen, `S01-terminal.md`, whose wireframe shows every plan region, with only the header and watchlist designed and every other region marked `Reserved — Sprint 6` or `Reserved — Sprint 8`.

**Rationale.** The idea doc describes "a single-page application with a dense, terminal-inspired layout" (idea.md §10) and ADR-002 bakes the frontend into a static export with no routing; splitting the screen would invent navigation that cannot ship. A single shell means Sprint 6/8 extend one grid instead of reconciling two.

**Consequences.** All future UI work lands in `screens/S01-terminal.md` (updated in place). Sprint 6 replaces the reserved-region placeholders with designed content; Sprint 8 does the same for the chat dock. Reserved-region note is in the screen file, not a separate file (no per-sprint documents).

---

## UXD-2: Dark-only "terminal" theme, no light/dark toggle

**Status:** Accepted  **Cost to reverse:** medium-high  **Trace:** idea.md §2 ("dark theme"); PRD §2 (Bloomberg-terminal-style dark UI); design-doctrine (one theme, one source of truth); constitution III (honest framing — dark is the brand, not a mode)

**Context.** The brief names "dark theme" and "Bloomberg-terminal-style dark UI" as the product's own look. daisyUI ships `light` and `dark` themes by default, but a hardware-style terminal has one canonical look; a light mode is a v2 taste question, not a v1 need. The idea doc's colour scheme (Accent Yellow, Blue Primary, Purple Secondary) is authored for a dark surface.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Single custom dark theme `terminal` set as default; disable built-in themes; no toggle | One source of truth; matches the brand; zero toggle complexity in an already-dense header | No light mode; users who prefer light get none |
| B | Ship light + dark with a toggle and `prefers-dark` | Broader taste reach | Adds a header control (noise in a dense bar), doubles token/pair verification for no stated need, and the PRD never asks for it |

**Decision.** The product renders in one custom daisyUI dark theme named `terminal`, applied via `data-theme="terminal"` on `<html>`; built-in themes are disabled and no toggle exists in v1.

**Rationale.** "Dark theme" is the product's stated aesthetic, not an accessibility mode. The doctrine's one-theme rule and the idea doc's dark-authored palette point the same way: a single dark theme is the honest, minimal reading of the PRD.

**Consequences.** `design-tokens.md` holds exactly one theme block. If the owner later wants a light mode, it is a v2 theme surfaced through the same token names; no screen needs restructuring to add it.

---

## UXD-3: Dense 12-column shell: header + watchlist rail + main stage + chat dock + disclaimer strip

**Status:** Accepted  **Cost to reverse:** high  **Trace:** idea.md §10 (layout list); PRD FR-15, FR-16, FR-17, FR-18, FR-19, FR-20, FR-21, FR-21b; NFR-14 (tablet functional); data-dashboard "compose in bands, not a grid of equal cards"

**Context.** The terminal must hold, by v1's end: header (S5), watchlist (S5), main chart (S6), heatmap (S6), positions table (S6), trade bar (S6), P&L chart (S6), disclaimer (S6), chat panel (S8). The shell has to place all of them now so later sprints fill rather than re-arrange. Bloomberg's own layout is a left watch column and a centre price stage; the idea doc adds a docked chat sidebar (idea.md §10).

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Full-width header; watchlist as a left rail; centre "main stage" stacking chart over heatmap/P&L over positions/trade; chat as a right dock; disclaimer as a full-width footer strip | Matches the Bloomberg mental model and the idea doc's own region list; watchlist stays scannable left, chart centre, chat docked | Left rail + right dock squeeze the centre on narrow desktops |
| B | Watchlist as a horizontal strip under the header, main content full-width below, chat docked right | More room for the chart | Breaks the "scan the market at a glance" left-column muscle-memory and the idea doc's panel list |
| C | All regions equal cards in one auto-flowing grid | Simple | Produces exactly the data-dashboard "wall of equal panels" anti-pattern; no scan column |

**Decision.** The shell is: header (full width) → a 12-column grid of watchlist rail (span 4) / main stage (span 8, compresses to its own bands) with the chat dock as a right column inside the main stage at wide widths, and a full-width disclaimer strip pinned at the bottom. At tablet width (768 px reference) everything stacks to a single column in the order header → watchlist → main stage → chat → disclaimer.

**Rationale.** This is the idea doc's own layout list mapped to a grid, with the watchlist kept as a persistent left scan column (its whole job is at-a-glance scanning, FR-15) and the chat docked rather than interrupting the trade flow (idea.md §10 "docked/collapsible"). Banded spans per data-dashboard avoid an equal-card wall.

**Consequences.** Sprint 6 fills the main-stage bands in place; Sprint 8 fills the dock. The span numbers (`span 4` / `span 8`, collapsing to `span 6` then `span 1`) are fixed now so neither sprint renegotiates the grid.

---

## UXD-4: Total portfolio value is the lead element

**Status:** Accepted  **Cost to reverse:** medium  **Trace:** FR-21 (header shows total value, cash, connection dot); US-16 ("so I always know where I stand"); design-doctrine non-negotiable 4 (one thing leads); PRD persona "internally consistent portfolio math is non-negotiable"

**Context.** Every screen needs a first place for the eye (doctrine: four equal figures means the eye lands nowhere). In the header there are three items — total value, cash, connection dot. The user's core question on US-16 is "where do I stand", and the answer is the total portfolio value.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Total portfolio value is the hero (largest type, left-most), cash is a quiet secondary figure beside it, the dot is the smallest right-most element | The single most decision-relevant number leads; matches the persona's trust in the total | Cash reads as subordinate, though a fresh portfolio's cash equals the total (acceptable — see screen) |
| B | All three at equal weight | Neutral, unopinionated | Doctrine violation (three equal figures → eye lands nowhere) |

**Decision.** The total portfolio value is the header's display figure (≈ 36 px, tabular), cash is a smaller labelled figure, and the connection dot with its text label is the third, smallest element.

**Rationale.** "Where I stand" = total value first; cash and stream health support it. The doctrine's one-thing-leads rule requires a hierarchy of exactly this shape.

**Consequences.** On a fresh portfolio cash and total render the same dollar amount (spec EC-5.5) — the lead still reads as the lead because of size, not value. Sprint 6 must not promote cash to equal weight.

---

## UXD-5: Compact terminal density class (table-xs, tabular numerals, tight rows)

**Status:** Accepted  **Cost to reverse:** medium  **Trace:** idea.md §2 ("professional, data-dense layout … every pixel earns its place"); PRD §2; PRD KR2.1 (data density as a §2 criterion)

**Context.** The brief calls for data density as an explicit success criterion. Density is a deliberate style choice, not a default: a comfortable SaaS spacing rhythm would fail the "every pixel earns its place" bar, while an over-tight grid hurts scannability.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Compact class: watchlist rows use daisyUI `table table-xs`, ~28 px row height, 12 px figures in tabular numerals, 8 px/12 px panel padding, 4 px/8 px gaps | Hits the density bar; ten tickers fit the rail without scroll; matches the reference trading terminal | Slightly small touch targets on the remove control — mitigated by a dedicated ≥ 24 px hit area |
| B | daisyUI default `table` + comfortable spacing | Larger text, larger targets | Fails the density criterion; the watchlist rail scrolls with ten tickers; reads as an admin list, not a terminal |

**Decision.** All data surfaces use the compact class; every number uses tabular numerals so columns stay aligned while values animate.

**Rationale.** Density is named in idea.md §2 and KR2.1 as part of the visual bar. The compact class is the smallest change that keeps ten watchlist rows above the fold at tablet height.

**Consequences.** Interactive elements inside compact rows must still meet 24 px target size (doctrine/accessibility rule); the remove control gets its own padded hit box rather than inheriting the row's tight padding.

---

## UXD-6: daisyUI component vocabulary per region

**Status:** Accepted  **Cost to reverse:** medium  **Trace:** daisyUI skill (component discovery protocol); agent definition (name the component and class names for every region, unprefixed); idea.md §10 (Tailwind + custom dark theme)

**Context.** The implementer must not re-choose components mid-build. daisyUI 5.7.x is installed at project scope (`.claude/skills/daisyui/`). The brief requires naming the component and class names for every region, unprefixed (no `prefix:` is configured).

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Map each region to a named daisyUI component (below); where no component fits (sparkline, flash, dot+label cluster) build a custom region from Tailwind utilities and mark it custom | Implementer never re-litigates; custom regions are explicit, not accidental | Some regions (header, dot) are only partially covered by a named component |
| B | Specify everything as ad-hoc Tailwind utilities with no daisyUI names | Fewer library constraints | Abandons the installed library; each later sprint invents its own table/card vocabulary |

**Decision.** Region → component map, all unprefixed:

| Region / element | daisyUI / stack class names | Custom? |
|---|---|---|
| Page root | `<html data-theme="terminal">`, `body` `bg-base-100 text-base-content` | — |
| Header | `<header>` bar: `flex` + `bg-base-200` + `border-b border-base-300`; figures use `stats stats-horizontal` → `stat`/`stat-title`/`stat-value` (lead gets additional `text-4xl`) | bar is custom |
| Total value / cash | `stat-title` (label), `stat-value tabular-nums` (figure) | — |
| Connection dot | `status status-success|status-warning|status-error` + adjacent `text-base-content/70` label | dot+label cluster is custom |
| Watchlist panel | `card card-border bg-base-200 min-inline-size-0` → `card-body`: title `card-title`, rows `table table-xs`; every row `watchlist-row-<TICKER>` | — |
| Watchlist row | `table` `tr` with `td`s: symbol / price (flash) / change % / sparkline / remove | flash + sparkline cells custom |
| Add ticker | `join` → `input input-sm join-item` + `btn btn-sm join-item` | — |
| Remove control | `btn btn-ghost btn-xs` icon-only (`text-error` for the x glyph), `aria-label="Remove <ticker>"` | x glyph custom |
| Price flash | CSS animation on the price `td` keyed off `data-flash="up|down|none"` | custom |
| Sparkline | inline `<svg>` polyline, no daisyUI component | custom |
| Reserved regions | placeholder `<section>` with `border border-dashed border-base-300` and a caption "Reserved — Sprint 6/8" | custom |
| Disclaimer strip | `footer` full-width bar (content owned by Sprint 6) | custom |

**Rationale.** This pins the vocabulary now so Sprint 6 and Sprint 8 name the same `card`/`table`/`btn`/`status` classes on the same theme instead of re-deriving it. Custom regions are exactly the pieces daisyUI has no component for.

**Consequences.** The implementer writes these classes into the Sprint 5 components; the actual CSS comes from the theme in `design-tokens.md`. Class names are unprefixed unless a `prefix:` is later configured (none is).

---

## UXD-7: Price flash is a background tint, 500 ms, restart-on-change, success/error

**Status:** Accepted  **Cost to reverse:** low-medium  **Trace:** FR-15 (green/red flash on change fading ~500 ms); NFR-2; spec FR-5.5, FR-5.6, NFR-5.1, D3; design-doctrine token-by-intent (up = success, down = error)

**Context.** A price change must flash green (up) or red (down) and fade over ~500 ms, restarting rather than stacking when a new change arrives mid-fade. The mechanism (keyed remount + 500 ms timer) is pinned by spec D3; the visual form is the open design choice.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Flash = a translucent background tint on the price cell (up = `success`, down = `error` at reduced alpha over `base-100`), fading to transparent over 500 ms `ease-out`; the numeral itself stays `base-content` | Clean Bloomberg convention; never compromises numeral legibility; token-by-intent via success/error | Subtler than a full-invert flash |
| B | Full cell invert (number becomes green-on-green-bg) | More dramatic | Compromises legibility mid-flash; violates the data-dashboard "success green as text is short" trap |
| C | Text-colour flash only (numeral turns green/red) | Simple | Colour becomes the only direction cue on the number, and green/red text on dark risks 4.5:1 |

**Decision.** The flash is a translucent background tint in `success` for up and `error` for down, fading to fully transparent over 500 ms, with the price numeral kept neutral throughout.

**Rationale.** The tint keeps the always-critical price legible while still being an unmistakable tick cue, and maps cleanly onto the semantic up/green-down/red tokens the rest of the terminal shares. Full-invert and text-colour variants both trade legibility or contrast for drama the PRD does not ask for.

**Consequences.** The flash colour pair (success/error tint over base-100) is listed in the contrast table as `UNVERIFIED` (the transient tint is decorative; the resting numeral must meet 4.5:1). Reduced-motion collapses the fade to an instant on/off.

---

## UXD-8: Connection dot always carries a text label (no colour alone)

**Status:** Accepted  **Cost to reverse:** low  **Trace:** FR-21, NFR-7, spec FR-5.10, D2 (`aria-label` = status word); constitution III downstream habit (colour never the only signal); design-doctrine / accessibility rule (no colour-only)

**Context.** The dot is green/yellow/red and must reflect SSE state transitions in real time. A bare coloured dot fails the no-colour-alone rule and is ambiguous to a colour-blind user. The spec already pins `aria-label` equal to the status word for the test oracle; the visible UI should carry the same word.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Dot + an always-visible text label reading exactly "Connected" / "Reconnecting" / "Disconnected" | Direction communicated in words, satisfies no-colour-alone, matches the aria-label | Slightly wider header element |
| B | Dot only, with the words only in an aria-label | Smallest element | Colour is the only visible cue — fails the doctrine and constitution III's honesty habit |
| C | Dot + icon (plug/alert) instead of a word | Compact | New pictograms to learn; "Reconnecting" has no clean icon |

**Decision.** The connection indicator is a `status` dot plus a persistent text label equal to its status word, which is also its `aria-label` and `data-status` value.

**Rationale.** A word is the cheapest, most honest non-colour cue and reuses the exact string the spec already requires for screen readers (spec D2), so the visible label and the accessible name never drift.

**Consequences.** The label changes in the same render pass as the dot colour (spec NFR-5.3). The trio green/Connected, yellow/Reconnecting, red/Disconnected is also announced politely via `aria-live` (see screen).

---

## UXD-9: Backend error text surfaced verbatim in an inline slot (no reword, no toast, no client validation)

**Status:** Accepted  **Cost to reverse:** low-medium  **Trace:** FR-35; constitution II; spec FR-5.18, FR-5.19, FR-5.20, D11; ux-writing "no dead ends" balanced against "do not rewrite the backend"

**Context.** The add-ticker control must show the backend's 400 `{"error"}` text exactly; the remove control likewise shows failure text. The constitution forbids a second validation path, and the brief is explicit that the UI must not reword or client-side-validate. Where an error copy lands (inline vs toast/modal) is the design choice, not whether to show the real text.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | One inline error slot under the add control (`role="alert"`), bound verbatim to the backend `error` field; a separate quiet `watchlist-notice` line for remove failures and for the generic "Request failed. Please try again." constant; no toast, no dialog | Errors are anchored to their control; verbatim backend text is always shown; matches the spec's two test hooks (`watchlist-add-error`, `watchlist-notice`) | Two message surfaces to learn (add vs remove) |
| B | A single toast for all watchlist errors | One surface | Spec names two distinct hooks and out-of-scope names "toast styling" as excluded; a toast can outrun the data (doctrine "feedback may not outrun the truth") |

**Decision.** Backend `error` text renders verbatim in an inline alert below the add control; remove failures and generic (no-`{error}`) failures render in a `watchlist-notice` line; there is no toast, no modal, and no client-side validation anywhere.

**Rationale.** Constitution II requires the AI and manual paths to share identical validation and error text; the UI's only job is to funnel that text through unchanged. Inline placement keeps the error next to the action that caused it, and avoids the toast-race the doctrine warns about.

**Consequences.** The UI copies the backend string character-for-character (including the Sprint 4 messages like `Unknown ticker` or `Ticker 'GONE' not found on watchlist`); it never invents its own validation wording. The generic constant `GENERIC_FAILURE_NOTICE` is the single exception, used only when the backend supplied no `error` text (network/5xx), per spec A15.

---

## UXD-10: Sparkline is a hand-drawn inline SVG, trend-coloured, sign carried in its accessible name

**Status:** Accepted  **Cost to reverse:** low  **Trace:** FR-15 (client-accumulated sparkline); spec FR-5.8, D5 (inline SVG polyline, no chart library); data-viz.md sparkline guidance

**Context.** Each row needs a small sparkline accumulated from SSE since page load. The spec pins the implementation as a hand-drawn `<svg>` polyline with no charting library (D5 — the library choice is Sprint 6's). Open choices: the stroke colour, and how the trend is named for screen readers.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Stroke is `success` if the series trend is up, `error` if down (first vs last point), `base-content/60` when flat or a single point; the SVG carries `role="img"` with an aria-label of "`<ticker>` price trend, up|down|flat since page load" | Adds glanceable direction consistent with the flash/heatmap vocabulary; the sign lives in the accessible name (no colour-alone) | Adds a second coloured signal in the row (with the flash) |
| B | Neutral stroke always | Quiet, no signal | Loses scan-at-a-glance direction; underuses the sparkline |
| C | Trend colour only, no accessible name | Minimal | Violates no-colour-alone and data-viz's accessible-name rule |

**Decision.** The sparkline stroke follows the accumulated series' direction (up = success, down = error, flat/single = neutral), and its accessible name states the ticker and trend in words; the adjacent signed change-% column is the visible non-colour cue.

**Rationale.** The sparkline's whole purpose is glanceable trend (US-11), so colour-coded direction earns its place; the `role="img"` name plus the signed change-% ensure the direction is also in text, satisfying the no-colour-alone rule and data-viz §4.

**Consequences.** The spec's `data-points="<N>"` hook is unaffected. The `up`/`down` stroke tokens are the same fixed success/error colours the heatmap will use in Sprint 6 (one shared up/down vocabulary).

---

## UXD-11: Main chart is the client-accumulated SSE series rendered large; selection wears the `primary` accent

**Status:** Accepted  **Cost to reverse:** medium  **Trace:** FR-16 (US-12); FR-4 (SSE price source); FR-5.17 (position-only tickers get no watchlist row); NFR-12 (canvas a11y tradeoff stated); idea.md §10 ("at minimum price over time", canvas charting library)

**Context.** Clicking a watchlist ticker must make it the main chart's subject (FR-16), replacing the prior selection. v1 has no per-ticker price-history endpoint — the only price series the frontend has is the SSE stream (FR-4) plus the per-ticker history it already accumulates client-side for the sparkline (Sprint 5). So the main chart's data source is forced: it is the same client-accumulated series the sparkline uses, rendered at full panel size.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Main chart = the same per-ticker SSE buffer as the sparkline (shared `EventSource`), drawn full-size with axes + crosshair; a single series, replaced on selection | Reuses the only series that exists; zero new API surface; honest about what v1 streams | The time window is "since page load", not intraday or multi-day history — a user asking to "study price action in detail" gets a page-load horizon |
| B | Add a backend per-ticker price-history endpoint and chart longer history | Satisfies "in detail" more literally | No such endpoint exists in the PRD endpoint table (idea.md §8) — adding it is scope creep (constitution I) and a new persistence surface |
| C | Chart only the current/previous price (flat line / last two points) | Simplest | Fails "price over time" (FR-16 requires the series) |

**Decision.** The main chart renders the selected ticker's client-accumulated SSE price series at full panel size as one `primary`-accented series behind a neutral grid, replacing the prior series entirely on selection; no backend price-history endpoint is added.

**Rationale.** FR-16's minimum is "price over time", and the only price-over-time data v1 streams is the SSE history already being buffered — Option B invents an API the PRD does not contain, which constitution I forbids. The selection accent is the one `primary` job on the page (the "what am I looking at" signal), consistent with UXD-6's reserved selected-row use, so `primary` stays a single semantic in v1.

**Consequences.** The chart's horizon is since-page-load; a longer/preloaded history is raised as Gap G5 (needs a product decision on whether a backend price-history endpoint is ever in scope). The chart is a canvas component (Lightweight Charts/Recharts, per the Sprint 6 touch note), so it ships an accessible alternative per UXD-15/NFR-12. Selecting a ticker clears and replaces the prior series (no multi-series overlay).

---

## UXD-12: Heatmap is a DOM-rectangle treemap: area = weight, tint = P&L sign, signed $ on every tile

**Status:** Accepted  **Cost to reverse:** low-medium  **Trace:** FR-17 (US-13); FR-12 (`GET /api/portfolio` positions, unrealized P&L); data-viz "never colour-alone"; doctrine token-by-intent (gain=success, loss=error)

**Context.** FR-17 requires each open position as a rectangle whose area is proportional to `(qty × price) / total_value` and whose colour is green (profit) or red (loss), with an empty-portfolio state. Two facts to reconcile: colour must not be the only P&L signal (doctrine), and rectangles that are pure colour with no label are anonymous to a colour-blind user.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Treemap built from DOM rectangles (`<div>`/CSS grid, not canvas), each tile filled with a translucent `success`/`error` tint and carrying the ticker symbol plus a signed dollar P&L line | Labels are real text (accessible); the signed `$` is the non-colour cue; no canvas a11y caveat for this chart | A treemap of many small positions still gets dense — see the small-tile rule |
| B | Canvas treemap with colour only, labels via tooltip | Fast for huge N | Labels not accessible without work; colour becomes the only at-a-glance P&L signal |
| C | Bar list ordered by weight, no area encoding | Simpler | Fails FR-17's explicit "rectangle area proportional to weight" |

**Decision.** The heatmap is a DOM-rectangle treemap: each tile's area is the position's portfolio weight, its fill is a translucent `success`/`error` tint over `base-200`, and every tile carries its ticker and a signed `$` unrealized P&L; the empty state is shown when there are no positions.

**Rationale.** FR-17 names two encodings (area for weight, colour for P&L sign); separating them means the signed dollar is the always-present textual P&L cue, so colour is reinforcement, not the only signal. DOM rectangles keep labels as real text and avoid the canvas accessibility caveat that the two line charts carry (NFR-12). Translucent tints over the dark base keep the light `base-content` label legible (the data-dashboard "chart palette is not a text palette" trap).

**Consequences.** Small tiles (a position under ~4% of the treemap area) fall back to ticker-only in the tile and move the `$` into an `aria-label`/title, so a readable label is never squeezed. The fill tint colour pair is `UNVERIFIED` contrast and listed in the README. Weight and P&L both come from `GET /api/portfolio` with no client recalculation.

---

## UXD-13: Positions table renders backend fields verbatim (no client recalc); P&L/% neutral text with an explicit sign

**Status:** Accepted  **Cost to reverse:** low  **Trace:** FR-19, FR-12 (US-14); FR-10 (full sell removes row); constitution II/IV (no client arithmetic, committed state only); data-dashboard "success green as text" trap

**Context.** The table needs the six FR-19 columns (ticker, quantity, avg cost, current price, unrealized P&L, % change), sourced from `GET /api/portfolio` "with no client recalculation", and a full sell must remove the row entirely. The P&L and % columns are the emotionally-loaded ones: gains/losses must be clear but without the green/red text that fails contrast on a dark surface.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Every value is the backend field rendered verbatim; P&L and % are neutral `base-content` text with an explicit leading `+`/`-`; the row's sign is carried by the text, not a colour | Constitution II/IV honoured (no recompute, no optimistic row); sign is colour-independent; matches the watchlist's `change.value` convention (UXD-10) | Less "glowing" than green/red figures — the colour lives in the heatmap next door instead |
| B | P&L/% in green/red text | Emotional clarity | Green-as-text on dark measured ~4.4:1 in the reference terminal — fails AA, and colour becomes the only cue |

**Decision.** The positions table shows ticker, quantity, avg cost, current price, unrealized P&L and % change exactly as returned by `GET /api/portfolio`, with P&L and % rendered as neutral text carrying an explicit sign; a full sell removes the row (no zero-quantity row is shown).

**Rationale.** Constitution II forbids the UI from recomputing or rewording what the backend computed, and Principal IV means the table renders only atomically-committed state. The explicit sign keeps gains/losses readable without relying on the green/red text that failed contrast in the reference terminal — the heatmap is the coloured P&L surface, the table is the precise one.

**Consequences.** No client arithmetic anywhere in the table; the `avg cost` column is the backend `avg_cost` per position, and the `% change` is whatever `GET /api/portfolio` returns for it (the single source of truth, not a client derivation). Negative/positive direction is carried by the `+`/`-` glyph so colour-blind users lose nothing.

---

## UXD-14: Trade bar: no confirmation, disabled while in-flight, ticker trimmed/uppercased; Buy = secondary, Sell = neutral, side carried by the word

**Status:** Accepted  **Cost to reverse:** low  **Trace:** FR-20, FR-6, FR-14, FR-35 (US-15); constitution II (verbatim backend error, shared path); idea.md §2 colour scheme ("Purple Secondary #753991 — submit buttons"); doctrine token-by-intent (sell is not destructive)

**Context.** The trade bar takes ticker + quantity with separate Buy/Sell buttons and submits a market order with no confirmation dialog; a failed trade shows the backend 400 `{"error"}` verbatim with no partial state; double-submit must be impossible; the ticker is trimmed and uppercased before sending. The two button colours must be chosen without violating `primary`-once and without implying Sell is destructive.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Buy = `btn btn-secondary` (the brand's purple submit colour), Sell = `btn btn-neutral`; both disabled while a request is in flight; side semantics carried by the label word | Gives `secondary` its idea-doc "submit buttons" home (closes Gap G3's purple half); keeps `primary` for the selection accent only; Sell stays non-destructive; the word, not a colour, names the side | Purple-vs-neutral is a quieter hierarchy than green-vs-red |
| B | Buy = `btn-primary`, Sell = `btn-neutral` | Strong single lead | Second `primary` use on the page — conflicts with the selection accent and daisyUI "primary once" |
| C | Buy = `btn-success`, Sell = `btn-error` | Familiar trading convention | Makes colour the side cue (no-colour-alone violation), and Sell-as-error implies destruction that market-selling is not |

**Decision.** The trade bar renders Buy as `btn-secondary` and Sell as `btn-neutral`, disables both buttons and both inputs while a trade is in flight (no double-submit), trims and uppercases the ticker before `POST /api/portfolio/trade`, and shows the backend error verbatim in a dedicated slot; there is no confirmation dialog.

**Rationale.** Option A reuses the idea doc's own "purple = submit buttons" note for the forward (Buy) action and leaves `primary` to the single selection accent, satisfying daisyUI's "primary once". Sell is a normal market exit, not a destructive delete, so it stays neutral — and because the words "Buy"/"Sell" are always adjacent and legible, side is never communicated by colour alone. The in-flight disable (not a debounce that could still queue a second submit) is the honest double-submit guard.

**Consequences.** The trade bar's error slot reuses the verbatim-error pattern from UXD-9 (identical text to the chat's trade failures, because both hit `trading.validate_trade` — constitution II). The trim+uppercase step is client-side formatting only, not validation — the backend still validates. `secondary`/`neutral` button contrast is `UNVERIFIED` and listed in the README.

---

## UXD-15: P&L chart is a neutral single-series total-value line with a zero/cost reference; unbounded series rendered lazily

**Status:** Accepted  **Cost to reverse:** low  **Trace:** FR-18, FR-13, NFR-6 (US-16c); idea.md §10 (canvas charting library); NFR-12 (canvas a11y tradeoff stated); data-viz "line + accessible alternative"

**Context.** FR-18 plots total portfolio value over time from `GET /api/portfolio/history`, which is an unbounded, never-pruned snapshot series (a snapshot every 30 s plus one per trade — NFR-6, FR-13). The name "P&L chart" is the story's name; the plotted series is *total value*, so P&L is read as the line's change since its start.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Panel title "Portfolio value"; one neutral `base-content` line for total value with a dashed `base-300` reference at either the first snapshot or `$10,000` cost basis; the series renders lazily so the unbounded array never blocks input | Honest about what is plotted; neutral line keeps green/red free for the heatmap; lazy/chunked render honours NFR-6 without inventing a cap | Titles the region by what it is, not by the story's "P&L" shorthand |
| B | Trap the "P&L" naming and plot total value only in green/red by direction | Matches the label | Colour-codes a single trend line by its own slope — noisy and colour-alone |
| C | Cap or downsample the series for performance | Bounded DOM | A cap is pruning, which NFR-6 forbids ("must not be pruned or expired") |

**Decision.** The P&L panel shows a single neutral total-value line titled "Portfolio value" with a dashed value reference, and renders the unbounded snapshot array lazily/downsampled-on-screen only — never pruned and never blocking.

**Rationale.** The plotted quantity is total value (FR-18), so the panel title says so; the change-versus-start (P&L) is read from the slope, which is honest. Rendering lazily (draw what is on screen, decimate far away, no cap on the underlying data) satisfies NFR-6's no-pruning rule while staying responsive — Option C's cap is exactly the pruning NFR-6 rules out. As a canvas chart it ships a `role="img"` summary plus a visually-hidden data alternative rather than hiding the a11y tradeoff (NFR-12).

**Consequences.** The canvas main chart and P&L chart both carry an accessible alternative (a short `aria-label` summary and a visually-hidden table of latest/value points); this is stated, not hidden, per NFR-12. No numeric cap, no pruning, and the value-reference line is `UNVERIFIED` for contrast (decorative).

---

## UXD-16: Disclaimer strip: persistent, non-dismissible, exact copy (constitution III)

**Status:** Accepted  **Cost to reverse:** low  **Trace:** FR-21b, NFR-15, Risk R6 (US-16b); constitution III (honest framing)

**Context.** The UI must carry a persistent, unobtrusive, non-blocking disclaimer that all money and trades are simulated and this is not financial advice — never a dismissible modal. The slot was reserved in Sprint 5 (UXD-3) and pinned to the viewport bottom; this slice authors its content.

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | One full-width footer line, present always, no close affordance: "Simulated trading: all money, prices, and trades are simulated. This is not financial advice." | Exact constitution III coverage; unobtrusive (a footer, not a modal); cannot be dismissed or missed | Slightly longer than a minimal "simulated" tag |
| B | Compact "Simulation" badge in the header only | Smallest | Does not carry the "not financial advice" half NFR-15 requires; a header badge is easy to skip |
| C | First-run modal with "Got it" | Common pattern | Explicitly what FR-21b forbids — "never a dismissible modal" |

**Decision.** The disclaimer is a persistent, full-width footer strip with the standing copy "Simulated trading: all money, prices, and trades are simulated. This is not financial advice."; it has no dismiss control and never blocks interaction.

**Rationale.** Constitution III and NFR-15 require both halves (simulated money, not advice) to be persistent and non-blocking; a footer strip is exactly that, and a modal is the exact thing FR-21b rules out. The copy states both facts plainly and never presents the product as real trading or advice.

**Consequences.** The strip renders on every load and survives refresh/restart (pure static element, no backend state — FR-6.8). It sits last in the 768 px stack. It is the concrete home for Principle III; the chat dock's assistant copy is additionally written to never read as real financial advice (UXD-17).

---

## UXD-17: Chat dock envelope-rendering contract: message verbatim, confirmations/failures as distinct inline blocks, persistence notice, non-200 keeps typed text

**Status:** Accepted  **Cost to reverse:** medium  **Trace:** FR-22, FR-25, FR-27, FR-28 (US-17..20); constitution II (verbatim errors, no client-side validation); constitution III (never reads as advice); NFR-8 (independent action rendering); Risk R2 (message vs errors may disagree)

**Context.** The chat panel must render the envelope `{message, trades_executed[], watchlist_changes_applied[], errors[]}`: `message` verbatim and in full even when `errors[]` is populated (never reconciled or suppressed — R2); each executed action as an inline confirmation; each `errors[]` entry as a distinct inline failure; a `persistence`-type entry (no ticker/side/action) as "the turn was not saved"; a non-200 response as a panel failure state that keeps the typed text for resend; and no token streaming (loading until the complete JSON returns).

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | Assistant turn = a `chat-bubble` for `message`, plus a structured action block below it (green confirmations / red failures), all rendered only after the single complete response; persistence entry renders as its own failure line; non-200 shows the backend `{"error"}` and leaves the composer intact | Fully separates "what the AI said" from "what actually happened" — the skeptic-explorer's core need; message never edited; each action renders independently (NFR-8) | Structure is more than a bare bubble; slightly more vertical space per turn |
| B | Render message only, with failures appended as plain text inside the bubble | Simplest | Fails US-20's "distinct from message" requirement and buries the trust signal the persona needs |
| C | Suppress `message` when `errors[]` is populated | Cleaner narrative | Explicitly violates FR-25/R2 — message must render unmodified |

**Decision.** The chat dock renders each assistant turn as (1) the `message` text in a bubble, verbatim and in full, then (2) one inline confirmation block per executed trade/watchlist change and one inline failure block per `errors[]` entry, each visually distinct (success vs failure vs message), all drawn only after the complete response; a `persistence` entry renders as "This turn wasn't saved."; a non-200 leaves the typed input intact and shows the backend error.

**Rationale.** This is the skeptic-explorer's trust contract made concrete: the AI's words and the backend's truth render side by side, never merged, with success and failure styling distinct from both the message and each other (US-20). No client-side validation exists — every failure string is the backend's verbatim text (constitution II, FR-35), so an identical failure from the trade bar and from a chat trade reads identically. The loading indicator (no streaming, no invented timeout) lives until the complete JSON returns (FR-27, NFR-3).

**Consequences.** Confirmations state the action fact ("Bought 10 AAPL at $191.20") and are intentionally not a live portfolio refresh — after an AI action the other panels update only on reload (user decision 2026-10-10), and the panel carries no "portfolio updated" implication. History repopulates from `GET /api/chat` on load (FR-28), re-rendering each turn's `actions` inline JSON from its single row. The confirmation/failure tint contrast is `UNVERIFIED`.

---

## UXD-18: Watchlist row is click-to-select (remove control does not trigger selection); selection = `primary` accent

**Status:** Accepted  **Cost to reverse:** low  **Trace:** FR-16 (US-12); Sprint 6 touch note (`WatchlistRow.tsx` select-on-click, `stopPropagation` on remove); NFR-14

**Context.** Sprint 6 adds the one interaction to the Sprint 5 watchlist row: a click anywhere on the row selects that ticker as the main chart's subject, while the row's remove control must not trigger selection. The row already has a remove control with a ≥24 px hit area (UXD-5/UXD-9).

**Options.**

| Option | For | Against |
|---|---|---|
| A (chosen) | The whole row (symbol/price/change/spark) is the select target; the remove x calls `stopPropagation` so it stays a remove-only control; the selected row gets a `primary` left-accent + low-alpha fill | One obvious affordance; remove stays unambiguously destructive; selection state visible and colour-independent (the chart's ticker header also updates) | Hover must not look identical to the remove hover (two hovers in one row) |
| B | Only the ticker cell is clickable | Smallest target | Weaker affordance; the rest of the row looks dead |
| C | A separate "chart" affordance per row | Explicit | Adds noise to a dense 5-column row for a one-action job |

**Decision.** The watchlist row is clickable as a unit to select its ticker for the main chart; the remove control stops propagation so removing never also selects; the selected row carries a `primary` left accent plus a low-alpha `primary` fill.

**Rationale.** The row is the natural, full-size target for a "click to chart" action (US-12/FR-16), and `stopPropagation` on the remove x keeps delete and select mutually exclusive. The selection accent reuses the one `primary` semantic (the current selection, UXD-6/UXD-11) and is mirrored by the main chart's ticker header, so the selected state is carried textually too (never colour alone).

**Consequences.** The row's hover (select affordance) and the remove x's hover (destructive affordance) are distinct: row hover = subtle `base-300`; remove hover = `error` x brighten (already UXD-9). Selection is also announced by the chart header, and the row's keyboard activation is part of the watchlist's key order (interactions in the screen). The selected fill contrast is `UNVERIFIED`.

---

---