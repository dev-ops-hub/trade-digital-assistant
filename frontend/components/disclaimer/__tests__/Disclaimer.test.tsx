import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { useState } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import MainChart from "../../chart/MainChart";
import { SelectedTickerProvider, useSelectedTicker } from "../../chart/SelectedTickerProvider";
import { PortfolioDataProvider } from "../../positions/PortfolioDataProvider";
import { HISTORY_EMPTY, portfolioReply, pos } from "../../positions/__tests__/s6-helpers";
import TradeBar from "../../tradebar/TradeBar";
import { flush, installFetch } from "../../watchlist/__tests__/helpers";
import Disclaimer, { DISCLAIMER_TEXT } from "../Disclaimer";

vi.mock("../../chart/chartAdapter", () => ({
  createLineChart: () => ({ setSeries: vi.fn(), dispose: vi.fn() }),
  CHART_LINE_COLOR: "#c9d1d9",
}));
vi.mock("../../watchlist/PriceStreamProvider", () => ({
  usePriceStream: () => ({
    status: "connected",
    quotes: [],
    latest: {},
    history: { AAPL: [190, 191] },
    baseline: {},
    flash: {},
  }),
}));

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("Disclaimer", () => {
  it("TC-6.24 shows DISCLAIMER_TEXT, reads no storage, makes no request, has no control or dialog", () => {
    const fetchSpy = vi.fn();
    vi.stubGlobal("fetch", fetchSpy);
    const getItem = vi.spyOn(Storage.prototype, "getItem");
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    const { container } = render(<Disclaimer />);
    const el = screen.getByTestId("disclaimer");
    expect(el).toHaveTextContent(DISCLAIMER_TEXT);
    expect(el.textContent).toBe(DISCLAIMER_TEXT);
    expect(DISCLAIMER_TEXT).toBe(
      "Simulated trading: all money, prices, and trades are simulated. This is not financial advice.",
    );
    expect(fetchSpy).not.toHaveBeenCalled();
    expect(getItem).not.toHaveBeenCalled();
    expect(setItem).not.toHaveBeenCalled();
    expect(container.querySelector("button, [role='button'], a, input")).toBeNull();
    expect(container.querySelector("[role='dialog'], [aria-modal], dialog")).toBeNull();
  });

  it("TC-6.25 stays present beside the trade bar and chart through trades, selections and a re-render", async () => {
    vi.useFakeTimers();
    installFetch({
      "GET /api/portfolio": portfolioReply([pos("AAPL", 10, 190, 190, 0)]),
      "GET /api/portfolio/history": HISTORY_EMPTY,
      "POST /api/portfolio/trade": { status: 200, body: {} },
    });
    function Picker() {
      const { select } = useSelectedTicker();
      return (
        <button type="button" data-testid="pick" onClick={() => select("AAPL")}>
          pick
        </button>
      );
    }
    function App() {
      const [n, setN] = useState(0);
      return (
        <SelectedTickerProvider>
          <PortfolioDataProvider>
            <button type="button" data-testid="rerender" onClick={() => setN(n + 1)}>
              {n}
            </button>
            <Picker />
            <MainChart />
            <TradeBar />
            <Disclaimer />
          </PortfolioDataProvider>
        </SelectedTickerProvider>
      );
    }
    const { container } = render(<App />);
    await flush();
    expect(screen.getByTestId("disclaimer")).toBeInTheDocument();
    fireEvent.click(screen.getByTestId("pick"));
    fireEvent.change(screen.getByTestId("tradebar-ticker"), { target: { value: "aapl" } });
    fireEvent.change(screen.getByTestId("tradebar-quantity"), { target: { value: "1" } });
    fireEvent.click(screen.getByTestId("tradebar-buy"));
    await flush();
    fireEvent.click(screen.getByTestId("tradebar-sell"));
    await flush();
    fireEvent.click(screen.getByTestId("rerender"));
    const el = screen.getByTestId("disclaimer");
    expect(el).toHaveTextContent(DISCLAIMER_TEXT);
    expect(el.querySelector("button, [role='button']")).toBeNull();
    expect(container.querySelector("[role='dialog'], [aria-modal]")).toBeNull();
  });
});
