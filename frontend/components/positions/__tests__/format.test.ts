import { describe, expect, it } from "vitest";
import { formatChangePct, formatMoney, formatQuantity, formatSignedMoney } from "../format";

describe("positions format", () => {
  it("TC-6.32 money, quantity and change formats", () => {
    expect(formatMoney(1234.5)).toBe("$1,234.50");
    expect(formatMoney(-12.5)).toBe("-$12.50");
    expect(formatMoney(-0.004)).toBe("$0.00");
    expect(formatMoney(0)).toBe("$0.00");
    expect(formatQuantity(1000000)).toBe("1,000,000");
    expect(formatQuantity(0.5)).toBe("0.5");
    expect(formatQuantity(10)).toBe("10");
    expect(formatQuantity(1.23456)).toBe("1.2346");
    expect(formatChangePct(200, 190)).toBe("+5.26%");
    expect(formatChangePct(99.9996, 100)).toBe("+0.00%");
    expect(formatChangePct(5, 0)).toBe("—");
  });

  it("signs gains on tiles and never prints -$0.00", () => {
    expect(formatSignedMoney(412.1)).toBe("+$412.10");
    expect(formatSignedMoney(-18.4)).toBe("-$18.40");
    expect(formatSignedMoney(-0.001)).toBe("$0.00");
  });
});
