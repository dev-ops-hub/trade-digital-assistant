---
sprint: 4
track: default
review_iteration: 2
generated_at: 2026-10-14
pr: 19
author: test-engineer (sprintkit-review board)
---
# Sprint 4 Test Report (PR #19)

Constitution: v1.0.0

## Execution evidence
- `cd backend && python -m pytest -q` (venv): **144 passed, 7 skipped** (re-run by reviewer; matches PR claim).

## TC traceability (spec planning/specs/sprint-4.md section 6)
All TC-4.1 .. TC-4.29 are present as tests with the ID in the function name, EXCEPT:
- **TC-4.11 (MISSING as a named test).** Only a trailing comment `# TC-4.11` on the last assert of `test_tc_4_10_remove_keeps_position` (backend/watchlist/test_service.py:68). The spec input (positions row, no watchlist row, read `tracked_tickers()`) is replaced by a remove flow. Behavior is asserted but the TC is not independently identifiable. Blocker under the review rule (missing/altered TC). Mechanical fix.
- TC-4.9/4.29 and TC-4.24/4.25 are merged into single tests (`test_tc_4_9_and_4_29...`, `test_tc_4_24_and_4_25...`); IDs present, acceptable.

## Existing-test changes (necessary, pinned text unaltered)
- TC-1.3 (tests/test_health.py): `/api/watchlist` removed from forbidden prefixes (vs origin/main). Necessary (routes now exist, spec FR-4.17). Only `/api/chat` remains forbidden.
- TC-1.13 and TC-1.17: `_NotImplementedProvider` removed from factory, tests re-pointed to MassiveMarketDataProvider. Necessary; assertions unchanged in meaning.
- No earlier-spec pinned error text altered (diff reviewed). Note: the brief mentioned a "TC-3.8 error text reword"; no such change exists in the diff (the only TC-3.x text edit is a docstring in test_health.py).

## Gaps (non-blocking)
- TC-4.14 (backend/watchlist/test_service.py:101): two `asyncio.gather` adds. Both may legitimately return via the exists-check/insert ordering without ever hitting the `sqlite3.IntegrityError` branch (_insert_sync, A5); the branch is not deterministically exercised. Test by monkeypatching `_exists_sync` to return False for both.
- No test that InvalidApiKey propagates out of the app lifespan (AC-4.1a says backend startup fails; TC-4.16 only covers `provider.start()`).
- No test that `_run_loop` survives an exception raised from `_poll_once` (the except/log/continue path).
- Factory initial-tracked-tickers seeding (`_initial_tracked_tickers`: watchlist UNION positions, plus its swallow-on-error branch) has no test.
- No test for non-429 lookup failures (5xx, network 0, 401/403) and no test for add/remove race ordering.
- `db_file` fixture deletes all watchlist rows, so tests never run against seeded defaults.

## Iteration 2 (re-review of 26df0db)

Re-run: backend pytest 155 passed, 7 skipped. TC-4.10 and TC-4.11 each have a dedicated, spec-conformant test. New tests cover the add/remove race (orphan and position-held cases), untrack failure after commit, TC-4.14 IntegrityError branch, provider precedence, lifespan InvalidApiKey, loop survival and factory seeding. Residual: TC-4.11 test asserts on the simulator provider, not Massive (matches spec wording; non-blocking).

## Iteration 2 (re-review of 26df0db)

Re-run: backend pytest 155 passed, 7 skipped. TC-4.10 and TC-4.11 each have a dedicated, spec-conformant test. New tests cover the add/remove race (orphan and position-held cases), untrack failure after commit, TC-4.14 IntegrityError branch, provider precedence, lifespan InvalidApiKey, loop survival and factory seeding. Residual: TC-4.11 test asserts on the simulator provider, not Massive (matches spec wording; non-blocking).
