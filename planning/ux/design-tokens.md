# Design tokens

**Status:** draft  **Styling layer:** Tailwind CSS 4 + daisyUI 5.7.x (project scope, `.claude/skills/daisyui/`) + a single custom dark theme  **Themes:** dark only (single `terminal` theme, no light mode — UXD-2)

Tiers: primitive (raw hex) → semantic (daisyUI's own colour names) → component (region-scoped usage). Under daisyUI the semantic tier is the library's names, and "Mapping to the stack" is the `@plugin "daisyui/theme"` block. Screens and components refer only to semantic and component tokens. No `prefix:` is configured, so class names are unprefixed.

---

## 1. Colour

### 1.1 Primitive (raw values — never referenced directly in components)

| Token | Hex | Source / intent |
|---|---|---|
| `ink.page` | `#0d1117` | idea.md §2 dark background (near-black blue-grey, never pure black) |
| `ink.card` | `#161b22` | elevated panel surface (derived) |
| `ink.raised` | `#21262d` | raised surface for hover/borders (derived) |
| `text.hi` | `#c9d1d9` | primary text on ink |
| `brand.blue` | `#209dd7` | idea.md §2 "Blue Primary" |
| `brand.purple` | `#753991` | idea.md §2 "Purple Secondary" (submit buttons) |
| `brand.yellow` | `#ecad0a` | idea.md §2 "Accent Yellow" |
| `signal.green` | `#2ea043` | up / profit / connected |
| `signal.red` | `#f85149` | down / loss / disconnected |
| `signal.red.text` | `#ff7b72` | lightened red for small error prose ≥ 4.5:1 on ink |
| `signal.amber` | `#d29922` | reconnecting / warning |
| `info.blue` | `#58a6ff` | informational messages (reserved, unused this sprint) |

### 1.2 Semantic (daisyUI names — the only names screens and components use)

| daisyUI name | Value | Role |
|---|---|---|
| `base-100` | `ink.page` | page background — the terminal's ground |
| `base-200` | `ink.card` | header bar, panels, watchlist surface |
| `base-300` | `ink.raised` | borders, hover row highlight, dividers |
| `base-content` | `text.hi` | all primary text/figures |
| `primary` | `brand.blue` | the one leading brand element (UXD-4 lead accent, selected row) |
| `primary-content` | `#ffffff` | text on primary |
| `secondary` | `brand.purple` | reserved (idea.md: submit buttons); no Sprint 5 use |
| `secondary-content` | `#ffffff` | text on secondary |
| `accent` | `brand.yellow` | reserved accent; applied sparingly in later sprints |
| `accent-content` | `ink.page` | text on accent (dark on yellow) |
| `neutral` | `#2d333b` | neutral fills (greyed reserved regions) |
| `neutral-content` | `text.hi` | text on neutral |
| `info` | `info.blue` | informational messages (reserved, Sprint 8) |
| `info-content` | `#ffffff` | text on info |
| `success` | `signal.green` | up flash, connected dot, up sparkline, gains |
| `success-content` | `#ffffff` | text on success (rare — success is used as tint/stroke here) |
| `warning` | `signal.amber` | reconnecting dot, caution |
| `warning-content` | `ink.page` | dark content on amber |
| `error` | `signal.red` | down flash, disconnected dot, down sparkline, destructive icon |
| `error-content` | `#ffffff` | text on error |

Secondary text is `base-content` at reduced alpha (`text-base-content/60`, `text-base-content/70`); it never introduces a second text colour.

### 1.3 Component tokens (region-scoped usage on top of semantic names)

| Token | Value | Used by |
|---|---|---|
| `header.lead-figure` | `base-content` at `text-4xl`, tabular | total portfolio value lead (UXD-4) |
| `header.secondary-figure` | `base-content`, tabular | cash figure |
| `header.label` | `base-content/60`, 11 px, caps-spaced | "Total value" / "Cash" |
| `dot.connected` | `success` + `status-success` | dot green |
| `dot.reconnecting` | `warning` + `status-warning` | dot yellow |
| `dot.disconnected` | `error` + `status-error` | dot red |
| `dot.label` | `base-content/70` | connected/reconnecting/disconnected word (UXD-8) |
| `flash.up` | `success` tint over `base-100` (≈ 22% alpha), fade to 0 | up tick (UXD-7) |
| `flash.down` | `error` tint over `base-100` (≈ 22% alpha), fade to 0 | down tick (UXD-7) |
| `price.value` | `base-content`, tabular, neutral always | price numeral (never coloured — UXD-7) |
| `change.value` | `base-content`, tabular, neutral always | change % (spec A13: no colour) |
| `sparkline.up` | `success` stroke | up trend (UXD-10) |
| `sparkline.down` | `error` stroke | down trend (UXD-10) |
| `sparkline.flat` | `base-content` at 60% | flat / single-point series (UXD-10) |
| `remove.icon` | `error` glyph colour, `btn-ghost` (transparent) fill | destructive remove control (token-by-intent) |
| `watchlist.error-text` | `signal.red.text` | inline add-error prose, ≥ 4.5:1 |
| `watchlist.notice-text` | `base-content/80` | remove/generic failure notice |
| `reserved.surface` | `neutral` at low alpha, `border-dashed border-base-300` | reserved-region placeholders |

### 1.3a Sprint 6/8 additions (additive — existing tokens above are unchanged; see Gap G6)

| Token | Value | Used by |
|---|---|---|
| `watchlist.selected-bg` | `primary` at ≈ 14% alpha fill + 2 px `primary` left border | selected watchlist row (UXD-18) |
| `tradebar.error-text` | `signal.red.text` | trade-bar inline error prose, ≥ 4.5:1 (UXD-14) |
| `tradebar.buy-fill` | `secondary` | Buy submit button (UXD-14) |
| `tradebar.sell-fill` | `neutral` | Sell button (UXD-14) |
| `heatmap.gain` | `success` at ≈ 28% alpha over `base-200` | profiting position tile (UXD-12) |
| `heatmap.loss` | `error` at ≈ 28% alpha over `base-200` | losing position tile (UXD-12) |
| `heatmap.tile-label` | `base-content` | ticker + signed $ on tiles (UXD-12) |
| `chat.bubble-user` | `neutral` (`chat-bubble-neutral`) | user message bubble (UXD-17) |
| `chat.bubble-assistant` | `base-200` (default bubble) | assistant message bubble (UXD-17) |
| `chat.confirm-bg` | `success` at ≈ 16% alpha, `success` left border | inline action confirmation (UXD-17) |
| `chat.failure-bg` | `error` at ≈ 12% alpha, `error` left border | inline action failure (UXD-17) |
| `chat.failure-text` | `signal.red.text` | inline failure prose, ≥ 4.5:1 (UXD-17) |

### 1.4 Contrast pairs

| Foreground | Background | Use | Target | Result |
|---|---|---|---|---|
| `base-content` (#c9d1d9) | `base-100` (#0d1117) | all body text and figures | AA 4.5:1 | UNVERIFIED |
| `base-content` | `base-200` (#161b22) | figures on header/panel | AA 4.5:1 | UNVERIFIED |
| `base-content/60` (secondary) | `base-100`/`base-200` | labels, notes, captions | AA 4.5:1 | UNVERIFIED |
| `watchlist.error-text` (#ff7b72) | `base-200` | inline add-error prose | AA 4.5:1 | UNVERIFIED |
| `primary` (#209dd7) | `base-200` | selected-row accent (if used) | AA 3:1 (large/UI) | UNVERIFIED |
| `success` (#2ea043) dot | `base-200` | connected dot (graphical object) | AA 3:1 (non-text) | UNVERIFIED |
| `warning` (#d29922) dot | `base-200` | reconnecting dot | AA 3:1 (non-text) | UNVERIFIED |
| `error` (#f85149) dot | `base-200` | disconnected dot | AA 3:1 (non-text) | UNVERIFIED |
| `error` glyph (#f85149) | `base-200` | remove x (graphical object) | AA 3:1 (non-text) | UNVERIFIED |
| `heatmap.tile-label` (base-content) | `heatmap.gain`/`heatmap.loss` tint over `base-200` | ticker + $ on heatmap tiles | AA 4.5:1 | UNVERIFIED |
| `chat.failure-text` (#ff7b72) | `base-200` | inline chat failure prose | AA 4.5:1 | UNVERIFIED |
| `chat.confirm-bg` success tint vs `base-content` text | `base-200` | inline chat confirmation | AA 4.5:1 | UNVERIFIED |
| `secondary` button fill vs `secondary-content` (#ffffff) | `base-200` | Buy submit button label | AA 4.5:1 | UNVERIFIED |
| `neutral` button fill vs `neutral-content` | `base-200` | Sell button label | AA 4.5:1 | UNVERIFIED |
| `watchlist.selected-bg` (primary 14%) vs `base-content` | `base-200` | selected row text | AA 4.5:1 | UNVERIFIED |
| `chart.series` (base-content) | `base-200` (chart plot) | main / P&L line (graphical) | AA 3:1 | UNVERIFIED |
| flash tint vs base-100 | | decorative transient only; resting numeral is the 4.5:1 pair above | decorative | n/a |

Every pair above is tagged `UNVERIFIED` and must be measured by the owner's toolchain; see README "Verification still to run". The dot is a graphical object (3:1) because its state also carries a text label (UXD-8), so it is not the only indicator.

---

## 2. Type

Single UI family + a mono family for data. System stacks (no font bundling in v1 — ASSUMPTION A4) with tabular numerals enforced for every number.

| Token | Size / line-height / weight | Use |
|---|---|---|
| `text-label` | 11 / 1.3 / 600, uppercase, `letter-spacing: .08em` | panel titles, header labels |
| `text-cell` | 12 / 1.3 / 500 | watchlist table cells, secondary figures |
| `text-body` | 14 / 1.5 / 400 | notices, empty-state prose, chat (Sprint 8) |
| `text-symbol` | 14 / 1.2 / 700, mono | ticker symbols |
| `text-figure-sm` | 14 / 1.2 / 500, mono | prices, change % |
| `text-stat` | 20 / 1.2 / 600, tabular | cash figure (header secondary, UXD-4) |
| `text-lead` | 36 / 1.1 / 600, tabular | total portfolio value (hero, ≥ 2.5× body, UXD-4) |

Families: sans = `system-ui, -apple-system, "Segoe UI", Roboto, Inter, sans-serif`; mono = `ui-monospace, "SF Mono", "JetBrains Mono", Menlo, monospace`. All numerals use `font-variant-numeric: tabular-nums` (the reference terminal's `.num` utility) so columns do not jitter as prices move.

The lead (36 px) is 2.57× the body (14 px), satisfying doctrine's display ≥ 2.5× body. `text-lead` is used once — on the total value — per the one-thing-leads rule.

---

## 3. Spacing, radius, borders

4 px rhythm; compact density class (UXD-5).

| Token | Value | Use |
|---|---|---|
| `space-1` | 4 px | intra-cell gap (symbol vs sparkline) |
| `space-2` | 8 px | column gaps, label-to-figure gap |
| `space-3` | 12 px | panel padding (compact) |
| `space-4` | 16 px | header padding, grid gap |
| `space-5` | 20 px | outer page padding at wide width |
| row height | 28 px | watchlist row (compact) |
| `radius-selector` | `0.25rem` | checkboxes/badges |
| `radius-field` | `0.25rem` | inputs, buttons |
| `radius-box` | `0.25rem` | panels/cards — terminal stays near-square |
| `border-width` | 1 px | all borders (daisyUI `--border: 1px`) |
| `depth` | 0 | flat surfaces, no drop shadows (data-dense) |
| `noise` | 0 | no grain |

Reserved-region placeholders use `border-dashed` + `neutral` tint so they read as "not yet built", distinct from real panels (solid `border-base-300`).

---

## 4. Motion

| Token | Duration / easing | Use | Reduced-motion behaviour |
|---|---|---|---|
| `motion.flash` | 500 ms / `ease-out` | price flash fade (NFR-2) | fade disabled → instant on/off, no lingering tint |
| `motion.hover` | 120 ms / `ease-out` | row hover, control hover | disabled |
| `motion.dot` | none (instant) | dot colour/label change in the event's render pass (spec NFR-5.3) | n/a |
| `motion.sparkline` | none | sparkline redraws instantly per event | n/a |

`motion.flash` is exactly 500 ms per NFR-2 and spec NFR-5.1; a new change restarts it (spec FR-5.6, D3). Every motion token honours `@media (prefers-reduced-motion: reduce)` — the flash becomes an instant blink, never a slide or parallax.

---

## 5. Chart colours

Sparklines (this sprint) and the Sprint 6 charts share one up/down vocabulary, so the whole terminal reads one way.

| Token | Value | Non-colour cue |
|---|---|---|
| `chart.up` | `success` (`signal.green` #2ea043) | the signed change % (`+…`), and the sparkline's `role="img"` name ("up") |
| `chart.down` | `error` (`signal.red` #f85149) | the signed change % (`-…`), and the name ("down") |
| `chart.neutral` | `base-content` at 60% | a name of "flat" / no sign movement |
| `chart.grid` | `base-300` (decorative, ~1.4:1 accepted as non-essential per data-viz rule 3) | n/a |

### 5a Sprint 6/8 chart additions (additive — see Gap G6)

| Token | Value | Non-colour cue / note |
|---|---|---|
| `chart.series` | `base-content` (full strength) | the main chart's selected-ticker price line and the P&L total-value line — a single neutral series each |
| `chart.series-area` | `base-content` at ≈ 8% alpha | optional area fill under the line (decorative) |
| `chart.zero-line` | `base-300` (dashed) | P&L value reference at the first snapshot / $10k cost basis (decorative reference) |

These are fixed colours (daisyUI colours rule 11 permits a fixed colour where content must keep its meaning in all themes — here up/down is semantic, not theme-swappable). The single-theme product has no theme swap, so the "fixed" nature is moot but the intent (up/down are stable signals) is stated.

---

## 6. Mapping to the stack

The semantic tier and the theme are expressed together as the daisyUI theme block. In `frontend/app/globals.css`:

```css
@import "tailwindcss";
@plugin "daisyui" {
  themes: false; /* disable built-ins; ship exactly one theme (UXD-2) */
}
@plugin "daisyui/theme" {
  name: "terminal";
  default: true;
  prefersdark: false;
  color-scheme: dark;

  --color-base-100: oklch(21% 0.014 255);
  --color-base-200: oklch(25% 0.014 255);
  --color-base-300: oklch(28% 0.014 255);
  --color-base-content: oklch(86% 0.008 250);
  --color-primary: oklch(67% 0.130 230);
  --color-primary-content: oklch(100% 0 0);
  --color-secondary: oklch(41% 0.140 315);
  --color-secondary-content: oklch(100% 0 0);
  --color-accent: oklch(78% 0.160 85);
  --color-accent-content: oklch(21% 0.014 255);
  --color-neutral: oklch(33% 0.012 255);
  --color-neutral-content: oklch(86% 0.008 250);
  --color-info: oklch(72% 0.140 250);
  --color-info-content: oklch(100% 0 0);
  --color-success: oklch(61% 0.190 150);
  --color-success-content: oklch(98% 0.01 150);
  --color-warning: oklch(72% 0.150 80);
  --color-warning-content: oklch(21% 0.014 255);
  --color-error: oklch(64% 0.230 25);
  --color-error-content: oklch(98% 0.01 25);

  --radius-selector: 0.25rem;
  --radius-field: 0.25rem;
  --radius-box: 0.25rem;
  --size-selector: 0.25rem;
  --size-field: 0.25rem;
  --border: 1px;
  --depth: 0;
  --noise: 0;
}
```

The page root sets `data-theme="terminal"` on `<html>` (Next.js root layout). The OKLCH values are approximate conversions of the hex primitives in §1.1; they are the implementer's starting values and the exact contrast of every pair in §1.4 remains `UNVERIFIED` until the owner runs the measurement.

The two fixed component-level signals not expressible as a daisyUI theme variable — the lightened error prose (`signal.red.text` #ff7b72) and the flash tint alpha — are implemented as component-scoped CSS custom properties in the relevant module CSS (`watchlist.module.css`), mapped onto the theme: `--color-watchlist-error-text` and `--flash-alpha: 22%`. They reference the theme's colours via `color-mix(in oklab, var(--color-error) var(--flash-alpha), transparent)` rather than hardcoding a second red.

---