import { execSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

type Pkg = {
  dependencies: Record<string, string>;
  devDependencies: Record<string, string>;
  scripts: Record<string, string>;
};

const frontend = join(__dirname, "..", "..", "..");
const current = JSON.parse(readFileSync(join(frontend, "package.json"), "utf8")) as Pkg;
const lock = JSON.parse(readFileSync(join(frontend, "package-lock.json"), "utf8")) as {
  packages: Record<string, unknown>;
};

/** The pre-Sprint-6 package.json: the first ref that does not yet carry lightweight-charts. */
function baseline(): Pkg | null {
  for (const ref of ["origin/main", "main", "HEAD"]) {
    try {
      const text = execSync(`git show ${ref}:frontend/package.json`, {
        cwd: frontend,
        stdio: ["ignore", "pipe", "ignore"],
      }).toString();
      if (!text.includes("lightweight-charts")) return JSON.parse(text) as Pkg;
    } catch {
      // ref missing: try the next
    }
  }
  return null;
}

const NEW_DEPS = ["lightweight-charts"];
const NEW_DEV = ["tailwindcss", "@tailwindcss/postcss", "postcss", "daisyui"];

describe("package.json", () => {
  it("TC-6.41 adds only lightweight-charts and the styling toolchain", () => {
    expect(current.dependencies["lightweight-charts"]).toBeDefined();
    expect(current.dependencies.recharts).toBeUndefined();
    for (const name of [...NEW_DEPS, ...NEW_DEV]) {
      expect(lock.packages[`node_modules/${name}`], name).toBeDefined();
    }
    const base = baseline();
    if (base === null) return; // Sprint 6 already merged into every ref: nothing to diff against
    const added = (now: Record<string, string>, was: Record<string, string>) =>
      Object.keys(now).filter((k) => !(k in was));
    expect(added(current.dependencies, base.dependencies).sort()).toEqual(NEW_DEPS);
    expect(added(current.devDependencies, base.devDependencies).sort()).toEqual([...NEW_DEV].sort());
    expect(added(current.scripts, base.scripts)).toEqual([]);
    expect(current.scripts).toEqual(base.scripts);
    for (const [k, v] of Object.entries(base.dependencies)) expect(current.dependencies[k]).toBe(v);
    for (const [k, v] of Object.entries(base.devDependencies)) expect(current.devDependencies[k]).toBe(v);
  });
});
