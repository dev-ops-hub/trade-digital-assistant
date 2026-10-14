# Sprint 6 Acceptance Report

- sprint: 6
- track: default
- review_iteration: 2
- generated_at: 2026-10-15
- author: product-manager (sprintkit-review board)

Constitution: v1.0.0

## Verdict: Accept (non-blocking items only; two user decisions open)

Iteration 1 acceptance of US-12, US-13, US-14, US-15, US-16b, US-16c stands; the iteration 2 diff touched only chartAdapter (export), Heatmap (tabIndex removal) and tests.

## Iteration 1 condition: TC-6.36 (resolved by user-approved substitute)
The user chose an automated headless Chromium check on 2026-10-15 in place of a human browser check. Evidence covers every objective clause of TC-6.36: one-column order at 768/1023px, 4+8 split at 1024px, no horizontal page scroll, no clipping in shell-main, positions table scrolls inside its wrapper, pinned disclaimer visible at top/mid/end with trade bar above it at scroll end, page stays dark with OS light mode, no console errors, and a computed-style/geometry comparison of Sprint 5 header and watchlist against a build of origin/main (FR-6.38).
Residual risk (documented, not a Blocker): the subjective "Sprint 5 looks unchanged" judgement is not made by a human. Computed styles being identical is stronger evidence than a glance; the user may still glance at the page before merge.

## User-decision item (non-blocking): watchlist remove control overhang at 1024 to about 1150px
Sprint 5 row min-width 324px vs 289px inner panel width: the remove "x" overhangs the panel border by about 22px and overlaps the main-stage card edge by about 6px (still clickable). Assessment: no spec criterion is breached. TC-6.36 requires no overlap at 768/1023px only; at 1024px it requires only the 4+8 placement. NFR-6.7 names 768px as the reference. It is a cosmetic defect caused by the interaction of the user-approved 4/8 split (FR-6.35, A24) with an unmodifiable Sprint 5 row (FR-6.38, D18). Fixing it here would breach FR-6.38; belongs in the Non-blocking Review Backlog as a follow-up (for example a Sprint 5 CSS fix or an `xl:` breakpoint). User decides.

## Non-blocking
- Selected ticker not cleared on watchlist removal (EC-6.12 accepts; plan finding).
