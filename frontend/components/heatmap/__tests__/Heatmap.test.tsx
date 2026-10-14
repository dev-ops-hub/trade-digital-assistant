import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { flush, installFetch } from "../../watchlist/__tests__/helpers";
import { PortfolioDataProvider } from "../../positions/PortfolioDataProvider";
import { portfolioReply, pos, setupSprint6Env, type MockPos } from "../../positions/__tests__/s6-helpers";
import Heatmap from "../Heatmap";

setupSprint6Env();
afterEach(cleanup);

async function setup(positions: MockPos[], total = 10000) {
  installFetch({ "GET /api/portfolio": portfolioReply(positions, total) });
  render(
    <PortfolioDataProvider>
      <Heatmap />
    </PortfolioDataProvider>,
  );
  await flush();
}
const tile = (t: string) => screen.getByTestId(`heatmap-tile-${t}`);

describe("Heatmap", () => {
  it("TC-6.6 colours by P&L sign, labels tiles, sizes by weight", async () => {
    await setup([
      pos("AAPL", 10, 190, 190, 50),
      pos("MSFT", 5, 400, 400, -20),
      pos("NVDA", 1, 100, 100, 0),
    ]);
    expect(tile("AAPL")).toHaveAttribute("data-color", "green");
    expect(tile("AAPL")).toHaveAttribute("data-pnl-sign", "positive");
    expect(tile("MSFT")).toHaveAttribute("data-color", "red");
    expect(tile("MSFT")).toHaveAttribute("data-pnl-sign", "negative");
    expect(tile("NVDA")).toHaveAttribute("data-color", "neutral");
    expect(tile("NVDA")).toHaveAttribute("data-pnl-sign", "zero");
    for (const t of ["AAPL", "MSFT", "NVDA"]) expect(tile(t)).toHaveTextContent(t);
    expect(tile("AAPL")).toHaveAttribute("data-weight", "0.190000");
    expect(tile("MSFT")).toHaveAttribute("data-weight", "0.200000");
    const area = (t: string) => Number(tile(t).getAttribute("data-area"));
    expect(area("MSFT") / area("AAPL")).toBeCloseTo(2000 / 1900, 6);
    for (const t of ["AAPL", "MSFT", "NVDA"]) {
      expect(area(t) / 120000).toBeCloseTo(Number(tile(t).getAttribute("data-weight")), 6);
    }
  });

  it("TC-6.6 the sign is also printed on the tile, not only colour", async () => {
    await setup([pos("AAPL", 10, 190, 190, 50), pos("MSFT", 5, 400, 400, -20)]);
    expect(tile("AAPL")).toHaveTextContent("+$50.00");
    expect(tile("MSFT")).toHaveTextContent("-$20.00");
  });

  it("TC-6.7 empty portfolio shows the empty state", async () => {
    await setup([]);
    expect(screen.getByTestId("heatmap-empty")).toBeInTheDocument();
    expect(screen.queryAllByTestId(/^heatmap-tile-/)).toHaveLength(0);
  });

  it("TC-6.7 total_value 0 with a zero-quantity position skips every tile without NaN", async () => {
    await setup([pos("AAPL", 0, 190, 190, 0)], 0);
    expect(screen.getByTestId("heatmap-empty")).toBeInTheDocument();
    expect(screen.queryAllByTestId(/^heatmap-tile-/)).toHaveLength(0);
    expect(document.body.textContent).not.toMatch(/NaN|Infinity|undefined/);
  });

  it("TC-6.7 before any successful response the empty state shows", async () => {
    installFetch({ "GET /api/portfolio": new Error("down") });
    render(
      <PortfolioDataProvider>
        <Heatmap />
      </PortfolioDataProvider>,
    );
    await flush();
    expect(screen.getByTestId("heatmap-empty")).toBeInTheDocument();
  });

  it("TC-6.37 a 1% position and a 1,000,000-share position are both drawn proportionally", async () => {
    await setup([pos("TINY", 1, 100, 100, 1), pos("BIG", 1000000, 0.004, 0.004, 0)], 10000);
    expect(tile("TINY")).toHaveAttribute("data-weight", "0.010000");
    expect(tile("BIG")).toHaveAttribute("data-weight", "0.400000");
    expect(Number(tile("TINY").getAttribute("data-area")) / 120000).toBeCloseTo(0.01, 6);
    expect(Number(tile("BIG").getAttribute("data-area")) / 120000).toBeCloseTo(0.4, 6);
  });

  it("TC-6.51 a position without a price gets no tile and no NaN is shown", async () => {
    await setup([{ ticker: "AAPL", quantity: 10, avg_cost: 190 }, pos("MSFT", 5, 400, 400, 20)]);
    expect(screen.queryByTestId("heatmap-tile-AAPL")).toBeNull();
    expect(tile("MSFT")).toHaveAttribute("data-weight", "0.200000");
    expect(document.body.textContent).not.toMatch(/NaN|Infinity|undefined/);
  });
});

// keep vi referenced for hoisting-free usage
void vi;
