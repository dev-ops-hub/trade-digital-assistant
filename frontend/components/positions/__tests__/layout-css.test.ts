import { existsSync, readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

const root = join(__dirname, "..", "..", "..");
const DIRS = ["chart", "heatmap", "positions", "tradebar", "disclaimer", "pnlchart"];

function sources(dir: string): string[] {
  if (!existsSync(dir)) return [];
  return readdirSync(dir).flatMap((name) => {
    const full = join(dir, name);
    if (name === "__tests__") return [];
    if (statSync(full).isDirectory()) return sources(full);
    return /\.(tsx?|jsx?)$/.test(name) ? [full] : [];
  });
}

const files = [
  ...DIRS.flatMap((d) => sources(join(root, "components", d))),
  join(root, "app", "page.tsx"),
].filter(existsSync);
const text = files.map((f) => readFileSync(f, "utf8")).join("\n");

describe("layout classes", () => {
  it("TC-6.35 no fixed width above 768px, no forced scroll or nowrap, table in overflow-x-auto", () => {
    for (const m of text.matchAll(/\b(?:min-|max-)?w-\[(\d+)px\]/g)) {
      expect(Number(m[1]), m[0]).toBeLessThanOrEqual(768);
    }
    expect(text).not.toMatch(/\bw-screen\b/);
    expect(text).not.toMatch(/\boverflow-x-scroll\b/);
    expect(text).not.toMatch(/\bwhitespace-nowrap\b/);
    const table = readFileSync(join(root, "components", "positions", "PositionsTable.tsx"), "utf8");
    expect(table).toMatch(/overflow-x-auto[^]*<table/);
  });

  it("TC-6.35 the shell uses grid-cols-12 and col-span-* once page.tsx carries it (Part B)", () => {
    const page = readFileSync(join(root, "app", "page.tsx"), "utf8");
    if (!/data-testid="shell"/.test(page)) return; // shell not wired yet
    expect(page).toMatch(/grid-cols-12/);
    expect(page).toMatch(/col-span-/);
  });
});
