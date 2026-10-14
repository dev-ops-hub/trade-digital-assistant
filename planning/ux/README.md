# UX design: Trade Digital Assistant (index for the project owner)

**Status:** accepted by owner (system + Sprints 5, 6, 8; 2026-10-10)  **Track:** default  **Updated:** 2026-10-10  **Sources:** constitution v1.0.0; `planning/product-req-document(PRD).md` §2/§4/§5/§6/§7; `planning/sprint.md`; `agent-docs/idea.md` §2/§9/§10; `agent-docs/ux-designer/` (empty — see note)

The first `sprintkit-design` run on track `default`. This is the **system run**: it sets the users, IA, flows, the one-screen shell, the tokens and the component set, and designs only the Sprint 5 slice (US-11 watchlist, US-16 header). Every other region is reserved for its owning sprint.

**Component library:** daisyUI 5.7.x is installed at project scope (`.claude/skills/daisyui/SKILL.md` — checked: project, user, plugin, enterprise; only project had it). The design is specified in daisyUI vocabulary (unprefixed).

**Guidelines read (`agent-docs/ux-designer/`):** `README.md` only — `agent-docs/ux-designer: no design guidelines found`. The design rests on the PRD, the constitution, the Sprint 5 spec, idea.md, and the ux-designer doctrine/reference skill library.

---

**Figma:** [Trade Digital Assistant - UX Design](https://www.figma.com/design/n7tTnTcMUY9CNB4aLWhg20) — published 2026-10-14 from these files (Tokens, Components, Screens pages; S01 at 1440 px and 768 px). The markdown here stays the source of truth; the Figma file is a visual rendering with placeholder chart/heatmap/positions regions.

---

## Reading order

| # | File | Read it to decide |
|---|---|---|
| 1 | [ux-design.md](ux-design.md) | Is the structure and the flow right? |
| 2 | [screens/S01-terminal.md](screens/S01-terminal.md) | Is the screen right? It ends in its Rationale |
| 3 | [decisions.md](decisions.md) | Accept or reject each `UXD-1`…`UXD-10` |
| 4 | [design-tokens.md](design-tokens.md) | Is the look right? |

## Vetting checklist

- [x] Every `Proposed` decision in decisions.md is set to `Accepted` or `Rejected`
- [x] **UXD-11 … UXD-18** (Sprints 6/8 slice) are set to `Accepted` (owner 2026-10-10)
- [x] The screen wireframe and Rationale read correctly
- [x] Every open question below is answered
- [ ] Each `UNVERIFIED` figure in design-tokens.md §1.4 (including the new Sprint 6/8 pairs) is measured and recorded

## Screens

| ID | Screen | FRs | Decisions | Status |
|---|---|---|---|---|
| S01 | Terminal (page shell) | FR-15, FR-21 (S5); FR-16, FR-17, FR-18, FR-19, FR-20, FR-21b (S6); FR-22–28 (S8) | UXD-1…10 (Accepted), UXD-11…18 (Accepted) | Sprint 5 accepted; Sprints 6/8 proposed this run |

## Per-sprint status

| Sprint | UI stories | Screens | Decisions | Status |
|---|---|---|---|---|
| Sprint 1 | — none — | — | — | not needed (no UI stories) |
| Sprint 2 | — none — | — | — | not needed (no UI stories) |
| Sprint 3 | — none — | — | — | not needed (no UI stories) |
| Sprint 4 | — none — | — | — | not needed (no UI stories) |
| Sprint 5 | US-11, US-16 | S01 | UXD-1…10 | designed, owner vetted |
| Sprint 6 | US-12, US-13, US-14, US-15, US-16b, US-16c | S01 | UXD-11…16 | designed, owner vetted |
| Sprint 7 | — none — | — | — | not needed (no UI stories) |
| Sprint 8 | US-17, US-18, US-19, US-20 | S01 | UXD-17, UXD-18 | designed, owner vetted |
| Sprint 9 | — none — | — | — | not needed (no UI stories) |
| Sprint 10 | — none — | — | — | not needed (no UI stories) |

## Open questions (Gaps) — resolved 2026-10-10 (owner accepted recommendations as-is)

- **G1** [PM] **Flash tick-direction: add a dedicated non-colour cue at the instant of the tick?** The watchlist's price flash (up = green, down = red) has its direction carried at that instant only by colour + animation: the change-% is versus the first-seen baseline (spec FR-5.7) and the sparkline is a trend, so neither states *this* tick's direction. Options: (a) accept as a deferred cue consistent with NFR-12's "canvas charts carry deferred a11y tradeoffs", or (b) add an up/down arrow glyph to the price cell during the flash (a small, explicit scope addition to FR-15's "price with flash"). Impact: watchlist row anatomy and the flash's a11y. Resolved (owner 2026-10-10): deferred — accept as-is (A1 confirmed). 
- **G2** [USER] **Dark-only, or also a light theme?** The PRD/idea say "dark theme", but the owner may want both. Resolved (owner 2026-10-10): dark-only (A2 confirmed). Impact: the theme block, `prefersdark`, whether a theme control appears in the header.
- **G3** [USER] **Do the idea-doc brand colours (Accent Yellow `#ecad0a`, Purple Secondary `#753991`) need a home on any v1 screen?** They have no Sprint-5 element; both are defined but unused. Resolved (owner 2026-10-10): reserved for Sprint 6+ (A3 confirmed). Impact: whether any v1 element uses yellow/purple.
- **G4** [USER] **Bundle Inter + JetBrains Mono, or use system font stacks?** Bundling adds a `next/font` step and image size; system stacks avoid any network fetch (NFR-9). Resolved (owner 2026-10-10): system stacks + tabular-nums (A4 confirmed). Impact: typography and the Docker build.

## Open questions (Gaps) — this slice (Sprints 6 + 8, 2026-10-10)

- **G5** [PM] **Main chart data window.** v1's only price series is the SSE stream plus the client-accumulated history (FR-4, FR-15), so the main chart plots "since page load" (UXD-11). US-12's "study its price action in detail" could be read as wanting longer intraday/multi-day history, which would need a backend price-history endpoint that the PRD endpoint table (idea.md §8) does not contain. Options: (a) accept since-page-load as the v1 horizon (recommended — no new API, no scope creep per constitution I), or (b) add a per-ticker history endpoint (a v2/scope decision, not foldable into v1). Impact: whether the main chart's series grows past the current session, and whether a new persistence surface is ever in scope. **ASSUMPTION A5:** since-page-load (option a). Resolved (owner 2026-10-10): yes, since page load (A5 confirmed); no backend price-history endpoint in v1.
- **G6** [USER] **Brand colour placement: purple on the Buy button, yellow still unused.** The idea doc earmarks Purple Secondary (`#753991`) for "submit buttons" and Accent Yellow (`#ecad0a`) as brand accent; UXD-6 reserved both for Sprint 6+. This slice gives `secondary` (purple) its home on the trade bar's Buy submit button and leaves `accent` (yellow) unused (heatmap gain is correctly green per FR-17, not yellow). Options: (a) accept Buy = secondary / Sell = neutral, yellow stays unused in v1 (recommended — follows idea.md and daisyUI "primary once"), (b) Buy = primary / Sell = neutral, or (c) find a yellow home elsewhere. Impact: the trade barrier's two buttons and whether any v1 element is ever yellow. **ASSUMPTION A6:** option a. Resolved (owner 2026-10-10): keep as designed, Buy = secondary purple, Sell = neutral, accent yellow unused in v1 (A6 confirmed).
- **G7** [PM] **Ship the canvas charts' cheap accessible alternative now, or defer it with NFR-12?** NFR-12 says v1 has "no formal a11y target" and canvas charts carry "deferred" accessibility tradeoffs; data-viz doctrine still asks every chart to ship a text/table alternative. This slice ships an `aria-label` summary plus a visually-hidden table for the main chart and P&L chart (stated, not hidden). Options: (a) keep the cheap alternative (recommended — it is a few lines, no charting-library change), or (b) defer entirely to match NFR-12's wording. Impact: whether the two canvas charts have *any* screen-reader surface in v1. **ASSUMPTION A7:** option a. Resolved (owner 2026-10-10): yes, ship the aria-label summary plus visually-hidden table now (A7 confirmed).
- **G8** [USER] **Additive token set (design-tokens.md §1.3a / §5a) — confirm the additions.** The Sprint 6/8 regions needed new component/chart tokens (`watchlist.selected-bg`, `tradebar.*`, `heatmap.*`, `chat.*`, `chart.series*`); none alters an existing token. Options: (a) accept the additive set, or (b) rename/consolidate. Impact: token names in the S01 spec and the implementer's class mapping. Resolved (owner 2026-10-10): yes, accept the additive token set; no existing token altered.

## Verification still to run

Checks the designer cannot run (no shell, no browser). Each names what it covers and what passing means.

| Check | Covers | Passing means |
|---|---|---|
| Contrast of every pair in design-tokens.md §1.4 (both the resting and the flash-tint states) | the `UNVERIFIED` pairs listed there | AA: 4.5:1 body text; 3:1 large text / UI / graphical objects |
| `watchlist-error-text` (#ff7b72) on `base-200` for the inline add-error | the add-ticker error slot | ≥ 4.5:1 |
| Dot colours (success/warning/error) on `base-200` as graphical objects | the connection dot | ≥ 3:1 (non-text) |
| 768 px render: no horizontal scroll, no overlap, all ten rows and header items visible | S01 desktop + tablet wireframe (spec TC-5.23) | passes the manual 768 px review + spec TC-5.28 CSS-rule assertion |
| Flash duration is exactly 500 ms and restart-on-change works visually | flash animation (spec TC-5.22, NFR-2) | one flash, 500 ms fade, restart on a mid-fade change |
| Reduced-motion: flash is an instant on/off, no slide/parallax | S01 under `prefers-reduced-motion` | no lingering motion |
| No `EventSource`/`fetch`/`window` at prerender (static export) | `npm run build` (spec TC-5.21) | exit 0, `frontend/out/index.html` exists, no browser-API error |
| Visual check of the screen in a browser, both the flash and the dot sequence | S01 as designed | matches the wireframe and Rationale |
| Contrast of the additive Sprint 6/8 pairs (design-tokens.md §1.4: heatmap tint, chat confirm/failure, Buy/Sell buttons, selected row, chart series) | the `UNVERIFIED` pairs added this run | AA 4.5:1 body text; 3:1 UI / graphical objects |
| 768 px render of the filled main stage, trade bar and chat dock | S01 desktop + tablet wireframe (new regions) | no horizontal scroll; positions table scrolls inside its rail with an edge cue, never drops a column |
| Double-submit guard: two rapid trade-bar clicks produce exactly one `POST /api/portfolio/trade` | trade bar in-flight disable | component test asserts one request |
| Ticker trim + uppercase before send | trade bar submit | `"  aapl  "` sends `"AAPL"` |
| Chat envelope renders message verbatim + confirmations/failures independently, non-200 keeps typed text, `persistence` entry reads "not saved" | chat dock (US-17..20) | component test + `LLM_MOCK=true` E2E |
| Main/P&L charts have an accessible alternative and no colour-alone P&L | canvas charts + heatmap tiles | axe/manual: `aria-label` summary present; heatmap sign present in text |
| P&L chart renders against an unbounded, unpruned snapshot series without blocking input | P&L chart | a long-series fixture renders without a UI freeze |

---