// @vitest-environment node
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdtempSync, readFileSync, readdirSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join, resolve } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { DISCLAIMER_TEXT } from "../Disclaimer";

// Sprint 5's static-export test deletes frontend/out and builds in frontend/ concurrently, so
// the one Sprint 6 build runs in an isolated copy and never touches frontend/.next or frontend/out.
const frontend = resolve(__dirname, "..", "..", "..");
const EXCLUDED = new Set([".next", "out", "node_modules", "tsconfig.tsbuildinfo", "next-env.d.ts"]);

let tmp = "";
let copy = "";
let output = "";
let status: number | null = null;

function walk(dir: string): string[] {
  return readdirSync(dir).flatMap((n) => {
    const full = join(dir, n);
    return statSync(full).isDirectory() ? walk(full) : [full];
  });
}

beforeAll(() => {
  tmp = mkdtempSync(join(tmpdir(), "s6-export-"));
  copy = join(tmp, "frontend");
  cpSync(frontend, copy, {
    recursive: true,
    filter: (src) => src === frontend || !EXCLUDED.has(basename(src)) || resolve(src, "..") !== frontend,
  });
  cpSync(join(frontend, "node_modules"), join(copy, "node_modules"), { recursive: true, verbatimSymlinks: true });
  const r = spawnSync("npm", ["run", "build"], { cwd: copy, encoding: "utf8" });
  output = `${r.stdout}\n${r.stderr}`;
  status = r.status;
}, 240000);

afterAll(() => {
  if (tmp) rmSync(tmp, { recursive: true, force: true });
}, 120000);

describe("static export (isolated copy)", () => {
  it("TC-6.34 the wired page builds and the emitted HTML carries the disclaimer, theme and product title", () => {
    expect(status, output).toBe(0);
    const htmlPath = join(copy, "out", "index.html");
    expect(existsSync(htmlPath)).toBe(true);
    const html = readFileSync(htmlPath, "utf8");
    expect(html).toContain(DISCLAIMER_TEXT);
    expect(html).toContain('data-theme="terminal"');
    const title = html.match(/<title>([^<]*)<\/title>/)?.[1] ?? "";
    expect(title).toBe("Trade Digital Assistant");
    expect(title).not.toMatch(/Create Next App/i);
    expect(output).not.toMatch(/window is not defined/);
    expect(output).not.toMatch(/canvas/i);
  });

  it("TC-6.43 the emitted CSS has the theme, daisyUI and shell utilities and no light-mode paint", () => {
    const cssFiles = walk(join(copy, "out", "_next", "static")).filter((f) => f.endsWith(".css"));
    expect(cssFiles.length).toBeGreaterThan(0);
    const css = cssFiles.map((f) => readFileSync(f, "utf8")).join("\n");
    expect(css).toContain("--color-base-100");
    expect(css).toMatch(/\.btn\b/);
    expect(css).toMatch(/\.table\b/);
    expect(css).toMatch(/\.card\b/);
    expect(css).toContain(".grid-cols-12");
    expect(css).toContain(".col-span-12");
    expect(css).toContain(".lg\\:col-span-4");
    expect(css).toContain(".lg\\:col-span-8");
    expect(css).toContain(".text-signal-red-text");
    expect(css).not.toMatch(/prefers-color-scheme/);
    expect(css).not.toMatch(/:root\s*\{[^}]*--background:\s*#fff/i);
  });
});
