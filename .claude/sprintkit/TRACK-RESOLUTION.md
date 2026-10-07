# Sprintkit track resolution

Use this procedure in every sprintkit skill before reading PRD/sprint artifacts.

## Inputs

- Optional args token: track:<name>

## Resolve track

1. If args contains track:<name>:
- track:default -> planning/product-req-document(PRD).md and planning/sprint.md
- track:<name> -> planning/<name>-product-req-document(PRD).md and planning/<name>-sprint.md
2. Otherwise scan planning/ for:
- product-req-document(PRD).md and *-product-req-document(PRD).md
- sprint.md and *-sprint.md
3. Select track:
- One track: use it and state which one
- Multiple tracks: ask the user to pick
- None: stop and suggest /sprintkit-start

## Outputs

Persist these values for the skill session:

- track_name (default or slug)
- prd_file
- sprint_file
- session_file:
- default track -> planning/session.md
- named track -> planning/<name>-session.md

## Notes

- Resolve once per skill invocation, then pass the resolved paths into subagent prompts.
- If a skill is read-only and does not require sprint_file, keep prd_file/track_name and skip sprint-specific checks.
