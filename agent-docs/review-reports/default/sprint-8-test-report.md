# Sprint 8 Test Report (test-engineer)

- sprint: 8
- track: default
- review_iteration: 2
- generated_at: 2026-10-15
- author: sprintkit-review board (test-engineer)

Constitution: v1.0.0 read. Principle VI applies (frontend component tests); Principles II and IV not touched (no backend change, panel calls only GET/POST /api/chat).

## Execution evidence (VERIFIED, run in review)
`cd frontend && npx vitest run`: 31 files, 162 tests, 161 passed, 1 failed.
- Failure: `components/chart/__tests__/package-deps.test.ts` TC-6.41 (Sprint 6). `frontend/package.json` is not in the PR diff, so the failure is pre-existing and not caused by Sprint 8.
- TC-8.33 (isolated-copy `npm run build`, asserts out/index.html, no SSR errors, page.tsx mounts `<ChatPanel />`) passed.

## Coverage matrix
Spec TC-8.1..TC-8.34 (the spec has no TC-8.27): every id TC-8.1..8.33 appears in the test files (ChatPanel.test.tsx, static-export.test.ts). TC-8.34 is a suite run, see below.
- Functional: send body, loading, verbatim message, history order, 400/500/502/network/non-JSON failure with kept input, retry, double submit, whitespace, Shift+Enter, collapse during in-flight, history merge race (TC-8.31), unknown error type, null arrays, HTML as text.
- Non-functional: no dialog role, only GET/POST /api/chat calls, no timeout under fake timers (TC-8.16), CSS width check (TC-8.30), static export (TC-8.33).
- E2E: not in scope for this sprint (spec).

## Findings
- Non-blocker: TC-8.34 ("every Sprint 5 and 6 test still passes") is literally not met because Sprint 6 TC-6.41 fails. Not caused by this PR (out of scope; backlog for Sprint 6 test owner).
- Non-blocker: TC-8.33 deviates from the spec text (delete frontend/out then build in place); it builds in a copy including node_modules. Equivalent proof, slower. Acceptable.
- Non-blocker: 768px layout is manual-only per the spec and was not performed by the implementer; not verified here.
- Non-blocker: no test covers typing new text while a request is pending then success (input is cleared, see acceptance report).
Verdict: PASS_WITH_RISK (no blockers).

## Re-review (iteration 2)
bfce554 verified: useChat clears input only if unchanged; TC-8.2b passes (chat tests 43/43, tsc clean). Non-blocker 1 resolved; 2-4 sent to backlog by user decision. No blockers.
