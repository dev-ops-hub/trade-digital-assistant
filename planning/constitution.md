# Trade Digital Assistant Constitution

## Core Principles

### I. Explicit Consent for AI-Originated Changes
- No AI-originated change to cash, positions or trade records MUST occur without an explicit user Confirm action on that specific proposal. Typed chat text (for example "yes") MUST NOT execute a trade; only the Confirm control does. (FR-30, O-1, G-2)
- A proposal MUST be created in state `pending`, MUST change no portfolio state, and MUST be validated at proposal time and again at confirm time. (FR-30, FR-33)
- Confirm MUST be idempotent: a repeated or concurrent confirm of one proposal MUST create exactly one trade. Reject MUST leave state unchanged. Proposal state transitions MUST follow the FR-34a table. (FR-32, FR-34a)
- Every trade record MUST carry an `origin` of `manual` or `ai_confirmed`, and AI-originated trades executed without confirmation MUST be 0. (FR-14, G-2)
- The assistant MUST NOT claim execution of a trade it only proposed. (AB-2, NFR-9)
- Manual trades have no confirm dialog in v1. This is an ASSUMPTION in the PRD (Q-4), not a rule of this constitution; it does not weaken the rules above.

**Rationale**: The user stated "AI trades requires confirmation". The learner keeps every decision (PRD §1, O-1).

### II. Core Features Survive Assistant and Provider Failure
- With no `OPENROUTER_API_KEY`, an LLM error or an LLM timeout, the app MUST start, and price, watchlist, trade and portfolio operations MUST keep succeeding. (FR-36, NFR-2, G-3)
- `POST /api/chat` MUST return 503 `{"error": "assistant unavailable"}` in those cases, never an unhandled 500. The LLM call MUST time out after 30 seconds. (FR-36)
- `/api/health` MUST return 200 independent of LLM and market-provider state, including with no keys set. (FR-50)
- On market-provider failure the app MUST show last known prices marked stale and MUST NOT silently fall back to the simulator. (FR-7, R-7)
- All API keys MUST be optional for start-up. (FR-45, O-2)
- Market data MUST sit behind one interface. (NFR-12)

**Rationale**: Only chat degrades when the assistant is down (O-2, G-3).

### III. Honest Data Display
- The UI MUST persistently label the data source "Simulated prices" or "Real market data" from the backend's actual mode. The data source MUST be real only when `MASSIVE_API_KEY` is non-empty, otherwise the simulator. (FR-3, FR-8, NFR-7)
- The change figure MUST be labelled with its true baseline ("Change since start" in simulator mode; "Daily change" in real-data mode). (FR-8)
- Stale prices MUST be marked. A ticker with no price MUST display "no price", never 0. A position with no price MUST show unrealized P&L as "n/a", never 0. (FR-7, FR-23)
- Manual trades and Confirm MUST be blocked with 400 "price is stale" when the price is stale or missing. (FR-7)
- Direction and status MUST NOT rely on colour alone. (FR-9, NFR-8)
- The assistant MUST ground figures in app data, MUST abstain when it cannot ground an answer (no position, no price, unknown ticker), and MUST decline guarantees and personalised-advice claims. (FR-40, FR-41, AB-1 to AB-4, NFR-9)
- A "not financial advice" note MUST be visible in the chat panel. (FR-51)

**Rationale**: The user stated prices are simulated unless the market-data key is configured, and success is being able to "trade confidently and use assistant to explain a position". Confidence requires that the learner never mistakes simulated for real (R-2, R-1).

### IV. Money Integrity
- Money MUST NOT be computed or stored as binary floating point; it MUST use integer cents or Decimal. (NFR-3, R-10) TODO(MONEY_REPRESENTATION): the PRD leaves integer cents vs Decimal to the architect (PRD §8); record the decision in an ADR and amend this principle.
- Trade amounts MUST round half-up to the cent per trade. Quantity MUST be finite, greater than 0, at most 1,000,000 shares and at most 4 decimal places. (FR-15)
- Totals (cash plus the sum of position values) MUST reconcile to the cent, and a reconciliation test MUST exist. (FR-22, R-10)
- Position cost basis MUST be weighted average on buy and unchanged on sell, and the position row MUST be deleted at zero quantity. (FR-18)
- Shorting MUST be rejected, and no real-money or brokerage order path MUST exist. (FR-17, PRD §9)
- Unwatching a ticker MUST NOT change its position. (FR-26)

**Rationale**: The PRD requires "totals reconcile to the cent" and the idea.md float storage is a recorded defect (R-10, §11 inconsistencies).

### V. Atomic, Idempotent, Server-Validated Trades
- Each trade MUST be atomic and race-safe: two simultaneous buys that together exceed cash MUST yield exactly one success. (FR-20, NFR-2)
- A rejected trade MUST return a valid error (HTTP 400 with `{"error": "..."}`) and change no state. (PRD §6 preamble)
- Confirmed AI trades MUST use the same validation and execution path as manual trades. (FR-31)
- Trade records MUST be append-only. (FR-14)
- All input, including every LLM output field (negative quantity, unknown side, oversized quantity, malformed structure), MUST be validated server-side as untrusted. Malformed LLM output MUST yield a notice, no proposals and no state change. (FR-29, FR-38, NFR-5, R-11)
- Chat messages, proposal statuses, watchlist, portfolio and last simulated prices MUST persist in SQLite across restarts. (FR-13, FR-24, FR-25, FR-37, NFR-3)
- If the DB mount is missing or unwritable, or the file is corrupt, the app MUST fail with a clear error and MUST NOT run silently in memory. (FR-46)

**Rationale**: Concurrency, retries and untrusted model output are the main ways a learner's portfolio could change without their intent (R-11, FR-20).

### VI. Local-Only, Secret-Safe Access
- The container port MUST be published on `127.0.0.1` only (`127.0.0.1:8000:8000`); the app MUST be unreachable from another LAN host. (FR-48, O-5, R-9)
- v1 MUST have no authentication and access is limited to people with access to the machine; the app MUST NOT be exposed to a network before auth is added. (PRD §1, NFR-5, user statement)
- Secrets MUST come only from env or a gitignored `.env`, and MUST NOT appear in logs, the DB, API responses or the UI. `.env.example` MUST contain no real keys. (FR-45, FR-49, NFR-10, R-14)
- The explain log MUST stay in local SQLite and MUST NOT leave the machine; no remote telemetry. (FR-42, NFR-6, PRD §9)

**Rationale**: An unauthenticated app is safe only when reachable from the local machine alone (R-9, R-14). The user stated access is "User who have access to the machine".

### VII. Testable by Design
- `LLM_MOCK=true` MUST give deterministic replies (proposal, explain, invalid proposal, failure) with no network call. (FR-52)
- The automated suite MUST pass in CI and MUST cover: a proposal changes no state; confirm executes once; reject changes nothing; assistant unavailable (G-2); core operations succeeding with no key and with a forced LLM error (G-3); the FR-34a transition table; stale-price block; proposal expiry; a double-confirm race yielding one trade. (FR-53)
- Tests MUST NOT require a real LLM or market-data key. (FR-52, FR-53)
- A change that breaks G-2 or G-3 tests MUST NOT be merged. (G-2, G-3)
- Explain requests MUST be logged locally with outcome `answered`, `abstained` or `unavailable`, including unavailable ones. (FR-42, R-5, R-6)

**Rationale**: G-2 and G-3 are only credible if automated tests verify them without external services (FR-53).

## Additional Constraints

- Stack retained from idea.md: one container on port 8000, FastAPI with uv, Next.js static export, SQLite bind mount at `db/trade-digital-assistant.db`, SSE, LiteLLM to OpenRouter. (PRD §8)
- Platform: Docker on macOS and Linux. Windows is P2. (NFR-4)
- Accessibility: keyboard-operable core flows (trade, confirm/reject, chat, explain) and AA contrast. (NFR-8)
- Out of scope in v1 and MUST NOT be added without amending the PRD: AI auto-execution, real money, limit/stop orders, shorting, margin, fees, auth and multi-user, realized P&L. (PRD §9)
- TODO(PORTFOLIO_CONTEXT_DISCLOSURE): PRD Q-18 is open on whether sending portfolio context to OpenRouter must be disclosed (NFR-6). No rule is written until the user decides.
- TODO(ASSISTANT_ADVICE_RESPONSE): PRD Q-2 is open on how the assistant responds to advice requests; only AB-4 (decline guarantees and personalised advice) is binding for now.

## Development Workflow

- Every change MUST trace to a PRD requirement ID (FR, NFR) or amend the PRD first.
- Work MUST NOT merge while the FR-53 suite fails in CI. TODO(CI_PLATFORM): the PRD says "pass in CI" without naming a system.
- Architecture decisions listed in PRD §8 (confirmation protocol and proposal lifecycle, fill price at confirm time, real-data failure behaviour, explain log and intent classification, money representation, loopback publishing) MUST be recorded as ADRs.
- Logs MUST be reviewed for secret leakage as part of any change that adds logging. (NFR-10, FR-49)

## Governance

**Amendment procedure**: Amendments are proposed in writing with the PRD requirement or user statement they derive from, and take effect when approved and recorded in the Sync Impact Report. TODO(AMENDMENT_APPROVER): the PRD does not name an approver; until set, the product owner (the user) approves.

**Versioning policy**: Semantic versioning. MAJOR for removing or redefining a principle in a backward-incompatible way; MINOR for adding a principle or section or materially expanding guidance; PATCH for clarification and wording.

**Compliance review expectations**: Each plan, spec and PR MUST state which principles it touches and confirm no MUST rule is violated; a conflict is flagged rather than worked around. TODO(COMPLIANCE_REVIEW_CADENCE): review frequency is not stated in the PRD.

**Version**: 1.0.0 | **Ratified**: 2026-10-04 | **Last Amended**: 2026-10-04
