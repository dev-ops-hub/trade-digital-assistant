import { readFileSync } from "node:fs";
import { join } from "node:path";
import { createElement } from "react";
import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import Disclaimer from "../Disclaimer";

const src = readFileSync(join(__dirname, "..", "Disclaimer.tsx"), "utf8");

describe("disclaimer pinned strip classes", () => {
  it("TC-6.26 is a footer carrying fixed bottom-0 inset-x-0 z-10 and nothing that hides or unpins it", () => {
    const { getByTestId } = render(createElement(Disclaimer));
    const el = getByTestId("disclaimer");
    expect(el.tagName).toBe("FOOTER");
    const tokens = new Set(el.className.split(/\s+/));
    for (const t of ["fixed", "bottom-0", "inset-x-0", "z-10"]) expect(tokens.has(t), t).toBe(true);

    const all = [el, ...Array.from(el.querySelectorAll("*"))];
    const classText = all.map((n) => n.className).join(" ");
    for (const t of classText.split(/\s+/)) {
      expect(t, t).not.toMatch(
        /^(absolute|sticky|top-.*|z-(2\d|[3-9]\d|\d{3,})|pointer-events-none|hidden|sr-only|opacity-0|invisible|modal.*|toast.*|backdrop.*)$/,
      );
    }
    for (const n of all) {
      const style = n.getAttribute("style") ?? "";
      expect(style).not.toMatch(/position|z-index|pointer-events/i);
      expect(n.getAttribute("role")).not.toBe("dialog");
      expect(n.hasAttribute("aria-modal")).toBe(false);
    }
    expect(src).not.toMatch(/\b(modal|toast|backdrop)\b/);
    expect(src).not.toMatch(/role=["']dialog["']|aria-modal/);
    expect(src).not.toMatch(/style=\{/);
  });
});
