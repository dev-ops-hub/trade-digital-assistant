# Sprint 3 Test Report
sprint: 3
track: default
review_iteration: 1
generated_at: 2026-10-14
author: test-engineer (inline board pass)

## Evidence
- `backend/.venv/bin/python -m pytest -q` on PR head: 103 passed, 7 skipped (skips are Docker-gated Sprint 1 tests). VERIFIED by re-run.
- Every TC-3.1..TC-3.35 has a test whose name or docstring carries the ID (grep verified).

## Matrix (E2E / functional / non-functional)
| Area | Result |
|---|---|
| Validation rules TC-3.1..3.7 (unit) | PASS |
| Trade execution, avg cost, full-sell delete, fractional, exact cash TC-3.9..3.19 | PASS |
| Atomicity: rollback, concurrency, reader isolation TC-3.20..3.22, 3.33 | PASS |
| Snapshots TC-3.23..3.26 | PASS (TC-3.24 tolerance widened, see T2) |
| Structural TC-3.8, 3.28, 3.35 | PASS (import path altered, see T1) |
| Route-level 400-not-422 TC-3.29..3.31, 3.34 | PASS |
| Non-functional (NFR-3.4 no pruning, NFR-3.5 DB-level only) | PASS |

## Findings
- T1 (Blocker, spec conformance): TC-3.32 and TC-3.35 specify `from backend.trading.validation import TradeRejectedError`; tests use `from trading.validation import ...`. From `backend/` the spec path raises ModuleNotFoundError; from repo root it imports a second, distinct module object (different exception class). Needs user-approved spec amendment (preferred) or alias.
- T2 (Non-blocker): TC-3.24 spec expects 4-6 rows; test asserts 3 <= n <= 6. Looser lower bound than the pinned TC.
- T3 (Non-blocker): TC-3.22 holds an uncommitted writer and reads via the API; it never exercises the snapshot loop against a mid-trade transaction (EC-3.11 only indirectly covered).
- T4 (Non-blocker): Float dust handled only when held > sold (0.1+0.2 vs 0.3). The mirror case (0.7+0.1 = 0.7999999999999999, sell 0.8) is rejected as insufficient shares, so the position cannot be fully sold. No test for it.
- T5 (Non-blocker): backend/tests/test_health.py TC-1.3 edited (drops /api/portfolio from forbidden list). Necessary and minimal; recorded.
