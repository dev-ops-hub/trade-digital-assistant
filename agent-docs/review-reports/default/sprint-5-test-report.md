---
sprint: 5
track: default
review_iteration: 2
generated_at: 2026-10-15
pr: 21
author: test-engineer (sprintkit-review board)
---
# Sprint 5 Test Report (PR #21)

Constitution: v1.0.0 read. Principle VI applies (component tests, pytest where applicable).

## Execution evidence (re-run by the reviewer, Node v25.8.2)
| Check | Result |
|---|---|
| `npm test` (vitest run) | 7 files, 34 tests passed (VERIFIED) |
| `npm run lint` | clean (VERIFIED) |
| `npm run build` (static export) | success, `/` prerendered static (VERIFIED); TC-5.21 also rebuilds inside the suite |
| backend `uv run pytest` | 155 passed, 7 skipped (no backend change in this PR; regression only) |
| `npm audit` | 5 high, all in the dev chain eslint-config-next > @next/eslint-plugin-next > fast-glob > micromatch > braces; `npm audit --omit=dev` = 0 |

## Spec TC traceability
Every spec ID TC-5.1 to TC-5.22 and TC-5.24 to TC-5.35 appears in a test name in the file the spec names; inputs and oracles were read against the spec (TC-5.2 to 5.6 flash/baseline/sign-after-rounding, TC-5.9/5.10 single EventSource, single red timer, 9999/10000 ms, repeated errors not re-arming, TC-5.15 poll at 1999/2000 ms, TC-5.17 malformed events, TC-5.20 unmount cleanup with `getTimerCount() === 0`, TC-5.26 removed ticker stays gone while stream still carries it, TC-5.32/35 generic notice and URL allow-list). No altered or weakened oracle found.
TC-5.10 interleaves the spec's two sequences (adds `advance(20000)` checks after opens); stricter than the spec, not weaker.

## TC-5.23 (manual 768px review)
Not performed by the implementer. The reviewer could not obtain a browser render (headless Chrome screenshot attempt hung in this environment). Discharged by reading both CSS modules: no fixed width above 768px; header `flex-wrap: wrap`; row grid `minmax(3.5rem..)` x4 + 1.75rem + gaps is about 292px + 32px of gaps, well under 768px; no `overflow-x`. `globals.css` sets `overflow-x: hidden` on html/body, which would mask an overflow, so a human glance at 768px is still advisable (non-blocker; TC-5.28 is the automated proxy).

## Gaps (all non-blocking)
- No test for out-of-order `GET /api/watchlist` / `GET /api/portfolio` responses (guards absent, see acceptance report N2).
- No React StrictMode test; dev double-mount creates two `EventSource` objects (first closed immediately).
- TC-5.21 shells out to `npm run build` inside vitest, deleting `frontend/out`; slow and not parallel-safe with `next dev`, but matches the spec.
- vitest prints an ESM-in-CommonJS config warning (rename to `vitest.config.mts` or set `"type":"module"`; cosmetic).

Test-engineer conclusion: PASS_WITH_RISK (risk limited to the unrendered 768px visual check).

## Iteration 2 execution evidence (re-run by the reviewer)
| Check | Result |
|---|---|
| `npx vitest run` | 8 files, 37 tests passed (VERIFIED); no ESM config warning |
| `npm run lint` | clean (VERIFIED) |
| `npm run build` | success, `/` static (VERIFIED) |
New tests in `stale-and-a11y.test.tsx` use deferred promises to resolve the older request after the newer one for both hooks and assert the newer data stays; the dot test asserts pinned aria-label, aria-hidden, and the live label text. Oracles are meaningful (they fail without the guards). Gaps from iteration 1 for out-of-order responses and the vitest warning are closed. Remaining: no StrictMode test, TC-5.21 build-in-test, TC-5.23 manual glance (all non-blocking).
Test-engineer conclusion: PASS_WITH_RISK (unchanged risk: unrendered 768px visual check).
