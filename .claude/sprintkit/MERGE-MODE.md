# Sprintkit merge mode and base branch

Use this in skills that route PR/MR targets across main or epic branches.

## Mode resolution order

1. Args token: epic -> epic mode, main -> main mode.
2. Invocation intent: phrases such as PR of PRs, epic branch, keep main clean -> epic mode.
3. Resume safety: if origin/epic/<track> exists and epic->main PR/MR is open, stay in epic mode.
4. Default: main mode.

## Outputs

- mode: main or epic
- base_branch:
- main mode -> main
- epic mode -> epic/<track>

## Pass-through rules

- Skills that open PR/MR must pass the resolved base branch explicitly.
- Loop and implement flows should propagate base:<branch> unchanged when provided.
- Epic mode forces autopilot concurrency to 1.
