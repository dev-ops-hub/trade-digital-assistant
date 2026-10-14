# Sprint 2 — Test Report

**sprint:** 2  **track:** default  **review_iteration:** 1  **generated_at:** 2026-10-14  **author:** test-engineer (Sprint Review Board, via sprintkit-review)

## Scope

PR #12, `sprint-2-market-simulator-sse` → `main`, head `885f1bb`. Verified: `uv sync && uv run pytest -q` from `backend/` → **54 passed, 7 skipped**, reproduced independently by the review orchestrator on the final PR head. On `origin/main` (pre-Sprint-2), the same command fails at collection (`RuntimeError: The starlette.testclient module requires the httpx2 package to be installed`), confirming the PR's claim that the `httpx2`/`pytest-asyncio` dev-dependency addition is a genuine pre-existing environment gap, not scope creep (the PR's later peer-review-fix commit `efee0a0` correctly dropped the two deps that turned out to be unused: `respx`, `pytest-httpx2`).

## TC-by-TC checklist (spec `planning/specs/sprint-2.md` §6)

All 24 required test cases (TC-2.1 through TC-2.24) exist, are correctly ID'd in their docstrings, and test genuine behavior with correct inputs/outputs matching the spec. No TC is missing.

| TC | Status |
|---|---|
| TC-2.1 – TC-2.6 | Met |
| TC-2.7 – TC-2.10 | Met |
| TC-2.11 – TC-2.15 | Met (via documented SSE test-design deviation, see below) |
| TC-2.16 – TC-2.19 | Met |
| TC-2.20 | Met |
| TC-2.21 | Met |
| TC-2.22 | **Weak** — tautological as written (see Gap 3) |
| TC-2.23 | Met — fixed mid-review (commit `efee0a0`) to genuinely overlap 3 connections concurrently rather than sequentially |
| TC-2.24 | Met |

## SSE test-design deviation

TC-2.11–2.15/2.23/2.24 drive `stream._event_stream` directly against a hand-rolled `FakeRequest` rather than through FastAPI's `TestClient`/ASGI transport. This is a reasonable, disclosed deviation — both available ASGI test transports fully buffer the response body and cannot drive a long-lived SSE stream in this sandbox. However, this leaves one genuine gap (below).

## Gaps

1. **[Non-blocker]** `backend/stream/routes.py::stream_prices` — the actual `@router.get` decorated function (its two lines: reading `request.app.state.price_cache` and constructing the `StreamingResponse`) is never invoked by any test, directly or indirectly. The PR body's claim that `test_health.py`'s route-listing test (TC-1.3) covers route registration is only partially accurate: that test merely exempts `/api/stream` from a forbidden-prefix list — it never positively asserts `/api/stream/prices` is present in `app.routes`. A regression in the thin route-decorator layer (wrong attribute name, wrong `media_type`, broken `Request` injection) would go undetected. A cheap fix exists (httpx's `.stream()` context manager can read a bounded number of chunks from a real ASGI call without buffering indefinitely) but wasn't used.
2. **[Non-blocker]** TC-2.22 (`test_resolution_not_reevaluated_per_call`) cannot fail under any implementation, correct or buggy — it holds a reference to the already-constructed `provider_a` object and never calls `get_market_data_provider()` a second time, so mutating `os.environ` afterward provides no information either way. The underlying property (AC-2.9: resolution happens once, not per request) is correctly implemented (verified directly by reading `app/main.py`'s lifespan, which calls the factory exactly once) — it's the test that doesn't prove it.
3. **[Non-blocker]** EC-2.2's second clause (an uncurated `track()`-ed ticker is treated as a correlation singleton) is implemented correctly but has no dedicated assertion; TC-2.4 only checks the random-seed-price half of EC-2.2.

## Verdict: PASS (no Blockers)

Every TC-2.1–TC-2.24 exists, is correctly ID'd, and tests genuine behavior. The GBM math, Protocol conformance, and shared-cache logic are soundly tested. The three gaps above are real but non-blocking: none leaves a critical, user-facing path unverified by at least an indirect test, and the one weak test (TC-2.22) tests a property that is independently verified to hold by direct code inspection.
