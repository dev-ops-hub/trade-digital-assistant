# Sprint 8 Clarifications

- sprint: 8
- track: default
- review_iteration: 2
- generated_at: 2026-10-15
- author: sprintkit-review board

| # | Raised by | To | Question | Status |
|---|---|---|---|---|
| 1 | test-engineer | frontend-developer | TC-6.41 fails with Sprint 8 changes absent? | Resolved: package.json is not in the PR diff; implementer reports failure on main too. |
| 2 | product-manager | frontend-developer | Should input be cleared if the user typed during a pending request? | Open, non-blocking: spec silent. |
| 3 | product-manager | frontend-developer | Was the 768px / dock overlap checked visually? | Open, non-blocking: manual-only, not done per implementer. |

No unresolved clarification affects an acceptance criterion.

## Re-review (iteration 2)
bfce554 verified: useChat clears input only if unchanged; TC-8.2b passes (chat tests 43/43, tsc clean). Non-blocker 1 resolved; 2-4 sent to backlog by user decision. No blockers.
