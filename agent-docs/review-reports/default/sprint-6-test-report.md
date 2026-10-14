# Sprint 6 Test Report

- sprint: 6
- track: default
- review_iteration: 2
- generated_at: 2026-10-15
- author: test-engineer (sprintkit-review board)

## Execution evidence (independently re-run)
- `npm test` (frontend), re-run at 61504c6: 29 files / 120 tests passed.
- `npx tsc --noEmit`: clean.
- PR states eslint and `npm run build` pass (build runs inside static-export.test.ts in an isolated copy).

## Spec TC coverage
- TC-6.1 to 6.22, 6.24 to 6.35, 6.37 to 6.41, 6.43 to 6.49, 6.51 to 6.54: automated, present.
- TC-6.23, TC-6.50: review checks; reviewer confirmed (tradebar only calls POST /api/portfolio/trade, no validation; changed files within Touches).
- TC-6.36: performed as a user-approved automated headless substitute (evidence in the PR comment; objective clauses covered; subjective Sprint 5 look judged by computed-style comparison against origin/main). Residual risk documented, not a Blocker.

## Gaps (non-blocking)
- No Playwright E2E for trade bar flow (spec scoped to component tests; Constitution VI says "where applicable").
- No test for selected ticker that is later removed from the watchlist (main chart keeps showing it).

## Iteration 2 notes
- strictlyAscending is now exported and has two tests (equal/backwards times, non-finite times): resolved.
- TC-6.33 strengthened (no further fetches, no chart redraw after unmount). Mutation check by reviewer: removing the `alive.current` guard in PortfolioDataProvider.refresh still passes, because React 19 makes setState after unmount a no-op, so that guard has no observable effect and the mutant is behaviourally equivalent. The clearInterval cleanup is covered by `getTimerCount() === 0`. Non-blocking: the test cannot detect the guard, but nothing observable depends on it.
