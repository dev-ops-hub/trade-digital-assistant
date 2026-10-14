import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";

const read = (rel: string) => readFileSync(new URL(rel, import.meta.url), "utf8");
const watchlistCss = read("../watchlist.module.css");
const headerCss = read("../../header/header.module.css");

/** Return the text of the rule blocks whose selector matches. */
function blocks(css: string, selector: RegExp): string[] {
  const out: string[] = [];
  const re = /([^{}]+)\{([^{}]*)\}/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(css))) if (selector.test(m[1])) out.push(m[2]);
  return out;
}

describe("watchlist.module.css flash", () => {
  it("TC-5.22 uses a 500ms duration for both flash colours and no other duration", () => {
    for (const dir of ["up", "down"]) {
      const b = blocks(watchlistCss, new RegExp(`data-flash="${dir}"`)).join("\n");
      expect(b).toMatch(/animation\s*:[^;]*\b500ms\b/);
    }
    const durations = watchlistCss.match(/\b\d*\.?\d+m?s\b/g) ?? [];
    expect(durations.length).toBeGreaterThan(0);
    for (const d of durations) expect(d).toBe("500ms");
  });
});

function pxWidths(css: string): number[] {
  const out: number[] = [];
  const re = /(?:^|[\s;{])(?:min-)?width\s*:\s*([^;}]+)/g;
  let m: RegExpExecArray | null;
  while ((m = re.exec(css))) {
    const v = m[1].trim();
    if (/calc\(|var\(|minmax|%/.test(v)) continue;
    const n = v.match(/^(-?\d*\.?\d+)(px|vw|rem|em)$/);
    if (!n) continue;
    const x = Number(n[1]);
    out.push(n[2] === "px" ? x : n[2] === "vw" ? x * 7.68 : x * 16);
  }
  return out;
}

describe("tablet layout rules (768px proxy)", () => {
  it("TC-5.28 has no fixed width above 768px, no overflow-x scroll, and fluid containers", () => {
    for (const css of [watchlistCss, headerCss]) {
      for (const w of pxWidths(css)) expect(w).toBeLessThanOrEqual(768);
      expect(css).not.toMatch(/overflow-x\s*:\s*scroll/);
    }
    expect(headerCss).toMatch(/flex-wrap\s*:\s*wrap/);
    expect(watchlistCss).toMatch(/grid-template-columns\s*:[^;]*minmax\(/);
  });
});
