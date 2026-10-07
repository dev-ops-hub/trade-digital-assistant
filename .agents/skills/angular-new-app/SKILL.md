---
name: angular-new-app
description: Creates a new Angular app using the Angular CLI. This skill should be used whenever a user wants to create a new Angular application and contains important guidelines for how to effectively create a modern Angular application.
license: MIT
compatibility: Requires node, npm, and access to the internet
metadata:
  author: Angular Team @ Google
  version: '1.0'
---

# Angular New App

This skill is **bootstrap-only**. Use it only when the user is explicitly creating a brand new Angular app.

For all implementation work after scaffold (components, services, forms, routing, testing, architecture), route to `.agents/skills/angular-developer/SKILL.md`.

## Workflow

1. Check Angular CLI availability.
- If user requested a specific Angular version: use `npx @angular/cli@<version> new ...`
- Otherwise, prefer installed `ng` when available; fallback to `npx @angular/cli@latest new ...`

2. Create app non-interactively.
- Use: `ng new <app-name> ... --interactive=false --ai-config=<best-fit>`
- Recommended default for AI config: `--ai-config=agent`

3. Apply only needed flags.
- Common flags: `--routing`, `--style=scss|css|less`, `--ssr`, `--prefix=<prefix>`
- Use `--skip-tests` only when explicitly requested.

4. Validate scaffold.
- Run `ng build` and fix scaffold-time errors before proceeding.

5. Handoff.
- Continue feature development with `.agents/skills/angular-developer/SKILL.md`.

## Out of scope

- Do not provide broad Angular architecture guidance here.
- Do not duplicate forms/routing/testing/performance rules from `angular-developer`.
