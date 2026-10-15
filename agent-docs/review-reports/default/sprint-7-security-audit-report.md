# Sprint 7 Security Audit Report

- sprint: 7
- track: default
- review_iteration: 1
- generated_at: 2026-10-15
- author: security-auditor (sprintkit-review board)
- PR: #27, head 5c68389

## Scope and method
Changed code under `backend/chat/**`, `backend/llm/**`, `app/main.py`, dependency change (`litellm`, `uv.lock`). gitleaks over the PR commit range: no leaks. semgrep, trivy and pip-audit not installed in the environment, so no deterministic dependency or SAST scan was run; review was manual.

## Findings
| ID | Severity | Status | Finding | Owner |
|---|---|---|---|---|
| SEC-1 | Low | Observation | `litellm>=1.105.1` is an open lower bound and adds a large transitive tree (about 1700 lock lines). `uv sync --frozen` pins it at build time, but no vulnerability scan of the lock was run. Recommend a pip-audit/trivy pass before deployment. | devops-engineer |
| SEC-2 | Low | Confirmed (accepted by spec A10/A14) | No maximum `message` length and no LLM request timeout: a large message or a hung provider ties up the request (and, since DB work is sync on the loop, the process). Single-user, no-auth v1, so accepted. | software-engineer (v2 note) |
| SEC-3 | Low | Observation | `logger.exception(...)` in the executor logs full tracebacks server-side for action failures. Nothing is returned to the client; acceptable. | none |

## Verified controls
- API key: never read in code (LiteLLM reads `OPENROUTER_API_KEY`), provider exceptions are replaced by a bare `LLMProviderError` (`raise ... from None`) and only the exception class name is logged; 502 body is the fixed constant. TC-7.8 / TC-7.39 cover it.
- No raw parser or exception text reaches responses or `chat_messages` (generic message, `INTERNAL_ACTION_ERROR`).
- SQL: all `chat_messages` statements are parameterised; no string-built SQL. Only `chat_messages` is written directly (TC-7.44 scan).
- LLM output is treated as untrusted: strict parser, non-finite quantities rejected, every action goes through shared validation. The model can only propose trades and watchlist changes already available to the single user.
- `LLM_MOCK` is read only in `llm/client.py`; mock mode cannot be triggered by a request.
- No auth/tenancy scaffolding added (Principle V).

No Critical, High or Medium findings.
