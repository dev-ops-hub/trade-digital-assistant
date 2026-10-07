---
name: frontend-router
description: Lightweight frontend intent router for Angular, React, Next.js, React Native, Vercel optimization, and UI audit tasks. Use this skill first when user intent is broad ("optimize frontend", "help with UI", "fix performance", "add animations") so only the most relevant execution skill is invoked.
metadata:
  author: repo
  version: "1.0.0"
---

# Frontend Router

Route broad frontend requests to one focused skill to reduce token use and avoid overlapping triggers.

## Inputs to classify

- Framework: Angular, React/Next.js, React Native, or unknown
- Intent: setup, architecture, performance, animation, accessibility audit

## Routing rules

1. Angular setup/new app:
- Route to `angular-developer`
- Use setup path from `.agents/skills/angular-developer/SKILL.md`

2. Angular implementation/architecture/forms/routing/DI:
- Route to `angular-developer`

3. React/Next architecture or component API design:
- Route to `vercel-composition-patterns`

4. React/Next performance and bundle issues:
- Route to `vercel-react-best-practices`

5. View transitions / route or shared-element animation in React:
- Route to `vercel-react-view-transitions`

6. React Native or Expo performance/UI:
- Route to `vercel-react-native-skills`

7. Vercel cost/platform optimization on deployed apps:
- Route to `vercel-optimize`

8. UI/UX/accessibility compliance audit:
- Route to `web-design-guidelines`

## Tie-breakers

- If request mentions Vercel bill, invocations, build minutes, or transfer cost, prefer `vercel-optimize`.
- If request mentions shared elements or route/page transitions, prefer `vercel-react-view-transitions`.
- If request mentions boolean prop proliferation or compound components, prefer `vercel-composition-patterns`.
- If request is only "make React faster", prefer `vercel-react-best-practices`.

## Output contract

State exactly one primary skill choice and optional secondary fallback only if the primary result is insufficient.
