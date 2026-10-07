# Skill Governance and Token Budget

Use this checklist before merging any skill change.

## Skill type budgets

- Router/orchestrator skill: target <= 2,000 tokens
- Worker/execution skill: target <= 3,500 tokens
- Reference/utility skill: target <= 2,500 tokens
- Specialist deep-dive skill: target <= 4,000 tokens only when unavoidable

## Required structure

1. Clear scope: when to use and when not to use
2. Minimal quick-start path
3. Link to deeper references instead of embedding long catalogs
4. Explicit output contract
5. Deterministic fallback behavior for missing prerequisites

## Duplication guardrails

Do not duplicate shared sprintkit protocol logic across skills.

Use these shared docs:

- `.claude/sprintkit/TRACK-RESOLUTION.md`
- `.claude/sprintkit/SESSION-HANDLING.md`
- `.claude/sprintkit/CONSTITUTION-GATE.md`
- `.claude/sprintkit/HOST-RESOLUTION.md`
- `.claude/sprintkit/MERGE-MODE.md`
- `.claude/sprintkit/SPEC-TC-RULES.md`

## Trigger quality checks

- Avoid broad trigger terms that collide with other skills
- Add explicit exclusion notes for overlapping domains
- Prefer one primary skill choice plus optional fallback, not many simultaneous routes

## Review checklist

- [ ] Skill scope is explicit and bounded
- [ ] Repeated protocol text replaced by shared references
- [ ] Quick reference is compact and high-impact
- [ ] Full matrix/details moved to references when possible
- [ ] No contradictory guidance with sibling skills
- [ ] Output contract is clear and testable
- [ ] File passes diagnostics checks

## Change reporting

For each skill update, report:

1. Before/after line count
2. Net reduction in embedded repeated guidance
3. Any behavior changes and migration notes
4. Any new overlap risks introduced
