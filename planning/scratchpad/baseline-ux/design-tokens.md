# Design tokens — Trade Digital Assistant

**Status:** draft  **Styling layer:** daisyUI 5 + Tailwind CSS 4, CSS custom properties  **Themes:** dark (default, Sprint 2); light (deferred to Sprint 8 accessibility pass)

Tiers: primitive (raw values) -> semantic (meaning) -> component (use). Under daisyUI the semantic tier uses daisyUI semantic colour names; component tokens map to daisyUI utility classes.

---

## Colour

### Primitive palette (OKLCH, dark theme)

These values underpin the daisyUI `dark` built-in theme. They are listed here for reference; design code uses semantic tokens only.

| Tier | Token | Approx value | Notes |
|---|---|---|---|
| primitive | `base.100` | `oklch(20% 0.02 260)` | Page background (near-black) |
| primitive | `base.200` | `oklch(24% 0.02 260)` | Slightly elevated surface |
| primitive | `base.300` | `oklch(28% 0.02 260)` | Table row hover, dividers |
| primitive | `base.content` | `oklch(92% 0.01 260)` | Primary text on base |
| primitive | `success.500` | `oklch(62% 0.18 145)` | Up / gain green |
| primitive | `success.content` | `oklch(15% 0.08 145)` | Text on success bg |
| primitive | `error.500` | `oklch(60% 0.20 25)` | Down / loss red |
| primitive | `error.content` | `oklch(15% 0.08 25)` | Text on error bg |
| primitive | `warning.500` | `oklch(68% 0.18 80)` | Stale / caution amber |
| primitive | `warning.content` | `oklch(15% 0.08 80)` | Text on warning bg |
| primitive | `neutral.700` | `oklch(35% 0.01 260)` | Muted backgrounds |

### Semantic tokens (mapped to daisyUI colour roles)

| Semantic token | daisyUI colour | Use |
|---|---|---|
| `color.surface.page` | `base-100` | Page background |
| `color.surface.elevated` | `base-200` | Table header row, header bar |
| `color.surface.row-hover` | `base-300` | Table row :hover |
| `color.text.primary` | `base-content` | Body text, price values |
| `color.text.secondary` | `base-content/60` | Column headers, helper text |
| `color.text.muted` | `base-content/40` | "no price" placeholder |
| `color.feedback.success` | `success` | Up-tick background flash, gain text |
| `color.feedback.success-text` | `success-content` | Text on success badge |
| `color.feedback.error` | `error` | Down-tick background flash, loss text |
| `color.feedback.error-text` | `error-content` | Text on error badge |
| `color.feedback.warning` | `warning` | Stale badge background |
| `color.feedback.warning-text` | `warning-content` | Stale badge text |
| `color.action.destructive` | `error` | Remove button (ghost, hover fills error) |
| `color.action.primary` | `primary` | Add submit button |
| `color.border.default` | `base-300` | Table rule, form border |
| `color.focus-ring` | `primary/80` | Focus outline (2px offset, 2px width) |
| `color.status.connected` | `success` | daisyUI `status-success` dot (ConnectionIndicator, DataSourceLabel simulator state) |
| `color.status.reconnecting` | `warning` | daisyUI `status-warning` dot (ConnectionIndicator reconnecting, DataSourceLabel unknown state) |
| `color.status.disconnected` | `error` | daisyUI `status-error` dot (ConnectionIndicator disconnected) |

### Contrast pairs

All pairs are for the dark theme. Values are approximate; each must be verified against the built daisyUI dark palette.

| Foreground | Background | Use | Target | Result |
|---|---|---|---|---|
| `base-content` | `base-100` | Body text, prices | AA 4.5:1 | UNVERIFIED |
| `base-content/60` | `base-100` | Column headers | AA 4.5:1 | UNVERIFIED |
| `base-content/40` | `base-100` | "no price" text | AA 4.5:1 for normal text | UNVERIFIED |
| `success-content` | `success` | Gain badge text | AA 4.5:1 | UNVERIFIED |
| `error-content` | `error` | Loss badge text | AA 4.5:1 | UNVERIFIED |
| `warning-content` | `warning` | Stale badge text | AA 4.5:1 | UNVERIFIED |
| `base-content` | `base-200` | Header bar text | AA 4.5:1 | UNVERIFIED |
| `success` | `base-100` | Flash background at peak opacity (30%) | 3:1 UI component | UNVERIFIED |
| `error` | `base-100` | Flash background at peak opacity (30%) | 3:1 UI component | UNVERIFIED |
| `primary` | `base-100` | Connected indicator dot | 3:1 UI | UNVERIFIED |
| `warning` | `base-100` | Reconnecting indicator dot | 3:1 UI | UNVERIFIED |
| `error` | `base-100` | Disconnected indicator dot | 3:1 UI | UNVERIFIED |
| `primary-content` | `primary` | Add button label | AA 4.5:1 | UNVERIFIED |
| `error-content` | `error` | Remove button (hover/active fill) | AA 4.5:1 | UNVERIFIED |
| `base-content` | `base-100` | "Simulated prices" label | AA 4.5:1 | UNVERIFIED |

Note: the "Simulated prices" label and the connection indicator text are body-size (14–16 px) and therefore need 4.5:1, not the 3:1 allowed for large text. NFR-2.9 and NFR-2.16 are both AA body requirements.

---

## Type

| Token | Size / line height / weight | Use |
|---|---|---|
| `text.display` | 18 px / 24 px / 600 | App title "Trade Digital Assistant" |
| `text.label` | 12 px / 16 px / 500 | "Simulated prices", "Connected" — persistent status labels |
| `text.body` | 14 px / 20 px / 400 | Table cell content, add-form input text |
| `text.body-mono` | 14 px / 20 px / 400, tabular nums | Price values, change-% figures |
| `text.caption` | 12 px / 16 px / 400 | Column headers, helper copy, inline error messages |
| `text.badge` | 11 px / 14 px / 500 | Badge labels ("stale", "Connected", etc.) |

Figures (price, change %) use `tabular-nums` so values align in the table as they update. The `font-variant-numeric: tabular-nums` Tailwind utility class achieves this.

---

## Spacing, radius, borders

Base unit: 4 px (Tailwind spacing scale `0.25 rem = 4 px`).

| Token | Value | Use |
|---|---|---|
| `space.1` | 4 px | Icon gap, badge padding |
| `space.2` | 8 px | Table cell padding (vertical) |
| `space.3` | 12 px | Table cell padding (horizontal), form field gap |
| `space.4` | 16 px | Section vertical rhythm |
| `space.6` | 24 px | Header bar horizontal padding |
| `space.8` | 32 px | Page horizontal padding (desktop) |
| `space.16` | 64 px | Page horizontal padding at max width |
| `radius.sm` | 4 px (`rounded`) | Badge corners |
| `radius.md` | 6 px (`rounded-md`) | Button corners, input corners |
| `border.width` | 1 px | Table rules, input border |

---

## Motion

| Token | Duration / easing | Use | Reduced-motion behaviour |
|---|---|---|---|
| `motion.flash-duration` | 500 ms / `ease-out` | Price cell background flash (up or down) | `animation-duration: 0.01ms` — effectively instant, leaves static arrow visible |
| `motion.transition-fast` | 100 ms / `ease-in-out` | Button hover colour change, focus ring appearance | Preserved (user expectation; very short) |
| `motion.transition-status` | 150 ms / `ease-in-out` | Connection indicator colour change | Preserved |

The flash keyframe:

```css
@keyframes flash-up {
  0%   { background-color: oklch(62% 0.18 145 / 30%); }
  100% { background-color: transparent; }
}
@keyframes flash-down {
  0%   { background-color: oklch(60% 0.20 25 / 30%); }
  100% { background-color: transparent; }
}
.animate-flash-up  { animation: flash-up  500ms ease-out forwards; }
.animate-flash-down { animation: flash-down 500ms ease-out forwards; }
@media (prefers-reduced-motion: reduce) {
  .animate-flash-up,
  .animate-flash-down { animation-duration: 0.01ms; }
}
```

---

## Chart colours

Not applicable in Sprint 2. Sprint 4 and beyond may add sparklines (US-6, P1); chart tokens will be added at that point from the `data-viz.json` token set.

---

## Mapping to the stack

The stack is **Next.js static export + daisyUI 5 + Tailwind CSS 4**.

### CSS custom properties layer

The daisyUI dark theme is activated by `data-theme="dark"` on `<html>` in `frontend/src/app/layout.tsx`. daisyUI emits its semantic colour names as CSS custom properties (e.g. `--color-base-100`, `--color-success`). Tailwind utilities reference them automatically.

No separate CSS custom-properties layer is needed; the daisyUI theme block in the Tailwind config is the single source of truth.

### Tailwind theme block

```js
// frontend/tailwind.config.js (illustrative — Sprint 2 engineer verifies the exact daisyUI 5 config API)
@plugin "daisyui" {
  themes: dark --default, light;
}
```

### Motion tokens

The two flash keyframes and their classes are added to `frontend/src/app/globals.css`. No other hardcoded values appear in component code.

### Font stack

System UI sans-serif stack: `font-sans` (Tailwind default). No custom web font is loaded in Sprint 2; loading a web font for a local app has no benefit.

### Tabular numerals

Applied with Tailwind utility `tabular-nums` on the price cell and change-% cell in `WatchlistTable`. This is a component-level token equivalent and requires no extra config.
