import { act, cleanup, render, screen } from "@testing-library/react";
import { useEffect } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PortfolioDataProvider, usePortfolioData } from "../../positions/PortfolioDataProvider";
import { portfolioReply, setupSprint6Env } from "../../positions/__tests__/s6-helpers";
import { advance, flush, installFetch } from "../../watchlist/__tests__/helpers";
import PnlChart, { HISTORY_POLL_MS } from "../PnlChart";

const adapter = vi.hoisted(() => ({ setSeries: vi.fn(), dispose: vi.fn() }));
vi.mock("../../chart/chartAdapter", () => ({
  createLineChart: () => ({ setSeries: adapter.setSeries, dispose: adapter.dispose }),
  CHART_LINE_COLOR: "#c9d1d9",
}));

setupSprint6Env();
beforeEach(() => adapter.setSeries.mockClear());
afterEach(cleanup);

const T1 = "2026-10-09T11:59:30.000Z";
const T2 = "2026-10-09T12:00:00.000Z";
const snap = (v: number, t: string) => ({ total_value: v, recorded_at: t });
const HIST = "GET /api/portfolio/history";
const PORT = "GET /api/portfolio";

function tree() {
  return (
    <PortfolioDataProvider>
      <PnlChart />
    </PortfolioDataProvider>
  );
}
const calls = () =>
  adapter.setSeries.mock.lastCall?.[0] as Array<{ time: number; value: number }>;

describe("PnlChart", () => {
  it("TC-6.27 plots total_value against recorded_at in order", async () => {
    installFetch({ [PORT]: portfolioReply([]), [HIST]: { status: 200, body: [snap(10000, T1), snap(10050, T2)] } });
    render(tree());
    await flush();
    expect(screen.getByTestId("pnl-chart")).toHaveAttribute("data-points", "2");
    expect(calls().map((p) => p.value)).toEqual([10000, 10050]);
    expect(calls().map((p) => p.time)).toEqual([Date.parse(T1) / 1000, Date.parse(T2) / 1000]);
  });

  it("TC-6.28 draws 20,000 points without sampling", async () => {
    const base = Date.parse(T1);
    const body = Array.from({ length: 20000 }, (_, i) =>
      snap(10000 + i, new Date(base + i * 30000).toISOString()),
    );
    installFetch({ [PORT]: portfolioReply([]), [HIST]: { status: 200, body } });
    render(tree());
    await flush();
    expect(screen.getByTestId("pnl-chart")).toHaveAttribute("data-points", "20000");
    expect(calls()).toHaveLength(20000);
  });

  it("TC-6.29 empty for [] and for never-succeeded; a failed refetch keeps the series", async () => {
    installFetch({ [PORT]: portfolioReply([]), [HIST]: { status: 200, body: [] } });
    render(tree());
    await flush();
    expect(screen.getByTestId("pnl-chart-empty")).toBeInTheDocument();
    cleanup();

    installFetch({ [PORT]: portfolioReply([]), [HIST]: new Error("down") });
    render(tree());
    await flush();
    expect(screen.getByTestId("pnl-chart-empty")).toBeInTheDocument();
    cleanup();

    let n = 0;
    installFetch({
      [PORT]: portfolioReply([]),
      [HIST]: () => (++n === 1 ? { status: 200, body: [snap(10000, T1)] } : new Error("down")),
    });
    render(tree());
    await flush();
    expect(screen.getByTestId("pnl-chart")).toHaveAttribute("data-points", "1");
    await advance(HISTORY_POLL_MS);
    expect(screen.getByTestId("pnl-chart")).toHaveAttribute("data-points", "1");
  });

  it("TC-6.30 polls every 30000 ms and refetches immediately after a trade", async () => {
    const mock = installFetch({ [PORT]: portfolioReply([]), [HIST]: { status: 200, body: [snap(1, T1)] } });
    let notify: () => void = () => {};
    function Grab() {
      const { notifyTrade } = usePortfolioData();
      useEffect(() => {
        notify = notifyTrade;
      });
      return null;
    }
    render(
      <PortfolioDataProvider>
        <Grab />
        <PnlChart />
      </PortfolioDataProvider>,
    );
    await flush();
    expect(mock.count(HIST)).toBe(1);
    await advance(HISTORY_POLL_MS - 1);
    expect(mock.count(HIST)).toBe(1);
    await advance(1);
    expect(mock.count(HIST)).toBe(2);
    act(() => notify());
    await flush();
    expect(mock.count(HIST)).toBe(3);
  });

  it("TC-6.31 a single point and equal recorded_at render without error", async () => {
    installFetch({ [PORT]: portfolioReply([]), [HIST]: { status: 200, body: [snap(10000, T1)] } });
    render(tree());
    await flush();
    expect(screen.getByTestId("pnl-chart")).toHaveAttribute("data-points", "1");
    cleanup();
    installFetch({ [PORT]: portfolioReply([]), [HIST]: { status: 200, body: [snap(1, T1), snap(2, T1)] } });
    render(tree());
    await flush();
    expect(screen.getByTestId("pnl-chart")).toHaveAttribute("data-points", "2");
  });
});
