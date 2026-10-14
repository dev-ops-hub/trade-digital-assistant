import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Heatmap from "../../heatmap/Heatmap";
import PnlChart from "../../pnlchart/PnlChart";
import TradeBar from "../../tradebar/TradeBar";
import { advance, flush, installFetch } from "../../watchlist/__tests__/helpers";
import { PortfolioDataProvider, usePortfolioData } from "../PortfolioDataProvider";
import PositionsTable from "../PositionsTable";
import { HISTORY_EMPTY, portfolioReply, pos, setupSprint6Env } from "./s6-helpers";

const adapter = vi.hoisted(() => ({ setSeries: vi.fn(), dispose: vi.fn() }));
vi.mock("../../chart/chartAdapter", () => ({
  createLineChart: () => ({ setSeries: adapter.setSeries, dispose: adapter.dispose }),
  CHART_LINE_COLOR: "#c9d1d9",
}));

setupSprint6Env();
afterEach(cleanup);

function Show() {
  const { data, tradeCount } = usePortfolioData();
  return (
    <div>
      <span data-testid="count">{tradeCount}</span>
      <span data-testid="price">{data ? String(data.positions[0]?.current_price) : "none"}</span>
      <span data-testid="data">{data === null ? "null" : "set"}</span>
    </div>
  );
}

type Reply = { status: number; body: unknown };
const one = (price: number): Reply => portfolioReply([pos("AAPL", 1, 100, price, 0)]);
const deferred = () => {
  let resolve!: (v: Reply) => void;
  const promise = new Promise<Reply>((r) => (resolve = r));
  return { promise, resolve };
};

describe("PortfolioDataProvider", () => {
  it("TC-6.11 fetches on mount and every 2000 ms", async () => {
    let n = 0;
    const mock = installFetch({ "GET /api/portfolio": () => one(100 + ++n) });
    render(
      <PortfolioDataProvider>
        <Show />
      </PortfolioDataProvider>,
    );
    await flush();
    expect(mock.count("GET /api/portfolio")).toBe(1);
    expect(screen.getByTestId("price")).toHaveTextContent("101");
    await advance(1999);
    expect(mock.count("GET /api/portfolio")).toBe(1);
    await advance(1);
    expect(mock.count("GET /api/portfolio")).toBe(2);
    expect(screen.getByTestId("price")).toHaveTextContent("102");
    await advance(1999);
    expect(mock.count("GET /api/portfolio")).toBe(2);
    await advance(1);
    expect(mock.count("GET /api/portfolio")).toBe(3);
  });

  it("TC-6.12 keeps the last good data through a rejection and a 500, polling continues", async () => {
    let n = 0;
    const mock = installFetch({
      "GET /api/portfolio": () => {
        n += 1;
        if (n === 1) return one(111);
        if (n === 2) return new Error("network");
        if (n === 3) return { status: 500, body: { error: "x" } };
        return one(444);
      },
    });
    render(
      <PortfolioDataProvider>
        <Show />
      </PortfolioDataProvider>,
    );
    await flush();
    expect(screen.getByTestId("price")).toHaveTextContent("111");
    await advance(2000);
    expect(screen.getByTestId("price")).toHaveTextContent("111");
    await advance(2000);
    expect(screen.getByTestId("price")).toHaveTextContent("111");
    await advance(2000);
    expect(mock.count("GET /api/portfolio")).toBe(4);
    expect(screen.getByTestId("price")).toHaveTextContent("444");
  });

  it("TC-6.12 data stays null before any success", async () => {
    installFetch({ "GET /api/portfolio": new Error("down") });
    render(
      <PortfolioDataProvider>
        <Show />
      </PortfolioDataProvider>,
    );
    await flush();
    expect(screen.getByTestId("data")).toHaveTextContent("null");
  });

  it("TC-6.13 the old data stays until the pending response resolves, then is replaced whole", async () => {
    const second = deferred();
    let n = 0;
    installFetch({
      "GET /api/portfolio": () => (++n === 1 ? one(100) : second.promise),
    });
    render(
      <PortfolioDataProvider>
        <Show />
      </PortfolioDataProvider>,
    );
    await flush();
    await advance(2000);
    expect(screen.getByTestId("price")).toHaveTextContent("100");
    second.resolve(one(200));
    await flush();
    expect(screen.getByTestId("price")).toHaveTextContent("200");
  });

  describe("TC-6.14 a poll answered after the post-trade refresh", () => {
    async function run(order: "issue" | "reversed") {
      const p1 = deferred();
      const r2 = deferred();
      let n = 0;
      const mock = installFetch({
        "GET /api/portfolio": () => {
          n += 1;
          if (n === 1) return one(100); // mount
          if (n === 2) return p1.promise; // poll P1, pre-trade
          return r2.promise; // R2, issued right after the 200
        },
        "GET /api/portfolio/history": HISTORY_EMPTY,
        "POST /api/portfolio/trade": { status: 200, body: {} },
      });
      render(
        <PortfolioDataProvider>
          <PositionsTable />
          <TradeBar />
          <Show />
        </PortfolioDataProvider>,
      );
      await flush();
      await advance(2000); // P1 issued, pending
      fireEvent.change(screen.getByTestId("tradebar-ticker"), { target: { value: "aapl" } });
      fireEvent.change(screen.getByTestId("tradebar-quantity"), { target: { value: "1" } });
      await act(async () => {
        fireEvent.click(screen.getByTestId("tradebar-buy"));
        await vi.advanceTimersByTimeAsync(0);
      });
      expect(mock.count("GET /api/portfolio")).toBe(3); // refresh issued right after the 200
      expect(screen.getByTestId("count")).toHaveTextContent("1");
      const shown = () => screen.getByTestId("price").textContent;
      if (order === "issue") {
        p1.resolve(one(150));
        await flush();
        expect(shown()).toBe("150");
        r2.resolve(one(200));
        await flush();
        expect(shown()).toBe("200");
      } else {
        r2.resolve(one(200));
        await flush();
        expect(shown()).toBe("200");
        p1.resolve(one(150));
        await flush();
        expect(shown()).toBe("200");
      }
    }
    it("A: in issue order both are applied, final state is the later one", () => run("issue"));
    it("B: reversed order discards the older response", () => run("reversed"));
  });

  it("TC-6.33 unmount clears timers, disposes the chart and logs no error", async () => {
    const errors = vi.spyOn(console, "error").mockImplementation(() => {});
    const late = deferred();
    let n = 0;
    const fetchMock = installFetch({
      "GET /api/portfolio": () => (++n === 1 ? one(100) : late.promise),
      "GET /api/portfolio/history": {
        status: 200,
        body: [{ total_value: 10000, recorded_at: "2026-10-09T11:59:30.000Z" }],
      },
    });
    const { unmount } = render(
      <PortfolioDataProvider>
        <PositionsTable />
        <Heatmap />
        <PnlChart />
        <TradeBar />
      </PortfolioDataProvider>,
    );
    await flush();
    await advance(2000); // portfolio poll pending
    expect(adapter.setSeries).toHaveBeenCalled();
    unmount();
    expect(adapter.dispose).toHaveBeenCalled();
    expect(vi.getTimerCount()).toBe(0);
    // React 19 no longer warns on a state update after unmount, so a console.error check alone
    // cannot fail: assert the observable effects instead (no further requests, no chart redraw).
    const callsAtUnmount = fetchMock.calls().length;
    const drawsAtUnmount = adapter.setSeries.mock.calls.length;
    late.resolve(one(300));
    await flush();
    await advance(10000);
    expect(fetchMock.calls().length).toBe(callsAtUnmount);
    expect(adapter.setSeries.mock.calls.length).toBe(drawsAtUnmount);
    expect(errors).not.toHaveBeenCalled();
  });
});
