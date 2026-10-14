import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { flush } from "../../watchlist/__tests__/helpers";
import { DISCLAIMER_TEXT } from "../Disclaimer";
import { portfolioReply, pos, renderPage, setupPageEnv } from "./page-env";

vi.mock("../../chart/chartAdapter", () => ({
  createLineChart: () => ({ setSeries: vi.fn(), dispose: vi.fn() }),
  CHART_LINE_COLOR: "#c9d1d9",
}));

setupPageEnv();

describe("page wiring", () => {
  it("TC-6.40 the page renders every region inside the providers, header and watchlist included", async () => {
    await renderPage();
    expect(screen.getByTestId("header-total-value")).toBeInTheDocument();
    expect(screen.getByTestId("watchlist-row-AAPL")).toBeInTheDocument();
    expect(screen.getByTestId("main-chart-empty")).toBeInTheDocument();
    expect(screen.getByTestId("heatmap-empty")).toBeInTheDocument();
    expect(screen.getByTestId("positions-empty")).toBeInTheDocument();
    expect(screen.getByTestId("tradebar-ticker")).toBeInTheDocument();
    expect(screen.getByTestId("tradebar-buy")).toBeInTheDocument();
    expect(screen.getByTestId("pnl-chart-empty")).toBeInTheDocument();
    expect(screen.getByTestId("disclaimer")).toHaveTextContent(DISCLAIMER_TEXT);
  });

  it("TC-6.40 clicking a watchlist row selects it on the main chart", async () => {
    await renderPage();
    fireEvent.click(screen.getByTestId("watchlist-row-MSFT"));
    expect(screen.getByTestId("main-chart")).toHaveAttribute("data-ticker", "MSFT");
  });

  it("TC-6.40 a trade 200 refreshes the table without a reload", async () => {
    let traded = false;
    const mock = await renderPage({
      "GET /api/portfolio": () =>
        traded ? portfolioReply([pos("AAPL", 10, 190, 190, 0)]) : portfolioReply([]),
      "POST /api/portfolio/trade": () => {
        traded = true;
        return { status: 200, body: {} };
      },
    });
    expect(screen.queryByTestId("positions-row-AAPL")).toBeNull();
    fireEvent.change(screen.getByTestId("tradebar-ticker"), { target: { value: "aapl" } });
    fireEvent.change(screen.getByTestId("tradebar-quantity"), { target: { value: "10" } });
    fireEvent.click(screen.getByTestId("tradebar-buy"));
    await flush();
    expect(mock.count("POST /api/portfolio/trade")).toBe(1);
    expect(screen.getByTestId("positions-row-AAPL")).toBeInTheDocument();
  });
});
