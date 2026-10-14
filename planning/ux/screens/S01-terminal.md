# S01 Terminal (trading workstation page shell)

**Status:** draft  **FRs:** FR-15, FR-21 (Sprint 5); FR-16, FR-17, FR-18, FR-19, FR-20, FR-21b (Sprint 6); FR-22–FR-28 (Sprint 8)  **Constitution:** II, III, IV, V  **Decisions:** UXD-1 through UXD-18

**Figma:** [Trade Digital Assistant - UX Design](https://www.figma.com/design/n7tTnTcMUY9CNB4aLWhg20) (Screens page: S01 Terminal at 1440 px and 768 px; Components and Tokens pages). The Figma file renders this spec visually; the main chart, heatmap and positions regions are placeholders.

## Visual design (Figma render, desktop 1440 px)

![S01 Terminal desktop layout rendered from the Figma file](../assets/s01-desktop-1440.png)

## Visual design (Figma render, tablet 768 px)

![S01 Terminal tablet layout rendered from the Figma file](../assets/s01-tablet-768.png)

---

## 1. Purpose

The Risk-Free Practicer lands here to scan prices, trade, and watch a portfolio's P&L move; the Agentic-AI Skeptic-Explorer lands here to verify that the AI's actions match reality. In this slice (Sprints 6 and 8) the reserved regions are filled: the main chart and heatmap and P&L chart and positions table give the whole picture, the trade bar executes a market order in one step, the disclaimer makes the stakes honest, and the chat dock lets the AI analyze and act — with every executed action confirmed inline. A good outcome is a live, dense, honest terminal: every number traceable to `GET /api/portfolio` or the SSE stream, every failure shown verbatim, and the AI's claimed action visibly equal to what the backend actually did.

---

## 2. Wireframe

Desktop (1440 px, 12-column grid):

```text
+======================================================================+
| HEADER  bg-base-200 / border-b                                       |
|  TOTAL VALUE    CASH            SPACER                  [dot] status  |
|  $10,000.00     $10,000.00                                Connected  |
+--------+---------------------------------------------+----------------+
| WATCH- | MAIN STAGE                                | CHAT DOCK        |
| LIST   | +----------------------------------------+| (Assistant)      |
| span 4 | | MAIN CHART  [AAPL ▮ primary]           || +-------------+  |
|        | |                                     ▲|| | history …   |  |
|  S5    | |         (price line, axes, grid)      || | user bubble |  |
| rows   | |                                     ▼|| | assistant   |  |
| (rows  | +----------------------------------------+| +-------------+  |
| select | +----------------+-----------------------+| [ ▲ Confirms    |
| ticker)| | HEATMAP        | P&L / PORTFOLIO VALUE||   Bought 10… ] |
|        | | ┌────┐         |  ────────── dashed   || [ ✕ Failure … ] |
|        | | │AAPL│  …      |  ╱╱ total-value line || +-------------+  |
|        | | │+$412        |                     ╱ || [ textarea     ] |
|        | | └────┘         | ──$10k reference──── || [ Send ]        |
|        | +----------------+-----------------------+ +-------------+  |
|        | +----------------+-----------------------+                  |
|        | | POSITIONS (6c) | TRADE BAR             |                  |
|        | | ticker qty avg | [Ticker][Qty]         |                  |
|        | |  cost  price   | [ Buy ] [ Sell ]      |                  |
|        | |  uP&L  %       | tradebar-error (alert)|                  |
|        | +----------------+-----------------------+                  |
+--------+---------------------------------------------+----------------+
| DISCLAIMER: "Simulated trading: all money, prices, and trades are    |
|  simulated. This is not financial advice."  (persistent, no dismiss) |
+======================================================================+
```

Narrow (768 px tablet, single column — order: header → watchlist → main stage → chat → disclaimer):

```text
+-----------------------------------+
| HEADER: $10,000.00 · Cash · [dot] |
+-----------------------------------+
| WATCHLIST  (10 rows; row = click) |
+-----------------------------------+
| MAIN CHART                        |
| HEATMAP                           |
| P&L / PORTFOLIO VALUE             |
| POSITIONS  (6 cols, no wrap loss) |
| TRADE BAR                         |
+-----------------------------------+
| CHAT DOCK (Assistant)             |
+-----------------------------------+
| DISCLAIMER                        |
+-----------------------------------+
```

At 768 px each main-stage band stacks full-width; the positions table wraps to its own `overflow-x-auto` rail rather than dropping or shrinking a column below readable size (NFR-14 requires *functional*, not phone-optimal).

---

## 3. Regions and components

| Region | Contents | Data shown (source field) | FR | Notes |
|---|---|---|---|---|
| Header (S5) | Total value + cash + connection dot | `total_value`, `cash_balance` (`GET /api/portfolio`) | FR-21 | unchanged from Sprint 5 (UXD-4) |
| Connection dot (S5) | `status` dot + text label | SSE `readyState` | FR-21, NFR-7 | unchanged (UXD-8) |
| Watchlist panel (S5) | `card` + `table table-xs` rows + add control | `GET /api/watchlist` + SSE merge | FR-15 | unchanged except click-to-select (UXD-18) |
| Watchlist row (S5) | symbol, price, change %, sparkline, remove | SSE `price`/`history` | FR-15 | now click-selects; remove `stopPropagation` (UXD-18) |
| Main chart (S6) | `card`, panel title = selected ticker + latest price, canvas line chart | per-ticker client-accumulated SSE `history` since page load (shared with the sparkline) | FR-16 | selection replaces prior series (UXD-11); canvas — a11y alternative per UXD-15 |
| Heatmap (S6) | `card`, DOM-rectangle treemap | positions from `GET /api/portfolio`; weight = `(qty×price)/total_value`; tint = unrealized P&L sign | FR-17 | one tile per position; empty state when none (UXD-12) |
| Positions table (S6) | `card` + `table table-xs`, 6 columns | ticker, quantity, avg cost, current price, uP&L, % change — all verbatim from `GET /api/portfolio` | FR-19 | no client recalc; full sell removes row (UXD-13) |
| Trade bar (S6) | `card`: ticker + quantity inputs, Buy/Sell buttons, error slot | submits `{ticker, quantity, side}` to `POST /api/portfolio/trade` | FR-20, FR-6, FR-14, FR-35 | no confirmation; disabled while in-flight; ticker trimmed+uppercased (UXD-14) |
| P&L chart (S6) | `card`, panel title "Portfolio value", canvas line | `total_value` over time from `GET /api/portfolio/history` | FR-18 | neutral line + dashed reference; unbounded series rendered lazily (UXD-15) |
| Disclaimer strip (S6) | `footer` full-width, static | none (static copy) | FR-21b, NFR-15 | persistent, never dismissible (UXD-16, constitution III) |
| Chat dock (S8) | `card` "Assistant": message list, action blocks, composer | `GET /api/chat` (history) + `POST /api/chat` (turn envelope) | FR-22–FR-28 | message verbatim; inline confirmations/failures; loading until complete (UXD-17) |

### States

| Region / component | Default | Loading | Empty | Error | Stale / offline | Disabled | Selected | Notes |
|---|---|---|---|---|---|---|---|---|
| Main chart | selected ticker line | `loading loading-ring` over the plot until first buffered point | "Select a ticker to chart it." (no selection yet) | keeps last series; stream continues | keeps last; no new points | n/a | ticker header wears `primary` (UXD-11) | one series only; replaced on selection |
| Heatmap | tiles sized/ tinted | `skeleton` tiles | "No open positions yet. Buy a ticker to see your mix." | keeps last portfolio read | keeps last | n/a | n/a | tiles are DOM text, not canvas (UXD-12) |
| Positions table | 6-column rows | `skeleton` rows | "No open positions yet. Buy a ticker to see your holdings." | keeps last read | keeps last | n/a | n/a | uP&L/% carry explicit `+`/`-` sign |
| Trade bar | empty inputs | Buy/Sell + inputs disabled while in-flight | n/a (always usable) | 400 → verbatim `error` in `tradebar-error` (role=alert); generic → `Request failed. Please try again.` | disabled only while in-flight | inputs+buttons disabled in-flight (double-submit guard) | n/a | ticker trimmed/uppercased before send; input cleared on 200 |
| P&L chart | value line | `loading loading-ring` until first snapshot | "Portfolio value will appear once a snapshot records (every 30 s)." | keeps last read | keeps last | n/a | n/a | never pruned; lazy render (UXD-15) |
| Disclaimer | static strip | n/a | n/a | n/a | n/a | n/a | n/a | no states — static (UXD-16) |
| Chat dock | history from `GET /api/chat` | `loading` + "Assistant is responding…" until the complete response (no streaming) | "Ask about your portfolio, or ask me to trade for you." | non-200 (400/500/502) → panel failure with backend `{"error"}`, typed text kept | keeps history | composer disabled while in-flight | n/a | message always renders in full even with `errors[]` (UXD-17) |
| Chat action block | green confirmation lines | n/a | n/a | red failure lines distinct from message and success | n/a | n/a | n/a | one block per action; independent (NFR-8) |

### Interactive elements

| Element | Hover | Focus | Active | Disabled | Loading | Error | Selected |
|---|---|---|---|---|---|---|---|
| Watchlist row | `base-300` tint (select affordance) | `focus` ring | pressed | n/a | n/a | n/a | `primary` left accent + 14% fill (UXD-18) |
| Remove control | x brightens `error` (distinct from row hover) | focus ring | pressed | disabled while in-flight | n/a | n/a | n/a (never selects — stopPropagation) |
| Main chart | crosshair | n/a (canvas; summary is the alternative) | n/a | n/a | `loading` spinner | keeps last | n/a |
| Trade bar input (ticker/qty) | `border-base-300` → `border-base-content/40` | focus ring | text entry | disabled in-flight | n/a | `border-error` on 400 | n/a |
| Buy button (`btn btn-secondary`) | hover tint | focus ring | pressed | disabled in-flight | label sparks to `loading loading-spinner` | n/a | n/a |
| Sell button (`btn btn-neutral`) | hover tint | focus ring | pressed | disabled in-flight | disabled in-flight | n/a | n/a |
| Chat send | focus ring | hover tint | pressed | disabled in-flight + empty | `loading loading-spinner` | n/a | n/a |
| Heatmap tile | brightens tint + shows full `$` | focus ring (DOM node, keyboard-focusable) | n/a | n/a | n/a | n/a | n/a |

---

## 4. Interactions

1. **Select a ticker and chart it (US-12 primary).** Trader clicks anywhere on a watchlist row. The row takes the `primary` selection accent, the main chart's panel title becomes the ticker + its live price, and the chart renders that ticker's client-accumulated SSE history as one neutral line with axes and a crosshair. Clicking a different row replaces the prior series entirely (FR-16 — no overlay). Clicking the remove x deletes from the watchlist without also selecting (stopPropagation, UXD-18). Before any selection the chart shows "Select a ticker to chart it."

2. **See concentration at a glance (US-13).** `GET /api/portfolio` returns positions; the heatmap lays out one DOM rectangle per position sized by portfolio weight and tinted green (unrealized gain) or red (loss). Each tile shows the ticker and a signed dollar unrealized P&L; a position below ~4% of total area shows its ticker only, with the `$` in its accessible name. With no positions the empty state appears. The data comes straight from the portfolio response — nothing is recomputed client-side (constitution II).

3. **Review holdings precisely (US-14).** The positions table renders the six FR-19 columns verbatim from `GET /api/portfolio`. Unrealized P&L and % change are neutral text with an explicit `+`/`-` sign (no green/red text — UXD-13). A full sell removes the row on the next portfolio read; no zero-quantity row is ever drawn (FR-10).

4. **Trade in one step (US-15 primary).** Trader types a ticker and quantity, presses Buy or Sell. The ticker is trimmed and uppercased, then `POST /api/portfolio/trade` runs `{ticker, quantity, side}`. Both buttons and inputs disable the moment the request is in flight, so a double-click cannot submit twice. On 200 the input clears and the next portfolio poll reflects the trade (committed state only — no optimistic row, constitution IV). On 400 the backend `error` text renders verbatim in `tradebar-error` (role=alert), the inputs keep their values, and no UI state changed. There is no confirmation dialog (FR-6).

5. **Watch the P&L trend (US-16c).** `GET /api/portfolio/history` returns `portfolio_snapshots`; the P&L panel plots `total_value` over time as one neutral line with a dashed reference at the first value (or the $10k cost basis). The unbounded series is drawn lazily — decimated off-screen, never pruned (NFR-6). On a fresh portfolio with no snapshots yet, the empty copy explains the 30 s cadence.

6. **Ask the AI (US-17) and let it act (US-18/19/20).** On load the chat dock repopulates from `GET /api/chat` (FR-28), re-rendering each turn's `actions` from its inline JSON. The trader sends a message; the composer disables and "Assistant is responding…" shows until the single complete envelope returns (no token streaming — FR-27). The `message` renders verbatim and in full, then each `trades_executed[]` / `watchlist_changes_applied[]` entry renders as a green inline confirmation and each `errors[]` entry as a red inline failure — each action independently (NFR-8), never merged with or hidden by the message (Risk R2). After an AI action the other panels do not refresh; the trader reloads to see the new portfolio/watchlist (user decision 2026-10-10), and the confirmations state only what the backend did, never implying a live panel update.

---

## 5. Copy

| Where | Text | Why this wording |
|---|---|---|
| Main chart panel title (unselected) | `Select a ticker` | empty-state value → action (ux-writing) |
| Main chart panel title (selected) | `<TICKER>` + price (price numeral stays neutral, UXD-7) | the subject, not a description |
| Main chart empty body | `Select a ticker to chart it.` | guides the primary action (FR-16) |
| Main chart a11y summary | `AAPL price trend since page load, from $190.12 to $192.40` | `role="img"` name states the data, not "price chart" (data-viz) |
| Heatmap panel title | `Holdings` | names the set; sentence case |
| Heatmap empty | `No open positions yet. Buy a ticker to see your mix.` | value → action |
| Heatmap tile label | `<TICKER>` + `+$412.10` / `-$18.40` (signed $ on every tile) | the non-colour P&L cue (UXD-12) |
| Positions panel title | `Positions` | sentence case |
| Positions empty | `No open positions yet. Buy a ticker to see your holdings.` | value → action |
| Positions column headers | `Ticker`, `Qty`, `Avg cost`, `Price`, `Unrealized P&L`, `% change` | FR-19's own column list, sentence case |
| Trade bar label (ticker) | `Ticker` | labels, not placeholders (ux-writing) |
| Trade bar label (qty) | `Quantity` | labels, not placeholders |
| Trade bar placeholders | `e.g. AAPL`, `e.g. 10` | shows format, never substitutes for the label |
| Trade bar buttons | `Buy` / `Sell` | frontloaded verbs; the words carry the side (UXD-14) |
| Trade bar error | `<backend error verbatim>`, e.g. `Insufficient cash to buy 50 TSLA` | constitution II — never reworded |
| P&L panel title | `Portfolio value` | honest about the plotted series (FR-18 plots total value, not a separate P&L line) |
| P&L empty | `Portfolio value will appear once a snapshot records (every 30 s).` | explains the 30 s cadence (FR-13) |
| P&L a11y summary | `Total portfolio value over time, from $10,000.00 to $10,412.30` | states the data, not "line chart" |
| Disclaimer | `Simulated trading: all money, prices, and trades are simulated. This is not financial advice.` | constitution III / NFR-15, both facts, no dismiss (UXD-16) |
| Chat panel title | `Assistant` | concise; never "advisor" (constitution III) |
| Chat empty | `Ask about your portfolio, or ask me to trade for you.` | value → action |
| Chat loading | `Assistant is responding…` | no invented spinner timeout (NFR-3) |
| Chat user bubble | (the sent text) | verbatim |
| Chat assistant bubble | `<message verbatim, in full>` | FR-25 — never truncated or reconciled (R2) |
| Chat trade confirmation | `Bought 10 AAPL at $191.20` / `Sold 2.5 AAPL at $191.20` | action fact, past tense, distinct from message (UXD-17) |
| Chat watchlist confirmation | `Added PYPL to watchlist` / `Removed AAPL from watchlist` | action fact (duplicate add = normal apply) |
| Chat trade failure | `Couldn't buy 50 TSLA — <backend error verbatim>` | action echo + verbatim error, distinct styling from success |
| Chat watchlist failure | `Couldn't remove GONE — <backend error verbatim>` | removes not-found as a failure, not success |
| Chat persistence failure | `This turn wasn't saved.` (+ backend `error` text if present) | the `persistence` entry has no ticker/side/action (US-20) |
| Chat non-200 failure | `The assistant couldn't respond — <backend {"error"} verbatim>.` (typed text kept) | visible panel failure, resendable (FR-28 note) |

Standing constitution text: nothing in this screen presents the product as real trading or financial advice. The disclaimer (US-16b) and the chat assistant's neutral "Assistant" framing carry Principle III.

---

## 6. Responsive and accessibility

**Responsive (NFR-14, 768 px reference).** The 12-column grid collapses to a single column: header → watchlist → main chart → heatmap → P&L → positions → trade bar → chat → disclaimer. The positions table wraps in `overflow-x-auto` rather than dropping or shrinking a column below the `text-cell` size; an edge-fade shows there is more to scroll (components rule 7). The trade bar's two fields and two buttons stay on one row and wrap to two only if they cannot share the line. No fixed width greater than 768 px appears in the S6/S8 component CSS. Render fit and overflow are `UNVERIFIED` (README).

**Keyboard order.** Watchlist rows (now selectable, in list order) → add input → add button → main-chart region (canvas summary is the accessible stop) → heatmap tiles (focusable DOM nodes) → positions table (read-only) → trade bar inputs → Buy → Sell → chat message list → composer → send. The canvas charts themselves are not keyboard-traversable; their accessible alternative (a visually-hidden table and an `aria-label` summary) is.

**Colour independence.** The heatmap's P&L sign is always the signed `$` on the tile, never the tint alone (UXD-12). Positions-table gains/losses are the `+`/`-` sign (neutral text, UXD-13). Trade side is the button label word `Buy`/`Sell` (UXD-14). Selection state is the chart's ticker header, mirrored from the row accent (UXD-18). The connection dot and flash keep their Sprint 5 cues (UXD-7/8). Every status has a textual cue.

**Live regions and screen readers.** The trade-bar error slot and the chat failure block are `role="alert"` (assertive — the user must see a failed submission/action). Chat confirmations are `role="status"` (polite). "Assistant is responding…" lives in a polite `aria-live` region so the wait announces once, not per frame. The chat history list re-renders each turn's action block from the persisted `actions` JSON. The disclaimer is plain static text. Canvas charts ship a visually-hidden data table plus a descriptive `aria-label` (NFR-12's tradeoff stated, not hidden); the heatmap is DOM text and is read normally.

**Target sizes.** Buy/Sell/send and the watchlist row keep a ≥ 24 px hit area; the row is a whole-row target. Focus rings use the focus-ring token. Reduced motion turns the flash into an instant blink (S5) and freezes chart entrance motions at the final frame.

**Not claimed.** No WCAG level is asserted (NFR-12). The two canvas line charts (main chart, P&L) carry the deferred canvas a11y tradeoff — stated explicitly here, with an `aria-label` summary and visually-hidden table as a cheap accessible alternative (see Gap G7). All contrast figures and the tablet render are `UNVERIFIED` and listed in the README.

---

## 7. Rationale

- **Who and what leads.** The header's total value still leads (UXD-4), but the main chart becomes the second eye-landing place only after a ticker is selected — its `primary` selection accent is the page's one "what am I looking at" signal (UXD-11), never competing with Buy/Sell for the same token.
- **Why the regions sit where they do.** The heatmap and P&L pair share a band because one answers "how is my money spread" and the other "how has it moved" (overview before detail — data-dashboard band order), and the positions table sits under them because the precise review follows the visual summary. The trade bar anchors the same band so execution is one glance from the positions it modifies. The chat dock stays right, out of the trade flow (UXD-3).
- **What was left out, and why.** No backend price-history endpoint, no order book, no limit/short, no second chart series, no trade confirm dialog — all out of scope (constitution I, idea.md §10, ADR-006). The disclaimer is a footer, not a modal, because FR-21b names the modal as the anti-pattern.
- **Rules that shaped it.** Constitution II → the positions table, heatmap and trade bar read backend numbers verbatim and funnel error text through unchanged, so an identical failure reads identically from the trade bar and the chat. Constitution IV → no optimistic rows; the trade bar disables while in flight and only committed state renders. Constitution III → the disclaimer and the "Assistant" framing carry honest, never-advisory language. Constitution V → no auth/account surface anywhere. Doctrine no-colour-alone → signed `$` on tiles, `+`/`-` in the table, `Buy`/`Sell` words on buttons (UXD-12/13/14). Doctrine token-by-intent → Sell is neutral (not destructive), Buy reuses the brand's purple submit colour (UXD-14).
- **Trade-offs.** The main chart's horizon is "since page load" rather than intraday history — the honest consequence of having no price-history endpoint (Gap G5). P&L direction lives in text signatures rather than glowing green/red figures, trading drama for contrast and colour-blind clarity (UXD-13). The chat's structured action blocks cost a little vertical space but are the whole point for the skeptic-explorer (UXD-17).

---

## 8. Open items

- `Q5` (README) — main chart data window: since-page-load vs a backend price-history endpoint (Gap G5).
- `Q6` (README) — brand colour placement: Buy as `secondary`/purple; whether `accent` yellow stays unused (Gap G6, closes G3's purple half).
- `Q7` (README) — ship the canvas charts' cheap accessible alternative now, or defer per NFR-12's "tradeoff deferred" wording (Gap G7).
- Every contrast pair added in `design-tokens.md` §1.4 and the 768 px render of the new regions are `UNVERIFIED` and listed in the README.