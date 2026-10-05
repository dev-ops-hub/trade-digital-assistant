# UX design: Trade Digital Assistant (index for the project owner)

**Status:** draft — ready for vetting  **Track:** default  **Updated:** 2026-10-06  **Sources:** `planning/product-req-document(PRD).md` §1–§7, `planning/constitution.md` v1.0.0, `planning/specs/sprint-2.md`, `agent-docs/ux-designer/README.md` (empty — no house style on file)

**Scope:** Sprint 2 only — simulated price stream, watchlist management, data-source label, connection indicator. Sprint 3 (trade ticket, positions table) and Sprint 6 (chat panel) are not designed here.

**agent-docs/ux-designer:** no design guidelines found. The design rests on the PRD, the constitution, and daisyUI 5 as the component library (confirmed installed via `skills-lock.json`).

**Note on sprint-2-design.md:** a file `planning/ux/sprint-2-design.md` exists in this directory from a prior design pass. It provides additional implementation-level component markup examples (ARIA patterns, exact class names, inline error alert markup). Its content is consistent with this structured design and can be read alongside it. No decision in that file is marked `Accepted`; the structured files here (decisions.md, screens/, design-tokens.md) are the primary design artifacts.

---

## Reading order

| # | File | Read it to decide |
|---|---|---|
| 1 | [ux-design.md](ux-design.md) | Is the structure and the flow right? (users, IA, flows, screen inventory) |
| 2 | [screens/S01-watchlist-page.md](screens/S01-watchlist-page.md) | Is the watchlist page right? (wireframes, states, interactions, copy, rationale) |
| 3 | [decisions.md](decisions.md) | Accept or reject each UXD-n |
| 4 | [design-tokens.md](design-tokens.md) | Is the look right? (colours, type, spacing, motion) |

---

## Vetting checklist

- [ ] Every `Proposed` decision in decisions.md is set to `Accepted` or `Rejected`
- [ ] The S01 wireframe and rationale read correctly
- [ ] The copy table in S01 § 5 matches your intended wording
- [ ] Every open question below is answered

---

## Screens

| ID | Screen | FRs | Decisions | Status |
|---|---|---|---|---|
| S01 | Watchlist page | FR-2.1, FR-2.3, FR-2.4, FR-2.9, FR-2.13–FR-2.47, FR-2.54, FR-2.55 | UXD-1 to UXD-8 | draft |

---

## Open questions

- **Q1** [USER] Dark vs light theme default (UXD-1). The design proposes the daisyUI `dark` theme as the default. If you prefer light, UXD-1 should be rejected and the token file revised. Impact: all colour roles change; contrast checks must be re-run. Assumed meanwhile: dark theme (A2 in ux-design.md).

- **Q2** [USER] Primary device / width target (ux-design.md ASSUMPTION A1). The PRD says "sits at their own machine" but does not give a minimum viewport width. The design assumes ≥ 1024 px as desktop primary, with mobile as secondary (horizontal scroll on the table). If you have a narrower primary target, the table column strategy may need to collapse columns rather than scroll. Assumed meanwhile: desktop primary.

- **Q3** [USER] lucide-react icon dependency (A3 in ux-design.md). The design mandates lucide icons for direction indicators and remove/connection buttons. If you want a different icon set, UXD-3 should be updated. Impact: icon names and import path change. Assumed meanwhile: lucide-react.

---

## Verification still to run

Checks the designer cannot run (no shell or browser). Each must be completed before Sprint 2 is marked done.

| Check | Covers | Passing means |
|---|---|---|
| Contrast of all text and UI colour pairs (dark theme) | All rows in `design-tokens.md` marked `UNVERIFIED` | AA: 4.5:1 body text, 3:1 large text and UI components |
| Flash background contrast at 30% opacity | `success/30` and `error/30` on `base-100` | 3:1 for UI component (the flash is informational) |
| Keyboard navigation in a browser | S01 § 6 keyboard order | Tab reaches every control, Enter activates form and buttons, focus ring visible on each |
| `prefers-reduced-motion: reduce` in browser | S01 § 6 reduced motion | Flash animations do not run; static direction arrows visible |
| `role="status"` announcement in a screen reader (VoiceOver or NVDA) | ConnectionIndicator in S01 | State changes are announced once per change, not on every price event |
| `role="alert"` announcement on add-form rejection | AddTickerForm inline error | Rejection reason is announced immediately |
| Remove button `aria-label` correctness | All rows in WatchlistTable | Each row reads "Remove {TICKER}" with the correct ticker symbol |
| Horizontal overflow at 375 px viewport | S01 responsive (≤ 640 px) | No horizontal scroll on the page outside the table wrapper |
| Visual check of each state in a browser (connected, stale, empty, no price, gain, loss, flat) | S01 § 3 states tables | Matches the wireframe and state descriptions |
| Tab-index order matches the specified keyboard order | S01 § 4.5 | Input → Add → Remove row 1 → Remove row 2 → ... |
