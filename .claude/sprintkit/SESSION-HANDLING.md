# Sprintkit session handling

This is a compact companion to SESSION.md. Follow SESSION.md as the source of truth.

Reference: [.claude/sprintkit/SESSION.md](SESSION.md)

## Required behavior

1. Right after track resolution, read the session_file before other workflow steps.
2. If session status is active and active skill matches, resume from recorded Step and In progress.
3. If files on disk conflict with session notes, files on disk win. Record the mismatch in History.
4. Update session_file before every pause, stop, approval request, or question.
5. Subagents read session context when needed but do not write the session file.

## Branch behavior

- Follow section 0 in SESSION.md for track-branch handling.
- Exception: sprintkit-autopilot and autopilot runners use their own branch/worktree flow during Build.

## Writing checklist

Keep updates short and operational:

- Update Active skill, Step, Resume with
- Rewrite In progress with current waiting-on question
- Append one History line per milestone
- Do not copy PRD/sprint content into session file
- Do not write secrets
