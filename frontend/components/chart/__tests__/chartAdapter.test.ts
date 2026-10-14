import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it, vi } from "vitest";

vi.mock("lightweight-charts", () => ({
  createChart: vi.fn(),
  ColorType: { Solid: "solid" },
  LineSeries: {},
  LineStyle: { Dashed: 2 },
}));

import { strictlyAscending } from "../chartAdapter";

describe("chartAdapter", () => {
  it("TC-6.3 imports only lightweight-charts (and react) from packages", () => {
    const src = readFileSync(join(__dirname, "..", "chartAdapter.ts"), "utf8");
    const specifiers = [...src.matchAll(/(?:from|import)\s+["']([^"']+)["']/g)].map((m) => m[1]);
    const external = specifiers.filter((s) => !s.startsWith(".") && !s.startsWith("/"));
    expect(external).toContain("lightweight-charts");
    for (const s of external) expect(["lightweight-charts", "react"]).toContain(s);
  });

  it("strictlyAscending keeps every point and nudges equal or backwards times apart", () => {
    const out = strictlyAscending([
      { time: 10, value: 1 },
      { time: 10, value: 2 },
      { time: 9, value: 3 },
      { time: 20, value: 4 },
    ] as never);
    expect(out.map((p) => p.time)).toEqual([10, 11, 12, 20]);
    expect(out.map((p) => p.value)).toEqual([1, 2, 3, 4]);
    expect(strictlyAscending([])).toEqual([]);
  });

  it("strictlyAscending replaces non-finite times", () => {
    const out = strictlyAscending([
      { time: Number.NaN, value: 1 },
      { time: Number.NaN, value: 2 },
    ] as never);
    expect(out.map((p) => p.time)).toEqual([0, 1]);
  });
});
