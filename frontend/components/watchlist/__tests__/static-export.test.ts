// @vitest-environment node
import { spawnSync } from "node:child_process";
import { existsSync, rmSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";

const root = fileURLToPath(new URL("../../../", import.meta.url));

describe("static export", () => {
  it(
    "TC-5.21 npm run build succeeds and writes out/index.html",
    () => {
      rmSync(`${root}out`, { recursive: true, force: true });
      const r = spawnSync("npm", ["run", "build"], { cwd: root, encoding: "utf8" });
      const output = `${r.stdout}\n${r.stderr}`;
      expect(r.status, output).toBe(0);
      expect(existsSync(`${root}out/index.html`)).toBe(true);
      expect(output).not.toMatch(/EventSource is not defined/);
      expect(output).not.toMatch(/window is not defined/);
    },
    120000,
  );
});
