import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

type Pkg = {
  dependencies: Record<string, string>;
  devDependencies: Record<string, string>;
};

const frontend = join(__dirname, "..", "..", "..");
const current = JSON.parse(readFileSync(join(frontend, "package.json"), "utf8")) as Pkg;
const lock = JSON.parse(readFileSync(join(frontend, "package-lock.json"), "utf8")) as {
  packages: Record<string, unknown>;
};

const NEW_DEPS = ["lightweight-charts"];
const NEW_DEV = ["tailwindcss", "@tailwindcss/postcss", "postcss", "daisyui"];

// The original check diffed package.json against the pre-Sprint-6 version found in git
// (origin/main, main, HEAD). That depended on which refs a clone had: a stale local `main`
// made it fail. Sprint 6 is merged, so the diff is retired; the checks below do not read git.
describe("package.json", () => {
  it("TC-6.41 carries lightweight-charts and the styling toolchain, and not recharts", () => {
    for (const name of NEW_DEPS) expect(current.dependencies[name], name).toBeDefined();
    for (const name of NEW_DEV) expect(current.devDependencies[name], name).toBeDefined();
    expect(current.dependencies.recharts).toBeUndefined();
    expect(current.devDependencies.recharts).toBeUndefined();
    for (const name of [...NEW_DEPS, ...NEW_DEV]) {
      expect(lock.packages[`node_modules/${name}`], name).toBeDefined();
    }
  });
});
