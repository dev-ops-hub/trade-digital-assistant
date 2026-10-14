import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { useEffect } from "react";
import { afterEach, describe, expect, it, vi } from "vitest";
import Disclaimer from "../../disclaimer/Disclaimer";
import Heatmap from "../../heatmap/Heatmap";
import MainChart from "../../chart/MainChart";
import { SelectedTickerProvider, useSelectedTicker } from "../../chart/SelectedTickerProvider";
import PnlChart from "../../pnlchart/PnlChart";
import { PortfolioDataProvider, usePortfolioData } from "../../positions/PortfolioDataProvider";
import PositionsTable from "../../positions/PositionsTable";
import { HISTORY_EMPTY, portfolioReply, pos, setupSprint6Env } from "../../positions/__tests__/s6-helpers";
import { advance, flush, installFetch, type Handler } from "../../watchlist/__tests__/helpers";
import TradeBar from "../TradeBar";
import { TRADE_GENERIC_FAILURE } from "../useTrade";

const adapter = vi.hoisted(() => ({ setSeries: vi.fn(), dispose: vi.fn() }));
vi.mock("../../chart/chartAdapter", () => ({
  createLineChart: () => ({ setSeries: adapter.setSeries, dispose: adapter.dispose }),
  CHART_LINE_COLOR: "#c9d1d9",
}));
vi.mock("../../watchlist/PriceStreamProvider", () => ({
  usePriceStream: () => ({
    status: "connected",
    quotes: [],
    latest: {},
    history: { AAPL: [190] },
    baseline: {},
    flash: {},
  }),
}));

setupSprint6Env();
afterEach(cleanup);

const TRADE = "POST /api/portfolio/trade";
const PORT = "GET /api/portfolio";
const HIST = "GET /api/portfolio/history";

function Count() {
  return <span data-testid="count">{usePortfolioData().tradeCount}</span>;
}

async function setup(trade: Handler, extra: Record<string, Handler> = {}, withPanels = false) {
  const mock = installFetch({
    [PORT]: portfolioReply([pos("AAPL", 10, 190, 190, 0)]),
    [HIST]: HISTORY_EMPTY,
    [TRADE]: trade,
    ...extra,
  });
  render(
    <PortfolioDataProvider>
      <Count />
      <TradeBar />
      {withPanels && (
        <>
          <PositionsTable />
          <Heatmap />
          <PnlChart />
        </>
      )}
    </PortfolioDataProvider>,
  );
  await flush();
  return mock;
}

const type = (t: string, q: string) => {
  fireEvent.change(screen.getByTestId("tradebar-ticker"), { target: { value: t } });
  fireEvent.change(screen.getByTestId("tradebar-quantity"), { target: { value: q } });
};
async function press(id: "buy" | "sell") {
  await act(async () => {
    fireEvent.click(screen.getByTestId(`tradebar-${id}`));
    await vi.advanceTimersByTimeAsync(0);
  });
}
const posts = (mock: { fn: ReturnType<typeof vi.fn> }) =>
  mock.fn.mock.calls.filter((c) => (c[1] as { method?: string } | undefined)?.method === "POST");
const bodyOf = (mock: { fn: ReturnType<typeof vi.fn> }, i: number) =>
  (posts(mock)[i][1] as { body: string }).body;

describe("TradeBar", () => {
  it("TC-6.15 has the controls, no dialog, and posts the transformed order for Buy and Sell", async () => {
    const mock = await setup({ status: 200, body: {} });
    expect(screen.getByTestId("tradebar-ticker")).toBeInTheDocument();
    expect(screen.getByTestId("tradebar-quantity")).toBeInTheDocument();
    expect(screen.getByTestId("tradebar-buy")).toHaveTextContent("Buy");
    expect(screen.getByTestId("tradebar-sell")).toHaveTextContent("Sell");
    type(" aapl ", "10");
    await press("buy");
    type("aapl", "10");
    await press("sell");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(posts(mock)).toHaveLength(2);
    expect(bodyOf(mock, 0)).toBe('{"ticker":"AAPL","quantity":10,"side":"buy"}');
    expect(bodyOf(mock, 1)).toBe('{"ticker":"AAPL","quantity":10,"side":"sell"}');
  });

  it("TC-6.16 a 400 shows the backend text verbatim and changes nothing else", async () => {
    const mock = await setup({ status: 400, body: { error: "E-1 text" } }, {}, true);
    const snap = () => [
      screen.getByTestId("positions-table").innerHTML,
      screen.getByTestId("heatmap").innerHTML,
      screen.getByTestId("pnl-chart-empty").outerHTML,
    ];
    const before = snap();
    const portfolioCalls = mock.count(PORT);
    const histCalls = mock.count(HIST);
    type("AAPL", "5");
    await press("buy");
    expect(screen.getByTestId("tradebar-error")).toHaveTextContent(/^E-1 text$/);
    expect(mock.count(PORT)).toBe(portfolioCalls);
    expect(mock.count(HIST)).toBe(histCalls);
    expect(screen.getByTestId("tradebar-quantity")).toHaveValue(5);
    expect(screen.getByTestId("count")).toHaveTextContent("0");
    expect(snap()).toEqual(before);
    expect(screen.getByTestId("positions-row-AAPL")).toBeInTheDocument();
    expect(screen.getByTestId("heatmap-tile-AAPL")).toBeInTheDocument();
  });

  it("TC-6.17 consecutive 400 texts are shown verbatim and replace each other", async () => {
    let n = 0;
    await setup(() => ({ status: 400, body: { error: ++n === 1 ? "S-1" : "U-1" } }));
    type("AAPL", "99");
    await press("sell");
    expect(screen.getByTestId("tradebar-error")).toHaveTextContent(/^S-1$/);
    type("ZZZZ", "1");
    await press("buy");
    expect(screen.getByTestId("tradebar-error")).toHaveTextContent(/^U-1$/);
  });

  it("TC-6.18 double presses in one tick send one request; buttons disabled while pending", async () => {
    let release!: (r: { status: number; body: unknown }) => void;
    const pending = new Promise<{ status: number; body: unknown }>((r) => (release = r));
    const mock = await setup(pending as never);
    type("AAPL", "1");
    await act(async () => {
      fireEvent.click(screen.getByTestId("tradebar-buy"));
      fireEvent.click(screen.getByTestId("tradebar-buy"));
      fireEvent.click(screen.getByTestId("tradebar-sell"));
      await vi.advanceTimersByTimeAsync(0);
    });
    expect(posts(mock)).toHaveLength(1);
    expect(screen.getByTestId("tradebar-buy")).toBeDisabled();
    expect(screen.getByTestId("tradebar-sell")).toBeDisabled();
    release({ status: 200, body: {} });
    await flush();
    expect(screen.getByTestId("tradebar-buy")).toBeEnabled();
    expect(screen.getByTestId("tradebar-sell")).toBeEnabled();
  });

  it("TC-6.18 buttons are enabled again after a failure", async () => {
    await setup({ status: 400, body: { error: "no" } });
    type("AAPL", "1");
    await press("buy");
    expect(screen.getByTestId("tradebar-buy")).toBeEnabled();
    expect(screen.getByTestId("tradebar-sell")).toBeEnabled();
  });

  it("TC-6.19 a 200 clears messages and quantity, keeps ticker, refreshes portfolio and history", async () => {
    let n = 0;
    const mock = await setup(() => (++n === 1 ? { status: 400, body: { error: "E" } } : { status: 200, body: {} }), {}, true);
    type("AAPL", "5");
    await press("buy");
    expect(screen.getByTestId("tradebar-error")).toBeInTheDocument();
    const p = mock.count(PORT);
    const h = mock.count(HIST);
    await press("buy");
    await flush();
    expect(screen.queryByTestId("tradebar-error")).toBeNull();
    expect(screen.queryByTestId("tradebar-notice")).toBeNull();
    expect(screen.getByTestId("tradebar-quantity")).toHaveValue(null);
    expect(screen.getByTestId("tradebar-ticker")).toHaveValue("AAPL");
    expect(mock.count(PORT)).toBe(p + 1);
    expect(mock.count(HIST)).toBe(h + 1);
    expect(screen.getByTestId("count")).toHaveTextContent("1");
  });

  it("TC-6.19 a 400 or a network error leaves tradeCount at 0 and refetches nothing", async () => {
    let n = 0;
    const mock = await setup(() => (++n === 1 ? { status: 400, body: { error: "E" } } : new Error("net")), {}, true);
    const p = mock.count(PORT);
    const h = mock.count(HIST);
    type("AAPL", "1");
    await press("buy");
    await press("buy");
    expect(screen.getByTestId("count")).toHaveTextContent("0");
    expect(mock.count(PORT)).toBe(p);
    expect(mock.count(HIST)).toBe(h);
  });

  it("TC-6.20 failures without backend text show the generic notice", async () => {
    const cases: Handler[] = [
      new Error("net"),
      { status: 500, body: { error: "Internal error: trade was not applied" } },
      { status: 400, body: { message: "no error key" } },
      { status: 500, body: "<html>not json</html>" },
      { status: 404, body: { error: "gone" } },
    ];
    for (const c of cases) {
      const mock = await setup(c);
      type("AAPL", "1");
      await press("buy");
      expect(screen.getByTestId("tradebar-notice")).toHaveTextContent(TRADE_GENERIC_FAILURE);
      expect(screen.queryByTestId("tradebar-error")).toBeNull();
      expect(screen.getByTestId("tradebar-buy")).toBeEnabled();
      expect(screen.getByTestId("count")).toHaveTextContent("0");
      expect(posts(mock)).toHaveLength(1);
      cleanup();
      vi.unstubAllGlobals();
    }
  });

  it("TC-6.20 a 200 with an unparseable body is a success", async () => {
    const mock = await setup({ status: 200, body: "not json" });
    const p = mock.count(PORT);
    type("AAPL", "3");
    await press("buy");
    await flush();
    expect(screen.queryByTestId("tradebar-notice")).toBeNull();
    expect(screen.queryByTestId("tradebar-error")).toBeNull();
    expect(screen.getByTestId("tradebar-quantity")).toHaveValue(null);
    expect(screen.getByTestId("count")).toHaveTextContent("1");
    expect(mock.count(PORT)).toBe(p + 1);
  });

  it("TC-6.20 only the latest outcome is visible, and a new submit clears both", async () => {
    const seq: Handler[] = [{ status: 400, body: { error: "E-2" } }, new Error("net"), { status: 400, body: { error: "E-3" } }];
    let i = 0;
    await setup(() => seq[i++] as never);
    type("AAPL", "1");
    await press("buy");
    expect(screen.getByTestId("tradebar-error")).toHaveTextContent("E-2");
    expect(screen.queryByTestId("tradebar-notice")).toBeNull();
    await press("buy");
    expect(screen.getByTestId("tradebar-notice")).toBeInTheDocument();
    expect(screen.queryByTestId("tradebar-error")).toBeNull();
    await press("buy");
    expect(screen.getByTestId("tradebar-error")).toHaveTextContent("E-3");
    expect(screen.queryByTestId("tradebar-notice")).toBeNull();
  });

  it("TC-6.20 a new submit clears the previous message before its result", async () => {
    let n = 0;
    let release!: (r: { status: number; body: unknown }) => void;
    const pending = new Promise<{ status: number; body: unknown }>((r) => (release = r));
    await setup(() => (++n === 1 ? { status: 400, body: { error: "E-2" } } : (pending as never)));
    type("AAPL", "1");
    await press("buy");
    expect(screen.getByTestId("tradebar-error")).toBeInTheDocument();
    await press("buy");
    expect(screen.queryByTestId("tradebar-error")).toBeNull();
    expect(screen.queryByTestId("tradebar-notice")).toBeNull();
    release({ status: 200, body: {} });
    await flush();
  });

  it("TC-6.21 empty, blank, zero, negative and fractional inputs are sent as typed", async () => {
    const mock = await setup(() => ({ status: 400, body: { error: "backend says no" } }));
    const qty = screen.getByTestId("tradebar-quantity");
    expect(qty).toHaveAttribute("type", "number");
    expect(qty).toHaveAttribute("inputmode", "decimal");
    expect(qty).toHaveAttribute("step", "any");
    const inputs: Array<[string, string]> = [
      ["", "5"],
      ["AAPL", ""],
      ["   ", "5"],
      ["AAPL", "0"],
      ["AAPL", "-3"],
      ["AAPL", "0.5"],
    ];
    for (const [t, q] of inputs) {
      type(t, q);
      await press("buy");
      expect(screen.getByTestId("tradebar-error")).toHaveTextContent(/^backend says no$/);
    }
    expect(posts(mock)).toHaveLength(6);
    const bodies = [0, 1, 2, 3, 4, 5].map((i) => JSON.parse(bodyOf(mock, i)));
    expect(bodies).toEqual([
      { ticker: "", quantity: 5, side: "buy" },
      { ticker: "AAPL", quantity: 0, side: "buy" },
      { ticker: "", quantity: 5, side: "buy" },
      { ticker: "AAPL", quantity: 0, side: "buy" },
      { ticker: "AAPL", quantity: -3, side: "buy" },
      { ticker: "AAPL", quantity: 0.5, side: "buy" },
    ]);
  });

  it("TC-6.22 the whole page set only ever calls the three portfolio endpoints and stores nothing", async () => {
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    const cookie = vi.spyOn(document, "cookie", "set");
    const open = vi.fn();
    vi.stubGlobal("indexedDB", { open });
    const probe: { select: (t: string) => void } = { select: () => {} };
    function Probe() {
      const { select } = useSelectedTicker();
      useEffect(() => {
        probe.select = select;
      });
      return null;
    }
    const outcomes: Handler[] = [
      { status: 200, body: {} },
      { status: 400, body: { error: "E" } },
      new Error("net"),
      { status: 500, body: {} },
    ];
    let i = 0;
    const mock = installFetch({
      [PORT]: portfolioReply([pos("AAPL", 10, 190, 190, 0)]),
      [HIST]: HISTORY_EMPTY,
      [TRADE]: () => outcomes[i++ % outcomes.length] as never,
    });
    render(
      <SelectedTickerProvider>
        <PortfolioDataProvider>
          <Probe />
          <MainChart />
          <Heatmap />
          <PositionsTable />
          <PnlChart />
          <TradeBar />
          <Disclaimer />
        </PortfolioDataProvider>
      </SelectedTickerProvider>,
    );
    await flush();
    act(() => probe.select("AAPL"));
    type("AAPL", "1");
    for (let k = 0; k < 4; k++) await press(k % 2 === 0 ? "buy" : "sell");
    await advance(31000);
    const allowed = [PORT, HIST, TRADE];
    const keys = mock.calls().map((c) => `${c.method} ${c.url}`);
    for (const k of keys) {
      expect(allowed).toContain(k);
      expect(k).not.toMatch(/watchlist|chat|stream/);
    }
    expect(setItem).not.toHaveBeenCalled();
    expect(cookie).not.toHaveBeenCalled();
    expect(open).not.toHaveBeenCalled();
  });

  it("TC-6.52 the 400 error and the generic notice are role=alert", async () => {
    await setup({ status: 400, body: { error: "E" } });
    type("AAPL", "1");
    await press("buy");
    expect(screen.getByTestId("tradebar-error")).toHaveAttribute("role", "alert");
    cleanup();
    vi.unstubAllGlobals();
    await setup(new Error("net"));
    type("AAPL", "1");
    await press("buy");
    expect(screen.getByTestId("tradebar-notice")).toHaveAttribute("role", "alert");
  });
});
