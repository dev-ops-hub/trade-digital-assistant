import { cleanup, render } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import Sparkline from "../Sparkline";

afterEach(cleanup);

function coords(poly: Element) {
  return (poly.getAttribute("points") ?? "")
    .trim()
    .split(/\s+/)
    .map((p) => p.split(",").map(Number) as [number, number]);
}

describe("Sparkline", () => {
  it("TC-5.7 empty and single series draw no segment; three points map to the viewBox", () => {
    for (const pts of [[], [5]]) {
      const { container } = render(<Sparkline points={pts} />);
      expect(container.querySelector("svg")).not.toBeNull();
      expect(container.querySelector("polyline")).toBeNull();
      cleanup();
    }
    const { container } = render(<Sparkline points={[1, 2, 3]} />);
    const svg = container.querySelector("svg")!;
    const h = Number(svg.getAttribute("viewBox")!.split(/\s+/)[3]);
    const poly = container.querySelectorAll("polyline");
    expect(poly).toHaveLength(1);
    const c = coords(poly[0]);
    expect(c).toHaveLength(3);
    expect(c[0][0]).toBeLessThan(c[1][0]);
    expect(c[1][0]).toBeLessThan(c[2][0]);
    expect(c[0][1]).toBeGreaterThan(h * 0.8); // lowest price near the bottom
    expect(c[2][1]).toBeLessThan(h * 0.2); // highest price near the top
    expect(c[1][1]).toBeGreaterThan(c[2][1]);
    expect(c[1][1]).toBeLessThan(c[0][1]);
  });
});
