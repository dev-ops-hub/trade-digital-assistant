# Sprint 7 Clarifications

- sprint: 7
- track: default
- review_iteration: 1
- generated_at: 2026-10-15
- author: sprintkit-review board

| # | Raised by | To | Question | Status |
|---|---|---|---|---|
| 1 | product-manager | software-engineer | Spec D17 left `backend.db.connection` / `backend.chat.store._now_iso` for Sprint 7 review. Confirm the backend-root form is intended. | Resolved from PR notes: backend-root imports used (user decision 2026-10-14). The stale spec text is a plan finding for TPM, non-blocking. |
| 2 | security-auditor | devops-engineer | `litellm` added with an open lower bound; was the lock scanned for vulnerabilities? | Open, non-blocking: no scanner available in the review environment; recommend a scan before deployment. |
| 3 | test-engineer | software-engineer | Will the missing-quote context omission get a test? | Open, non-blocking: disclosed as deferred in the PR. |
| 4 | product-manager | software-engineer | Live-provider smoke test with a real `OPENROUTER_API_KEY` performed? | Open, non-blocking: PR says nothing was run against a live provider. |

No unresolved clarification affects an acceptance criterion.
