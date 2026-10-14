# Trade Digital Assistant: UX design

**Status:** draft  **Sources:** `agent-docs/idea.md` §2, §10; `planning/product-req-document(PRD).md` §2, §4, §5 EP-3, §6 FR-15/FR-21, §7 NFR-2/NFR-7/NFR-12/NFR-14/NFR-15; `planning/specs/sprint-5.md` (all of §1–§9); constitution v1.0.0  **Stack constraint:** Next.js static export (`output:'export'`), single origin, Tailwind CSS 4 + daisyUI 5.7.x (project scope), one custom dark theme

---

## 0. Summary

Trade Digital Assistant is a self-hosted, single-user, Bloomberg-style dark trading terminal. This first design pass establishes the whole system — one terminal screen with a header, a left watchlist rail, a centre main stage, a right chat dock and a footer disclaimer — but designs only the two Sprint 5 regions (US-11 watchlist, US-16 header) and reserves everything else for its owning sprint. The two decisions most worth the owner's attention are **UXD-3** (the region grid every later sprint will fill) and **UXD-4** (total portfolio value is the lead element).

---

## 1. Users and constraints

| Item | Content | Basis |
|---|---|---|
| Primary user | The Risk-Free Practicer (scan prices, see where money stands) and the Agentic-AI Skeptic-Explorer (trust that displayed state matches the backend) | `PRD §4` |
| Main task and the decision they make | Scan the market at a glance and know "where I stand"; the decision is "what am I watching and what is my portfolio worth" | `PRD §5` US-11, US-16 |
| Device and width range | Desktop-first, wide screens; functional at tablet widths only (768 px reference) | `PRD NFR-14`, spec A3 |
| Hard rules that shape the UI | II — one shared validation path: the UI reads backend numbers verbatim, never recomputes or rewords errors; III — a persistent, unobtrusive simulated-money disclaimer (designed in the Sprint 6 slice, UXD-16); V — no auth, no session anywhere; I — no region beyond the audited scope is designed | constitution v1.0.0 |

### Assumptions

| ID | Assumption | Why it matters | Basis |
|---|---|---|---|
| A1 | The instantaneous tick direction (flash up vs down) has no dedicated textual cue; direction at that instant is colour + the signed change-% + sparkline trend only | Watchlist row anatomy and a11y | spec FR-5.7 (change % vs baseline) + FR-5.5; NFR-12 (no WCAG target) — see Gap G1 |
| A2 | Dark-only theme (single `terminal` daisyUI theme), no light mode or toggle | Theme block shape | idea.md §2 "dark theme"; PRD §2 — see Gap G2 |
| A3 | Accent yellow and secondary purple have no Sprint-5 element; both are defined but unused until Sprint 6+ | Whether any v1 element is yellow/purple | idea.md §2 colour scheme vs UXD-6 — see Gap G3 |
| A4 | System font stacks (system-ui / ui-monospace) with tabular numerals, no bundled webfonts | Docker image size, no network font fetch | NFR-9 (no external deps) — see Gap G4 |
| A5 | Main chart plots the client-accumulated SSE series "since page load"; no backend price-history endpoint in v1 | The main chart's time horizon and whether a new API is ever scoped | FR-16, FR-4, idea.md §8 (no history endpoint) — see Gap G5 |
| A6 | Buy button = `secondary` (purple submit), Sell = `neutral`; `accent` yellow stays unused in v1 | The trade bar's button colours and whether yellow ever appears | idea.md §2 colour scheme; daisyUI "primary once" — see Gap G6 |
| A7 | The two canvas charts ship a cheap accessible alternative (aria-label summary + visually-hidden table) | Whether canvas charts have any screen-reader surface in v1 | data-viz rule 5 vs NFR-12 — see Gap G7 |

---

## 2. Information architecture

```mermaid
flowchart TB
    ROOT["S01 Terminal — single page, no routing (ADR-002)"]
    ROOT --> HDR["Header (S5): total value · cash · connection dot"]
    ROOT --> WL["Watchlist rail (S5): rows + add/remove"]
    ROOT --> MS["Main stage (S6): chart · heatmap · positions · trade bar · P&L"]
    ROOT --> CHAT["Chat dock (S8): conversation · inline confirmations"]
    ROOT --> DISC["Disclaimer strip (S6): simulated money / not advice"]
```

There is exactly one page. The header and disclaimer are persistent chrome; the watchlist, main stage and chat dock are layout regions of that one page, filled by Sprints 5, 6 and 8 respectively. This suits the main task because a trader never leaves the terminal to trade, watch, or ask the AI — every action is one surface away.

---

## 3. Key flows

**Scan the market (US-11).**

```mermaid
flowchart LR
    A[Mount] --> B[GET /api/watchlist]
    B --> C[Open one EventSource]
    C --> D["Rows render<br/>symbol/price/change/spark"]
    D -->|"price change"| E["Flash (up=green / down=red)<br/>500ms fade, restart on change"]
    E --> D
    D -->|"add/remove"| F[POST/DELETE /api/watchlist]
    F -->|"200"| B
    F -->|"400/404"| G[Verbatim backend error]
```

**Where I stand (US-16).**

```mermaid
flowchart LR
    A[Header mounts] --> B[GET /api/portfolio]
    B --> C["Show total_value / cash_balance<br/>formatted, never recomputed"]
    C --> D["Re-poll every 2s"]
    D -->|"fail"| E["Keep last values, keep polling"]
    D -->|"ok"| C
    F[EventSource open/error] --> G["Dot: green / yellow (reconnecting) / red (>10s or CLOSED)"]
```

**Watch the connection drop (US-16, EC-10).**

```mermaid
flowchart LR
    A[Stream open] -->|"network drop"| B["Yellow 'Reconnecting'"]
    B -->|"< 10s"| B
    B -->|"≥ 10s (RECONNECT_RED_MS)"| C["Red 'Disconnected'<br/>native retry continues"]
    C -->|"next open"| A
    B -->|"readyState CLOSED"| C
```

---

## 4. Screen inventory

| ID | Screen | Purpose | FRs covered | Priority | File |
|---|---|---|---|---|---|
| S01 | Terminal (page shell) | Live watchlist scan + portfolio status + reserved futures | FR-15, FR-21 (designed); FR-16–20, FR-21b, FR-22–28 (reserved) | P0 | `screens/S01-terminal.md` |

One screen by design (UXD-1): an SPA with no routing cannot have a second screen. Splitting the two stories into two screens would invent navigation that ADR-002 does not allow.

**Not designed in the system run (reserved, with reason — superseded by §9 below, which fills them):** FR-16 main chart, FR-17 heatmap, FR-18 P&L chart, FR-19 positions, FR-20 trade bar → Sprint 6; FR-21b disclaimer → Sprint 6 (content); FR-22–FR-28 chat → Sprint 8. FRs with no UI at all (backend-only) are out of this screen's scope by definition.

---

## 9. Sprint 6 + 8 slice (this run)

**Slice run, not a system run.** The system run (Sprints 5) set the users, IA, the one-screen shell, the tokens, the theme and the component set. This slice fills only the Sprint 6 and Sprint 8 regions inside that shell, per UXD-1's consequence that all future UI work extends `screens/S01-terminal.md` in place.

**Why the inventory does not split.** Each Sprint 6/8 story (US-12…US-20) is a *region of the one SPA*, not a page: the main chart, heatmap, positions, trade bar, P&L chart and disclaimer fill the main-stage bands UXD-3 reserved, and the chat dock fills the right column. Splitting any of them into `S<NN>-<slug>.md` would fragment one pre-agreed grid and invent navigation ADR-002 forbids. The screen inventory stays exactly `S01`; this slice updated it in place.

**What this slice added, without re-deciding the system.** New decisions UXD-11…UXD-18 (region-level, inside the accepted shell); new component tokens in `design-tokens.md` §1.3a/§5a (additive only — no existing token altered, each flagged as Gap G6); the filled wireframe for the main stage and chat dock. Nothing reopens tokens, IA, the page shell, the theme, density or the component vocabulary — those remain UXD-2/3/4/5/6 as accepted.

**Trace highlight (constitution II in direct effect).** The trade bar (Sprint 6) and the chat dock's trade actions (Sprint 8) both surface the backend's verbatim 400 error and render no client-side validation, so an identical failure reads identically from both — the one-shared-validation-path principle made visible (UXD-14/UXD-17, FR-35).

---

## 5. Design system summary

- **Grid:** 12 columns; header full-width; watchlist `span 4`, main stage `span 8`, chat `span 3` at wide widths, collapsing 6 → 1 for the 768 px stack.
- **Colour:** one dark theme `terminal`. `base-100` is the near-black ground, `base-content` is the light text, `success`/`error` are the up/down and dot-green/dot-red signals, `warning` is the reconnecting amber, `primary` (blue) is the single selection accent, `secondary` (purple) is the submit-button accent (Buy) as of Sprint 6, `accent` (yellow) remains unused. Full list + theme block in `design-tokens.md`.
- **Type:** system sans for UI, system mono for figures, tabular numerals everywhere; the lead figure is 36 px (2.57× the 14 px body).
- **Spacing:** 4 px rhythm at compact density; 28 px watchlist rows; 0.25 rem radii; flat (depth 0).
- **Component set (shared states):** `navbar`-style header bar / `stats` figures / `status` dot / `card` panel / `table table-xs` rows / `join`+`input`+`btn` add control / `btn-ghost` remove — each sharing default/hover/focus/active/disabled(+loading/error) states; plus two custom regions (price flash, SVG sparkline) that obey the same 8-state and token rules.

---

## 6. Accessibility

Keyboard order is add input → add button → each row's remove control; figures and the dot are non-interactive. Colour is never the only signal: the dot carries its word, up/down flash is backed by signed change-% + sparkline name, and the price numeral is never coloured. The dot status announces via `aria-live="polite"`; the add-error slot is `role="alert"`; the streaming price/change/spark values are deliberately *not* live regions (a 500 ms stream as chatter would flood a reader). Target sizes are ≥ 24 px; reduced motion collapses the flash to an instant blink. No WCAG level is claimed (NFR-12). All contrast figures are `UNVERIFIED` and enumerated in `README.md`.

---

## 7. Content and copy

Voice: **dense** ("Watchlist · 10 tickers · $10,000.00"), **neutral** ("Cash" not "Your cash"), **honest** ("Unknown ticker" shown verbatim, never "Ticker refused"). Errors follow one rule: the backend's exact message, shown unchanged (constitution II); the only authored failure string is the generic `Request failed. Please try again.` constant used when the backend gave no text. Glossary uses "ticker" (not "stock"/"symbol" alone), "total value" and "cash" (not "equity"/"buying power"), "Connected/Reconnecting/Disconnected" (not "Live"/"Lagging"). The standing disclaimer copy is quoted by Sprint 6 (US-16b); this sprint reserves its slot and writes no advice-like copy.

---

## 8. Responsive rules

At wide widths the shell is the three-column band layout (UXD-3). At 768 px (tablet) it stacks to header → watchlist → main stage → chat → disclaimer as one column; the header wraps only if its three items cannot share a line, and nothing is dropped or hidden (NFR-14 requires *functional*, not minimal). The watchlist keeps all five columns at 768 px. Phone widths are out of scope. Overflow cannot be verified here and is listed under "Verification still to run".

---