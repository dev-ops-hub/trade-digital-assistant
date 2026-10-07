---
name: vercel-react-native-skills
description:
  React Native and Expo best practices for building performant mobile apps. Use
  when building React Native components, optimizing list performance,
  implementing animations, or working with native modules. Triggers on tasks
  involving React Native, Expo, mobile performance, or native platform APIs.
license: MIT
metadata:
  author: vercel
  version: '1.0.0'
---

# React Native Skills

Comprehensive best practices for React Native and Expo applications. Contains
rules across multiple categories covering performance, animations, UI patterns,
and platform-specific optimizations.

## When to Apply

Reference these guidelines when:

- Building React Native or Expo apps
- Optimizing list and scroll performance
- Implementing animations with Reanimated
- Working with images and media
- Configuring native modules or fonts
- Structuring monorepo projects with native dependencies

## Rule Categories by Priority

| Priority | Category         | Impact   | Prefix               |
| -------- | ---------------- | -------- | -------------------- |
| 1        | List Performance | CRITICAL | `list-performance-`  |
| 2        | Animation        | HIGH     | `animation-`         |
| 3        | Navigation       | HIGH     | `navigation-`        |
| 4        | UI Patterns      | HIGH     | `ui-`                |
| 5        | State Management | MEDIUM   | `react-state-`       |
| 6        | Rendering        | MEDIUM   | `rendering-`         |
| 7        | Monorepo         | MEDIUM   | `monorepo-`          |
| 8        | Configuration    | LOW      | `fonts-`, `imports-` |

## High-Impact Quick Reference

Use this compact set first. For full rule coverage, read `AGENTS.md` and `rules/`.

### Critical first

- `list-performance-virtualize` - Use FlashList for large lists
- `list-performance-item-memo` - Memoize row components and stabilize callbacks
- `list-performance-inline-objects` - Avoid inline objects/functions in item render paths

### High-value follow-up

- `animation-gpu-properties` - Animate transform/opacity only
- `navigation-native-navigators` - Prefer native stack/tabs for perf
- `ui-expo-image` - Use `expo-image` for image-heavy screens
- `ui-safe-area-scroll` - Correct safe-area behavior for scrollers

### Stability and maintainability

- `react-state-minimize` - Reduce broad state subscriptions
- `rendering-text-in-text-component` - Keep text wrapped in `Text`
- `monorepo-native-deps-in-app` - Keep native deps in app package in monorepos

## How to Use

Read individual rule files for detailed explanations and code examples:

```
rules/list-performance-virtualize.md
rules/animation-gpu-properties.md
```

Each rule file contains:

- Brief explanation of why it matters
- Incorrect code example with explanation
- Correct code example with explanation
- Additional context and references

## Full Compiled Document

For the complete guide with all rules expanded: `AGENTS.md`
