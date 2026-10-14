import { describe, expect, it } from "vitest";
import { layout } from "../treemap";

const W = 400;
const H = 300;
const area = (r: { w: number; h: number }) => r.w * r.h;

describe("treemap layout", () => {
  it("TC-6.5 area equals weight x container, no overlap, inside, remainder blank", () => {
    const rects = layout(
      [
        { ticker: "AAPL", quantity: 10, current_price: 190 },
        { ticker: "MSFT", quantity: 5, current_price: 400 },
      ],
      10000,
      W,
      H,
    );
    expect(rects).toHaveLength(2);
    const aapl = rects.find((r) => r.ticker === "AAPL")!;
    const msft = rects.find((r) => r.ticker === "MSFT")!;
    expect(area(msft) / area(aapl)).toBeCloseTo(2000 / 1900, 6);
    expect(area(aapl) / (W * H)).toBeCloseTo(0.19, 6);
    expect(area(msft) / (W * H)).toBeCloseTo(0.2, 6);
    for (const r of rects) {
      expect(r.x).toBeGreaterThanOrEqual(-1e-9);
      expect(r.y).toBeGreaterThanOrEqual(-1e-9);
      expect(r.x + r.w).toBeLessThanOrEqual(W + 1e-9);
      expect(r.y + r.h).toBeLessThanOrEqual(H + 1e-9);
    }
    const overlap =
      Math.min(aapl.x + aapl.w, msft.x + msft.w) - Math.max(aapl.x, msft.x) > 1e-9 &&
      Math.min(aapl.y + aapl.h, msft.y + msft.h) - Math.max(aapl.y, msft.y) > 1e-9;
    expect(overlap).toBe(false);
    expect(area(aapl) + area(msft)).toBeLessThan(W * H);
  });

  it("TC-6.5 a single position yields one rect; total_value 0 yields none", () => {
    const one = layout([{ ticker: "AAPL", quantity: 10, current_price: 190 }], 10000, W, H);
    expect(one).toHaveLength(1);
    expect(area(one[0]) / (W * H)).toBeCloseTo(0.19, 6);
    expect(layout([{ ticker: "AAPL", quantity: 0, current_price: 190 }], 0, W, H)).toEqual([]);
  });

  it("skips positions without a price or quantity and stays proportional for many tiles", () => {
    const rects = layout(
      [
        { ticker: "A", quantity: 1, current_price: 1000 },
        { ticker: "B", quantity: 1, current_price: 2000 },
        { ticker: "C", quantity: 1, current_price: 3000 },
        { ticker: "D", quantity: 1, current_price: 100 },
        { ticker: "NOPRICE", quantity: 5 },
        { ticker: "ZERO", quantity: 0, current_price: 50 },
      ],
      10000,
      W,
      H,
    );
    expect(rects.map((r) => r.ticker).sort()).toEqual(["A", "B", "C", "D"]);
    for (const r of rects) expect(area(r) / (W * H)).toBeCloseTo(r.weight, 6);
  });
});
