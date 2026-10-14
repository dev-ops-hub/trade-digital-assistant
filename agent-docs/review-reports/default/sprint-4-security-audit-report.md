---
sprint: 4
track: default
review_iteration: 2
generated_at: 2026-10-14
pr: 19
author: security-auditor (sprintkit-review board)
---
# Sprint 4 Security Audit (PR #19)

Constitution: v1.0.0. No scanner run; semantic review of the diff.

| # | Severity | Status | Finding |
|---|---|---|---|
| S1 | Low | Confirmed | No ticker length or charset cap. Simulator mode stores/tracks any non-empty string of any length (FR-4.6 permits "any non-empty"); error echo is capped at 32 chars but the stored row, simulator track set and DELETE path are not. Massive path uses `urllib.parse.quote(ticker, safe='')`, so no path/URL injection. Single-user local app: DB bloat only. |
| S2 | Low | Observation | Massive API key is sent as an `apiKey` query parameter (Polygon-compatible style). Not logged by this code (network-failure log omits URL; HTTPError path logs nothing). Risk only if a proxy/access log records URLs. |
| S3 | Low | Confirmed | Lookup collapses 5xx/network/401/403 into "could not be resolved" (client.py `_lookup`). Fail-closed (no row written), but a revoked key at runtime looks like an unknown symbol and hides the cause. Spec mandates only 429 special handling (FR-4.9a). |
| S4 | Info | OK | SQL uses parameter binding throughout; no auth scaffolding added (Principle V); no new third-party dependency (stdlib urllib in worker thread); 10s timeout set. |
| S5 | Info | OK | Check-auth non-200/non-401/403 (incl. network failure) continues with a warning: key rejection is only detected on 401/403, which matches FR-4.15 text. |

No Critical/High/Medium findings.

## Iteration 2 (re-review of 26df0db)

No new security findings. Added logging in `_lookup` records only ticker and HTTP status (no key or body). Post-commit untrack/track failures are logged, not raised. N5 remains an open assumption.

## Iteration 2 (re-review of 26df0db)

No new security findings. Added logging in `_lookup` records only ticker and HTTP status (no key or body). Post-commit untrack/track failures are logged, not raised. N5 remains an open assumption.
