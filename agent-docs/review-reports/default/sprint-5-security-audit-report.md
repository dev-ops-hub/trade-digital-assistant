---
sprint: 5
track: default
review_iteration: 2
generated_at: 2026-10-15
pr: 21
author: security-auditor (sprintkit-review board)
---
# Sprint 5 Security Audit Report (PR #21)

Constitution: v1.0.0 read. Principles II, V checked.

Scope: frontend components, hooks, config, package.json/lock. No backend, IaC or Docker change.

| ID | Severity | Status | Finding |
|---|---|---|---|
| S1 | Low | Confirmed | `npm audit`: 5 high advisories (braces ReDoS chain) reachable only via `eslint-config-next` (dev tooling, lint-time on developer files). `--omit=dev` reports 0. Not shipped in the static export. Track for a dependency bump; not a blocker. |
| S2 | Info | Observation | Backend `{error}` text and ticker symbols are rendered as React text children (auto-escaped); no `dangerouslySetInnerHTML`, `innerHTML`, `eval`, `localStorage`/`sessionStorage` use anywhere in non-test code (grep VERIFIED). |
| S3 | Info | Observation | Ticker in the DELETE path is `encodeURIComponent`-encoded; POST body is `JSON.stringify`. Requests limited to GET stream, GET portfolio, GET/POST/DELETE watchlist (FR-5.20, TC-5.35). Same-origin relative URLs; no secrets, tokens or credentials handled; no auth scaffolding (Principle V). |
| S4 | Info | Observation | No client-side ticker validation beyond empty/whitespace; validation stays in the backend (Principle II). |

No Critical, High or Medium findings in shipped code. New dev dependencies: vitest, jsdom, @testing-library/*, @vitejs/plugin-react, typescript, @types/* (all dev-only).

## Iteration 2
Fix commit 70528d1 adds a request-ordering guard, an aria attribute, a config rename and tests. No new inputs, sinks, dependencies or network surface. No new findings; iteration 1 status unchanged (dev-only audit findings remain non-blocking, `--omit=dev` clean).
