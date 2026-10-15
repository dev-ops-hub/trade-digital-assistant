// @vitest-environment node
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { basename, join, resolve } from "node:path";
import { afterAll, beforeAll, describe, expect, it } from "vitest";

// Sprint 5's static-export test deletes frontend/out and builds in frontend/ in parallel, so this
// build runs in an isolated copy (same approach as Sprint 6) and never races on frontend/.next or out/.
const frontend = resolve(__dirname, "..", "..", "..");
const EXCLUDED = new Set([".next", "out", "node_modules", "tsconfig.tsbuildinfo", "next-env.d.ts"]);

let tmp = "";
let copy = "";
let output = "";
let status: number | null = null;

beforeAll(() => {
  tmp = mkdtempSync(join(tmpdir(), "s8-export-"));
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

describe("static export with ChatPanel mounted (isolated copy)", () => {
  it("TC-8.33 build succeeds, out/index.html is written, page.tsx mounts <ChatPanel /> with no props", () => {
    expect(status, output).toBe(0);
    expect(existsSync(join(copy, "out", "index.html"))).toBe(true);
    expect(output).not.toMatch(/window is not defined/);
    expect(output).not.toMatch(/EventSource is not defined/);
    const page = readFileSync(join(frontend, "app", "page.tsx"), "utf8");
    expect(page).toMatch(/import\s+ChatPanel\s+from\s+["'][^"']*chat\/ChatPanel["']/);
    expect(page).toContain("<ChatPanel />");
    expect(page).not.toContain("onTurnComplete");
  });
});
