import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { CHART_LINE_COLOR } from "../../chart/chartAdapter";

const css = readFileSync(join(__dirname, "..", "..", "..", "app", "globals.css"), "utf8");
const MARGIN = 0.1;
const warnings: string[] = [];

type RGB = [number, number, number];
const clamp01 = (x: number) => Math.min(1, Math.max(0, x));

/** OKLCH -> linear sRGB -> gamma sRGB, channels clamped to [0,1] (warns on clipping). */
function oklchToSrgb(name: string, L: number, C: number, hDeg: number): RGB {
  const h = (hDeg * Math.PI) / 180;
  const a = C * Math.cos(h);
  const b = C * Math.sin(h);
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  const lin: RGB = [
    4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
    -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
    -0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s,
  ];
  if (lin.some((c) => c < 0 || c > 1)) warnings.push(name);
  return lin.map((c) => {
    const v = clamp01(c);
    return v <= 0.0031308 ? 12.92 * v : 1.055 * v ** (1 / 2.4) - 0.055;
  }) as RGB;
}

function hexToSrgb(hex: string): RGB {
  const h = hex.replace("#", "");
  return [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16) / 255) as RGB;
}

const themeBlock = css.match(/@plugin\s+"daisyui\/theme"\s*\{([^}]*)\}/)?.[1] ?? "";
function themeColor(name: string): RGB {
  const m = themeBlock.match(new RegExp(`--color-${name}:\\s*oklch\\(\\s*([\\d.]+)%\\s+([\\d.]+)\\s+([\\d.]+)\\s*\\)`));
  if (!m) throw new Error(`theme variable --color-${name} not found in globals.css`);
  return oklchToSrgb(name, Number(m[1]) / 100, Number(m[2]), Number(m[3]));
}
function cssHex(name: string): RGB {
  const m = css.match(new RegExp(`--color-${name}:\\s*(#[0-9a-fA-F]{6})`));
  if (!m) throw new Error(`variable --color-${name} not found in globals.css`);
  return hexToSrgb(m[1]);
}

const over = (fg: RGB, alpha: number, bg: RGB): RGB =>
  fg.map((c, i) => alpha * c + (1 - alpha) * bg[i]) as RGB;
const lum = (c: RGB) => {
  const [r, g, b] = c.map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
};
const ratio = (a: RGB, b: RGB) => {
  const [hi, lo] = [lum(a), lum(b)].sort((x, y) => y - x);
  return (hi + 0.05) / (lo + 0.05);
};

const base100 = themeColor("base-100");
const base200 = themeColor("base-200");
const base300 = themeColor("base-300");
const content = themeColor("base-content");
const surfaces: Array<[string, RGB]> = [
  ["base-100", base100],
  ["base-200", base200],
  ["base-300", base300],
];

interface Pair {
  name: string;
  fg: RGB;
  bg: RGB;
  target: number;
}
const pairs: Pair[] = [
  { name: "base-content on base-100", fg: content, bg: base100, target: 4.5 },
  { name: "base-content on base-200", fg: content, bg: base200, target: 4.5 },
  ...[60, 70].flatMap((n) =>
    surfaces.map(([s, bg]) => ({
      name: `base-content/${n} over ${s}`,
      fg: over(content, n / 100, bg),
      bg,
      target: 4.5,
    })),
  ),
  { name: "error prose #ff7b72 on base-200", fg: cssHex("signal-red-text"), bg: base200, target: 4.5 },
  { name: "secondary-content on secondary", fg: themeColor("secondary-content"), bg: themeColor("secondary"), target: 4.5 },
  { name: "neutral-content on neutral", fg: themeColor("neutral-content"), bg: themeColor("neutral"), target: 4.5 },
  {
    name: "base-content on primary/15 over base-200",
    fg: content,
    bg: over(themeColor("primary"), 0.15, base200),
    target: 4.5,
  },
  {
    name: "base-content on success/28 over base-200",
    fg: content,
    bg: over(themeColor("success"), 0.28, base200),
    target: 4.5,
  },
  {
    name: "base-content on error/28 over base-200",
    fg: content,
    bg: over(themeColor("error"), 0.28, base200),
    target: 4.5,
  },
  ...["primary", "success", "warning", "error"].map((n) => ({
    name: `${n} on base-200 (graphical)`,
    fg: themeColor(n),
    bg: base200,
    target: 3,
  })),
  { name: "chart line colour on base-200 (graphical)", fg: hexToSrgb(CHART_LINE_COLOR), bg: base200, target: 3 },
];

describe("contrast", () => {
  it("TC-6.47 every NFR-6.8 pair meets its target plus the 0.1 margin", () => {
    const lines: string[] = [];
    const failures: string[] = [];
    for (const p of pairs) {
      const r = ratio(p.fg, p.bg);
      lines.push(`${p.name}: ${r.toFixed(2)}:1 (target ${p.target}:1 + ${MARGIN})`);
      if (!(r >= p.target + MARGIN)) failures.push(`${p.name} ${r.toFixed(2)}:1`);
    }
    console.log(`TC-6.47 measured contrast ratios\n${lines.join("\n")}`);
    if (warnings.length) console.warn(`TC-6.47 clipped to sRGB gamut: ${[...new Set(warnings)].join(", ")}`);
    expect(failures).toEqual([]);
  });

  it("TC-6.47 a theme variable that is missing fails the test", () => {
    expect(() => themeColor("does-not-exist")).toThrow(/not found/);
  });
});
