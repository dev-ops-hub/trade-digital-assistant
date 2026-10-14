import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const root = join(__dirname, "..", "..", "..");
const DIRS = ["chart", "heatmap", "positions", "tradebar", "disclaimer", "pnlchart"];

function walk(dir: string): string[] {
  if (!existsSync(dir)) return [];
  return readdirSync(dir).flatMap((name) => {
    const full = join(dir, name);
    if (name === "__tests__") return [];
    return statSync(full).isDirectory() ? walk(full) : [full];
  });
}

const all = DIRS.flatMap((d) => walk(join(root, "components", d)));
const code = all.filter((f) => /\.(tsx?|jsx?)$/.test(f));
const read = (f: string) => readFileSync(f, "utf8");
const extra = [join(root, "app", "page.tsx"), join(root, "components", "watchlist", "WatchlistRow.tsx")];

const ALLOWED_ALPHA = new Set([
  "text-base-content/60",
  "text-base-content/70",
  "bg-primary/15",
  "bg-success/28",
  "bg-error/28",
]);
const SEMANTIC =
  "base-100|base-200|base-300|base-content|primary(?:-content)?|secondary(?:-content)?|accent(?:-content)?|neutral(?:-content)?|info(?:-content)?|success(?:-content)?|warning(?:-content)?|error(?:-content)?";

describe("styling guard", () => {
  it("TC-6.48 no stylesheets, no css imports, no alias imports", () => {
    expect(all.filter((f) => /\.(css|scss|sass|less)$/.test(f))).toEqual([]);
    for (const f of code) {
      const src = read(f);
      expect(src, f).not.toMatch(/import[^;]*["'][^"']+\.css["']/);
      expect(src, f).not.toMatch(/from\s+["']@\//);
    }
    // page.tsx is guarded once Part B has wired the shell into it
    const page = read(join(root, "app", "page.tsx"));
    if (/data-testid="shell"/.test(page)) expect(page).not.toMatch(/from\s+["']@\//);
  });

  it("TC-6.48 no colour literals outside chartAdapter.ts and no dynamic colour classes", () => {
    for (const f of code) {
      if (f.endsWith("chartAdapter.ts")) continue;
      const src = read(f);
      expect(src, f).not.toMatch(/#[0-9a-fA-F]{3,8}\b/);
      expect(src, f).not.toMatch(/\brgba?\(/);
      expect(src, f).not.toMatch(/\b(?:bg|text|border)-\$\{/);
    }
  });

  it("TC-6.48 the sources use at least one daisyUI component class", () => {
    const joined = code.map(read).join("\n");
    expect(joined).toMatch(/\b(?:card|btn|table|input)\b/);
  });

  it("TC-6.48 semantic-colour alpha classes stay on the contrast-measured allow-list", () => {
    const re = new RegExp(`\\b(?:text|bg|border)-(?:${SEMANTIC})/\\d+`, "g");
    for (const f of [...code, ...extra.filter(existsSync)]) {
      for (const m of read(f).matchAll(re)) expect(ALLOWED_ALPHA.has(m[0]), `${m[0]} in ${f}`).toBe(true);
    }
  });
});
