import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { DISCLAIMER_TEXT } from "../Disclaimer";
import { renderPage, setupPageEnv } from "./page-env";

vi.mock("../../chart/chartAdapter", () => ({
  createLineChart: () => ({ setSeries: vi.fn(), dispose: vi.fn() }),
  CHART_LINE_COLOR: "#c9d1d9",
}));

setupPageEnv();

const tokens = (el: HTMLElement) => new Set(el.className.split(/\s+/).filter(Boolean));
const follows = (a: Element, b: Element) =>
  Boolean(a.compareDocumentPosition(b) & Node.DOCUMENT_POSITION_FOLLOWING);

describe("shell", () => {
  it("TC-6.46 12-column grid with the specified cells, order and placement", async () => {
    await renderPage();
    const shell = screen.getByTestId("shell");
    const header = screen.getByTestId("shell-header");
    const watch = screen.getByTestId("shell-watchlist");
    const main = screen.getByTestId("shell-main");
    const footer = screen.getByTestId("shell-footer");

    for (const t of ["grid", "grid-cols-12"]) expect(tokens(shell).has(t), t).toBe(true);
    for (const t of ["col-span-12"]) {
      expect(tokens(header).has(t)).toBe(true);
      expect(tokens(footer).has(t)).toBe(true);
      expect(tokens(watch).has(t)).toBe(true);
      expect(tokens(main).has(t)).toBe(true);
    }
    expect(tokens(watch).has("lg:col-span-4")).toBe(true);
    expect(tokens(main).has("lg:col-span-8")).toBe(true);

    expect(follows(header, watch)).toBe(true);
    expect(follows(watch, main)).toBe(true);
    expect(follows(main, footer)).toBe(true);

    expect(footer).toContainElement(screen.getByTestId("disclaimer"));
    expect(header).toContainElement(screen.getByTestId("header-total-value"));
    expect(watch).toContainElement(screen.getByTestId("watchlist-row-AAPL"));

    const order = [
      screen.getByTestId("main-chart-empty"),
      screen.getByTestId("heatmap-empty"),
      screen.getByTestId("pnl-chart-empty"),
      screen.getByTestId("positions-empty"),
      screen.getByTestId("tradebar-ticker"),
    ];
    for (const el of order) expect(main).toContainElement(el);
    for (let i = 0; i < order.length - 1; i++) expect(follows(order[i], order[i + 1])).toBe(true);

    expect(screen.queryByTestId(/chat/i)).toBeNull();
    expect(shell.querySelector("[data-testid*='chat' i]")).toBeNull();
  });

  it("TC-6.54 reserves pb-14 and pins the disclaimer outside the main stage", async () => {
    await renderPage();
    const shell = screen.getByTestId("shell");
    const dis = screen.getByTestId("disclaimer");
    expect(tokens(shell).has("pb-14")).toBe(true);
    for (const t of ["fixed", "bottom-0", "inset-x-0"]) expect(tokens(dis).has(t), t).toBe(true);
    expect(screen.getByTestId("shell-main")).not.toContainElement(dis);
    expect(dis).toHaveTextContent(DISCLAIMER_TEXT);

    // nothing after the trade bar, up to the end of the shell, uses a negative margin
    const trade = screen.getByTestId("tradebar-ticker");
    const after = Array.from(shell.querySelectorAll<HTMLElement>("*")).filter(
      (el) => typeof el.className === "string" && (el.contains(trade) || follows(trade, el)),
    );
    for (const el of after) {
      for (const t of el.className.split(/\s+/)) expect(t, t).not.toMatch(/(^|:)-m[trblxy]?-/);
    }
  });
});
