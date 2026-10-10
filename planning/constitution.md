<!--
Sync Impact Report
Version change: (none) → 1.0.0
Modified principles: n/a (initial ratification)
Added sections:
  - Core Principles: I. Fixed v1 Scope, No Silent Expansion
  - Core Principles: II. One Shared Validation Path
  - Core Principles: III. Simulated Money, Honest Framing
  - Core Principles: IV. Data Integrity Over Features
  - Core Principles: V. Single-User Simplicity by Design
  - Core Principles: VI. Test-Gated Delivery
  - Core Principles: VII. Process Fit for a Solo Build
  - Technical Constraints
  - Development Workflow & Quality Gates
  - Governance
Removed sections: none (initial document)
Follow-up TODOs: see TODO markers inline (amendment procedure cadence,
  compliance-review owner cross-check) and the Gaps list below.
-->

# Trade Digital Assistant Constitution

## Core Principles

### I. Fixed v1 Scope, No Silent Expansion
`agent-docs/idea.md` as-is, formalized by `planning/product-req-document(PRD).md`
(audited, round 2 PASS), is the sole source of truth for what v1 builds. Any
feature, screen, endpoint, or behavior not traceable to a PRD FR/NFR/epic or
the idea doc MUST NOT be built under the v1 label. Multi-tenancy, hosted
deployment, limit orders, short selling, and analytics/instrumentation are
named v2+ directions (PRD §9 Out of Scope) — proposing them for v1 is scope
creep, not a clarification, and MUST be flagged to the user rather than
quietly implemented.

**Rationale**: PRD Risk R5 names scope creep as the top risk precisely
because a solo, no-deadline build has no natural forcing function to stop
adding things. The PRD's own "nothing cut, nothing added mid-build" framing
(PRD §1, §9) is the project's only brake on that risk.

### II. One Shared Validation Path
Every trade or watchlist mutation — whether submitted through the manual
trade bar or proposed by the AI chat assistant — MUST pass through the
identical validation and execution code path, enforcing identical rules
(no short selling, no overspend, uniform `{"error": "..."}` responses) and
producing identical error text. The AI's execution surface MUST NOT bypass,
duplicate, or loosen validation that applies to manual trades.

**Rationale**: This is load-bearing for a dozen functional requirements
(FR-7, FR-24, FR-35, and others) and for the Agentic-AI Skeptic-Explorer persona's core trust
requirement: the AI's claimed action must always match reality. A second,
divergent validation path for AI-originated actions would reintroduce the
exact "AI just talks about doing things" failure mode the product exists to
disprove.

### III. Simulated Money, Honest Framing
The product MUST carry a persistent, unobtrusive UI disclaimer (FR-21b,
NFR-15) stating that all money and trades are simulated. The product
MUST NOT present itself, in UI copy, AI chat responses, or documentation,
as giving real financial advice or as a venue for real-money trading.

**Rationale**: PRD Risk R6 — "trading" plus an AI that autonomously executes
trades could be misread as real financial advice. This is a reputational/
trust boundary, not a cosmetic detail, and the PRD already resolved it as
in-scope (not deferred).

### IV. Data Integrity Over Features
Trade execution (cash debit/credit, position upsert/delete, trade-history
append, snapshot write) MUST be atomic — no partially applied trade is ever
observable (NFR-4). Portfolio state in SQLite MUST durably persist across
container restarts via the bind-mounted `db/` directory (NFR-5, FR-30). No
new feature may be accepted if it introduces a code path that can leave the
portfolio in an inconsistent or non-durable state, even temporarily.

**Rationale**: The entire product's credibility rests on the user trusting
the trading math (Risk-Free Practicer persona: "internally consistent portfolio math
is non-negotiable"). A UI feature is replaceable; a corrupted ledger is not.

### V. Single-User Simplicity by Design
v1 is self-hosted, single-user, and has no authentication, session
management, or access control (NFR-10) and no horizontal scaling or
networked database (NFR-11, ADR-003, ADR-004). This is an intentional
architectural choice for v1, not a known gap awaiting a fix. Work MUST NOT
introduce auth scaffolding, multi-tenant data isolation, or
horizontal-scaling infrastructure under the v1 label; such work belongs to
the named v2 "hosted multi-user deployment" direction (PRD §9) and MUST be
proposed as a distinct, explicitly-scoped effort, not folded into v1 commits.

**Rationale**: Stated directly by the user: v1's no-auth, single-user,
single-SQLite-file design is "not a limitation to fix"; multi-tenancy is an
explicit, named v2 direction. Treating it as unfinished work would
contradict the PRD's accepted architectural debt (ADR-003).

### VI. Test-Gated Delivery
No sprint ships a change without exercising the project's testing strategy
where applicable: backend `pytest`, frontend component tests, and Playwright
E2E tests run with `LLM_MOCK=true` for deterministic, zero-cost, reproducible
coverage of the chat/trade-execution path (idea.md §12; FR-29; PRD KR1.1–1.2,
KR3.2). A change touching the shared validation path (Principle II) or
trade/portfolio persistence (Principle IV) MUST have corresponding
pytest and/or E2E coverage before being considered done.

**Rationale**: Confirmed by the user as the project's quality gate. For a
solo, AI-assisted build with no second reviewer, deterministic automated
tests are the primary defense against regressions in the highest-risk code
paths (trade execution, AI auto-execution).

### VII. Process Fit for a Solo Build
Process and workflow principles in this project MUST be sized for one
developer working with heavy AI coding assistance and no fixed deadline —
not for team-scale ceremony. This means: no requirement to track velocity,
burndown, or usage analytics/KPIs (NFR-13 — v1 success is functional
completeness, not metrics); no multi-reviewer sign-off gates; and no process
principle in this document may be read as implying analytics or
instrumentation is required for v1.

**Rationale**: Explicitly confirmed by the user. A process principle that
accidentally mandates team-scale rigor (e.g., "all work must be reviewed by
a second engineer" or "track KPI X") would misfit the project's actual
constraints and contradict the confirmed PRD success criterion.

## Technical Constraints

- Deployment MUST remain a single Docker container, single port (8000),
  serving the Next.js static export and all `/api/*` routes from one FastAPI
  process, with SQLite persisted via bind mount, not a named volume
  (FR-30, NFR-9, ADR-002, ADR-004).
- SQLite is the only datastore for v1; a migration to a networked/
  multi-writer database is explicitly deferred to the v2 multi-tenancy
  effort (ADR-003) and MUST NOT be undertaken speculatively in v1.
- Market data MUST be served through one abstraction with two
  interchangeable implementations (simulator default, Massive optional)
  selected by `MASSIVE_API_KEY` presence; both MUST stay behaviorally
  conformant to the same downstream interface (FR-1, ADR-007).
- The LLM integration stack (LiteLLM → OpenRouter → Cerebras, structured
  output, no token streaming) is an accepted architectural decision
  (ADR-008) — changing it is a v2-level decision, not a mid-build swap.
- `TODO(NFR-3-SLO)`: no numeric LLM response-latency target exists (PRD
  Open Questions). This constitution does not invent one; if a hard SLO is
  later set, it amends this section.

## Development Workflow & Quality Gates

- Every change to the trade-execution or AI-action-execution path MUST be
  validated against Principle II (one shared path) before merge — if a new
  endpoint or AI action type is added, confirm it calls the same validation
  function/module as its manual-endpoint counterpart, not a parallel copy.
- Every sprint/milestone boundary (PRD §9: M1–M4) MUST have the applicable
  slice of idea.md §12's test strategy (pytest, component tests, Playwright
  with `LLM_MOCK=true`) passing before the next milestone starts work that
  depends on it.
- Any proposed feature, screen, or behavior not traceable to a PRD
  requirement MUST be raised to the user as a scope question before being
  built (Principle I) — this project has no silent-acceptance path for
  unscoped work, solo build or not.
- Documentation of accepted debt (ADR-003 SQLite, ADR-006 no limit
  orders/shorting, NFR-10/NFR-11 no auth/scaling) MUST be preserved in
  PRD §8/§9 and MUST NOT be "fixed" opportunistically without first amending
  the PRD or this constitution and naming it a v2 decision.

## Governance

This constitution supersedes ad hoc practice for this project. Its MUST
rules override any brief, sprint plan, or request that conflicts with them;
a conflict MUST be surfaced to the user with the principle number and the
conflicting text, not silently worked around (per
`.claude/sprintkit/CONSTITUTION.md` "Conflicts").

**Amendment procedure**: Amendments are made through `sprintkit-start`
(`args: "track:<track> constitution"`), which re-runs this drafting process
against the then-current PRD and any new user-stated principles. Amendments
preserve principles still valid and bump the version per the policy below.
`TODO(AMENDMENT-CADENCE)`: no fixed review cadence (e.g., per-milestone) has
been set by the user; amendments currently happen on-demand only, triggered
by a PRD change or a new user-stated principle.

**Versioning policy** (semantic versioning):
- MAJOR: backward-incompatible removal or redefinition of a principle
  (e.g., abandoning the shared-validation-path rule).
- MINOR: a new principle added, or materially expanded guidance on an
  existing one.
- PATCH: wording clarifications, typo fixes, non-semantic refinements.

**Compliance review expectations**: `sprintkit-review` treats a violated
MUST rule here as a Blocker, quoting the principle. `product-auditor`
treats a PRD requirement that contradicts a MUST rule here as P0, owned by
`USER` (the resolution is either to change the PRD or to amend this
constitution — never to silently pick one). `TODO(COMPLIANCE-OWNER)`: this
is a solo project, so "compliance review" in practice means the user
reviewing agent output against this document; no second human reviewer
exists or is expected (consistent with Principle VII).

**Version**: 1.0.0 | **Ratified**: 2026-10-09 | **Last Amended**: 2026-10-09
