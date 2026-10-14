---
sprint: 5
track: default
review_iteration: 2
generated_at: 2026-10-15
pr: 21
author: product-manager (sprintkit-review board)
---
# Sprint 5 Acceptance Report (PR #21)

Constitution: v1.0.0 read.

**Acceptance verdict: Accept with conditions (no blockers; non-blockers below).**

## Acceptance criteria
- US-11: all seven criteria met (symbol/price/change % vs first price/flash 500ms; list from `GET /api/watchlist` only, position-only tickers ignored; add shows backend 400 verbatim and duplicate 200 silent; remove with 404 notice; client-only sparkline; tablet layout by CSS proxy; flash restart via key remount plus re-armed timer).
- US-16: all four met (total/cash passed through from `GET /api/portfolio` via `formatMoney`, no recomputation; dot green/yellow/red at 10000 ms from first error, CLOSED red at once, native reconnect only; 2000 ms poll; tablet layout by CSS proxy, TC-5.23 visual not rendered, see test report).

## Constitution compliance
- I: only US-11/US-16 behaviour is built. The unspecified no-quote `avg_cost` fallback is NOT implemented (grep for `avg_cost` in non-test code: none; header reads only `total_value` and `cash_balance`). No trade bar, chart, chat, analytics.
- II: add/remove call only Sprint 4 watchlist endpoints, error text verbatim; no client rules.
- III: no advice or real-money copy; disclaimer owned by Sprint 6.
- IV/V/VII: no recomputation of ledger values; no auth; no instrumentation.
- VI: vitest 34 passing, pytest 155 passing; Playwright is Sprint 10.
No MUST violated.

## Touches check
Touched outside the literal Touches list: `frontend/tsconfig.json` (new; required once page.tsx/.ts files exist, next build would otherwise generate one), `frontend/package-lock.json` (inevitable), removal of `app/page.js`, `app/page.module.css` (replaced by `page.tsx`, which is in Touches) and `jsconfig.json` (superseded by tsconfig `paths`). `planning/scratchpad/jira-comments.md` log entry is process. All are necessary side effects; none adds product behaviour. Recorded as plan backlog (amend Touches), not a blocker.

## Non-blocking concerns
- N1 (plan backlog) Touches should list tsconfig.json / jsconfig removal / template file removal.
- N2 stale-response guards missing on `refresh()` (useWatchlist.ts) and the portfolio poll (usePortfolio.ts); a slow earlier response can overwrite a newer one. Not covered by a spec AC/TC.
- N3 duplicate announcement: `role="img" aria-label` on the dot plus `aria-live="polite"` label text (ConnectionDot.tsx).
- N4 dev-only: React StrictMode double-mount opens two EventSources briefly (FR-5.9 holds in production).
- N5 `watchlist-notice` persists until the next add/remove.
- N6 (plan backlog, design conformance) Tailwind/daisyUI not installed; hand-written CSS modules with token hex values (spec mandates CSS modules). `data-theme`/dark theme not applied to the page shell (`globals.css` still template light/dark scheme, so in light mode the dark panels sit on a white page); the 12-column shell (UXD-3), "Watchlist . N tickers" dense title and contrast checks are unrealised or UNVERIFIED. No spec AC/TC requires them; route to Sprint 6 or design-sync.
- N7 `app/layout.js` metadata still "Create Next App" (outside Touches; Sprint 6).
- N8 `history[ticker] = [...old, p]` copies the array per event (about 7,200 elements x tickers every 500 ms) and re-renders every row per event; fine at v1 scale, note for Sprint 6 charts.
- N9 vitest config ESM warning; dev-dependency audit (see security report).

## Iteration 2 (re-review of fix commit 70528d1)
Acceptance verdict: Accept (no blockers, no regressions).
- N2 resolved: monotonic sequence guard in `useWatchlist.refresh()` (`refreshSeq` ref) and `usePortfolio.load()` (`seq`); only the latest started read applies. Failed or non-array newer reads leave the older result in place (acceptable, no data loss).
- N3 resolved: `aria-hidden="true"` added to the dot; pinned `role="img"` and `aria-label` kept; `aria-live` label is the single announcement.
- N9 (ESM warning) resolved: `vitest.config.ts` renamed to `.mts`; no remaining references.
- Left as agreed (backlog/non-blocking): N1, N4, N5, N6, N7, N8, dev-only audit findings, TC-5.23 manual 768px glance.
