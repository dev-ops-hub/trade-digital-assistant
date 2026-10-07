# Sprintkit git host resolution

Reference: [.claude/sprintkit/GIT-HOST.md](GIT-HOST.md)

Resolve host once before PR/MR operations. Reuse the resolved value for the whole skill run.

## Resolve host

1. If agent-config/git.json exists, read provider (auto, github, gitlab) and optional host.
2. If provider is missing or auto, derive from origin remote hostname.
3. If host is explicitly configured, ensure it matches origin host; otherwise stop and ask for correction.
4. Export GH_HOST or GITLAB_HOST for non-default hosts.
5. Validate CLI install and auth status before running PR/MR commands.

## Usage contract

- Use GitHub commands for github provider and GitLab commands for gitlab provider.
- In user-facing text, say PR for GitHub and MR for GitLab.
- Do not duplicate command tables in each skill; reference GIT-HOST.md.
