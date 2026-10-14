import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

describe("chartAdapter", () => {
  it("TC-6.3 imports only lightweight-charts (and react) from packages", () => {
    const src = readFileSync(join(__dirname, "..", "chartAdapter.ts"), "utf8");
    const specifiers = [...src.matchAll(/(?:from|import)\s+["']([^"']+)["']/g)].map((m) => m[1]);
    const external = specifiers.filter((s) => !s.startsWith(".") && !s.startsWith("/"));
    expect(external).toContain("lightweight-charts");
    for (const s of external) expect(["lightweight-charts", "react"]).toContain(s);
  });
});
