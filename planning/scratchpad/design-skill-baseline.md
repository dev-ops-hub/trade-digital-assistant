# RED phase: baseline for `sprintkit-design`

Two fresh-context `general-purpose` agents, 2026-10-06, same task ("design the UI for Sprint 2"),
no `sprintkit-design` skill present. A got a clean `planning/ux/`; B started partway through A's
run and saw A's output. Recorded per `superpowers:writing-skills` (RED before GREEN).

## Test-setup defect (mine)

Both agents ran in the same working tree without `isolation: "worktree"`, so they collided in
`planning/ux/`. A is a clean baseline (empty directory at start); B is contaminated — but the
contamination revealed F4, which a clean run would not have. Not re-run: both agents independently
showed F1-F3, so the signal is consistent. Re-running isolated would cost ~20 min and ~230k tokens
for marginal gain. Judgement recorded so it can be revisited.

## What both got RIGHT (do not belabor in the skill)

- **Found `ux-designer` and the `designing-user-interfaces` deliverable set.** A dispatched the
  agent; B produced the five canonical files matching the templates. "Find the agent" is not the
  skill's job.
- **Honesty about unmeasurable checks.** A tagged 30 `UNVERIFIED`; both stated contrast as targets
  with a verification list and neither fabricated a ratio. The agent file already enforces this.
- **Constitution citation.** Both opened with `Constitution: v1.0.0 read` and mapped principles to
  screen elements (direction not by colour alone, "Simulated prices" label, "no price" text).

## Failures the skill must address

**F1 — invented file layout.** A wrote `planning/ux/sprint-2-design.md`, 868 lines / 49 KB, a
monolith duplicating the five canonical files beside it. A per-sprint stage naturally reaches for
`sprint-N-design.md`; that defeats the shared system (tokens and IA decided once) and produces one
silo per sprint. The skill must pin the canonical set and say screens are *added* to `screens/`,
never collected into a per-sprint document.

**F2 — no per-sprint design status.** Neither produced an equivalent of the sprint file's
`**Spec:** not written yet`. A `screens:next` selector cannot work without it: nothing on disk says
which sprints are designed. B's README states scope in prose ("Sprint 2 only") — unparseable. The
skill needs a per-sprint status row and a `**Design:**` line on the sprint, mirroring `**Spec:**`.

**F3 — slice leakage.** Both designed Sprint 3 and Sprint 5/6 placeholder zones into the Sprint 2
page, and both raised out-of-slice questions (A: prominence of the Sprint 5 disclaimer; B: placing
FR-2.51 "Not financial advice" in Sprint 2 to "settle" it). The page shell genuinely cannot be
designed in fragments, so the fix is not a prohibition: the skill must put the shell in the
one-time system run and scope per-slice runs to that slice's own regions.

**F4 — no reconciliation of existing design.** B found A's monolith and *accommodated* it —
"it is noted in README.md" — rather than reconciling or flagging the duplication. A second run over
the same track must detect what exists, extend it, and report a conflict instead of annotating it.

**F5 — one screen for a five-story sprint.** Both produced a single `S01-watchlist-page.md`. Right
answer here (Sprint 2 is one page), but neither said *why*, so there is no evidence they would split
when a sprint spans screens. The skill should make the screen inventory come from the sprint's
stories rather than from the page count.

## Consequence for the repo

`planning/ux/` now holds test output, not approved design: `README.md`, `ux-design.md`,
`decisions.md`, `design-tokens.md`, `screens/S01-watchlist-page.md` and A's stray
`sprint-2-design.md`. Every decision is `Proposed`; nothing is owner-accepted. Delete or keep for
comparison — asked the user, not yet answered. Do not let it be mistaken for real design.
