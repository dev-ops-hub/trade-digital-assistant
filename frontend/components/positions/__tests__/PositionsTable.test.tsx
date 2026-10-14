import { cleanup, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import Heatmap from "../../heatmap/Heatmap";
import { advance, flush, installFetch } from "../../watchlist/__tests__/helpers";
import { PortfolioDataProvider } from "../PortfolioDataProvider";
import PositionsTable from "../PositionsTable";
import { portfolioReply, pos, setupSprint6Env, type MockPos } from "./s6-helpers";

setupSprint6Env();
afterEach(cleanup);

async function setup(positions: MockPos[], total = 10000) {
  const mock = installFetch({ "GET /api/portfolio": portfolioReply(positions, total) });
  render(
    <PortfolioDataProvider>
      <PositionsTable />
    </PortfolioDataProvider>,
  );
  await flush();
  return mock;
}
const cell = (kind: string, t: string) => screen.getByTestId(`positions-${kind}-${t}`);

describe("PositionsTable", () => {
  it("TC-6.8 shows the six values for a position", async () => {
    await setup([pos("AAPL", 10, 190, 200, 100)]);
    expect(within(screen.getByTestId("positions-row-AAPL")).getByText("AAPL")).toBeInTheDocument();
    expect(cell("qty", "AAPL")).toHaveTextContent(/^10$/);
    expect(cell("avgcost", "AAPL")).toHaveTextContent("$190.00");
    expect(cell("price", "AAPL")).toHaveTextContent("$200.00");
    expect(cell("pnl", "AAPL")).toHaveTextContent("$100.00");
    expect(cell("pct", "AAPL")).toHaveTextContent("+5.26%");
  });

  it("TC-6.9 shows the backend P&L unchanged, never recomputed", async () => {
    await setup([pos("AAPL", 10, 190, 200, 123.45), pos("MSFT", 1, 100, 87.5, -12.5)]);
    expect(cell("pnl", "AAPL")).toHaveTextContent("$123.45");
    expect(cell("pnl", "MSFT")).toHaveTextContent("-$12.50");
    expect(cell("pnl", "AAPL")).not.toHaveTextContent("$100.00");
  });

  it("TC-6.10 a position missing from the next response loses its row and tile", async () => {
    let call = 0;
    installFetch({
      "GET /api/portfolio": () =>
        ++call === 1
          ? portfolioReply([pos("AAPL", 10, 190, 190, 0), pos("MSFT", 5, 400, 400, 0)])
          : portfolioReply([pos("AAPL", 10, 190, 190, 0)]),
    });
    render(
      <PortfolioDataProvider>
        <PositionsTable />
        <Heatmap />
      </PortfolioDataProvider>,
    );
    await flush();
    expect(screen.getByTestId("positions-row-MSFT")).toBeInTheDocument();
    expect(screen.getByTestId("heatmap-tile-MSFT")).toBeInTheDocument();
    await advance(2000);
    expect(screen.queryByTestId("positions-row-MSFT")).toBeNull();
    expect(screen.queryByTestId("heatmap-tile-MSFT")).toBeNull();
    expect(screen.getByTestId("positions-row-AAPL")).toBeInTheDocument();
    expect(screen.getAllByTestId(/^positions-row-/)).toHaveLength(1);
  });

  it("TC-6.12 before any success the empty state shows", async () => {
    installFetch({ "GET /api/portfolio": new Error("down") });
    render(
      <PortfolioDataProvider>
        <PositionsTable />
      </PortfolioDataProvider>,
    );
    await flush();
    expect(screen.getByTestId("positions-empty")).toBeInTheDocument();
  });

  it("TC-6.51 a position without a price shows dashes and no NaN", async () => {
    await setup([{ ticker: "AAPL", quantity: 10, avg_cost: 190 }, pos("MSFT", 5, 400, 410, 50)]);
    expect(cell("qty", "AAPL")).toHaveTextContent(/^10$/);
    expect(cell("avgcost", "AAPL")).toHaveTextContent("$190.00");
    for (const k of ["price", "pnl", "pct"]) expect(cell(k, "AAPL")).toHaveTextContent(/^—$/);
    expect(cell("price", "MSFT")).toHaveTextContent("$410.00");
    expect(document.body.textContent).not.toMatch(/NaN|undefined|Infinity/);
  });

  it("TC-6.53 has the six headers and sits inside an overflow-x-auto wrapper", async () => {
    await setup([pos("AAPL", 10, 190, 200, 100)]);
    const heads = screen.getAllByRole("columnheader").map((h) => h.textContent);
    expect(heads).toEqual(["Ticker", "Qty", "Avg cost", "Price", "Unrealized P&L", "% change"]);
    expect(screen.getByRole("table").closest(".overflow-x-auto")).not.toBeNull();
  });

  it("EC-6.9/6.10 large quantity is thousands-separated and a tiny loss reads $0.00", async () => {
    await setup([pos("AAPL", 1000000, 1, 1, -0.004)]);
    expect(cell("qty", "AAPL")).toHaveTextContent("1,000,000");
    expect(cell("pnl", "AAPL")).toHaveTextContent(/^\$0\.00$/);
    expect(cell("pct", "AAPL")).toHaveTextContent("+0.00%");
  });
});
