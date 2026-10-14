import { act, cleanup, render, screen } from "@testing-library/react";
import { useEffect } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import MainChart from "../MainChart";
import { SelectedTickerProvider, useSelectedTicker } from "../SelectedTickerProvider";

const adapter = vi.hoisted(() => ({ setSeries: vi.fn(), dispose: vi.fn() }));
const stream = vi.hoisted(() => ({
  value: {
    status: "connected",
    quotes: [],
    latest: {} as Record<string, unknown>,
    history: {} as Record<string, number[]>,
    baseline: {},
    flash: {},
  },
}));

vi.mock("../chartAdapter", () => ({
  createLineChart: () => ({ setSeries: adapter.setSeries, dispose: adapter.dispose }),
  CHART_LINE_COLOR: "#c9d1d9",
}));
vi.mock("../../watchlist/PriceStreamProvider", () => ({
  usePriceStream: () => stream.value,
}));

const probe: { select: (t: string) => void } = { select: () => {} };
const select = (t: string) => probe.select(t);
function Probe() {
  const s = useSelectedTicker().select;
  useEffect(() => {
    probe.select = s;
  });
  return null;
}
function Tree() {
  return (
    <SelectedTickerProvider>
      <Probe />
      <MainChart />
    </SelectedTickerProvider>
  );
}
const lastValues = (): number[] =>
  (adapter.setSeries.mock.lastCall?.[0] as Array<{ value: number }>).map((p) => p.value);

beforeEach(() => {
  adapter.setSeries.mockClear();
  adapter.dispose.mockClear();
  stream.value.history = {};
  stream.value.latest = {};
});
afterEach(cleanup);

describe("MainChart", () => {
  it("TC-6.1 selection replaces the series entirely", () => {
    stream.value.history = { AAPL: [190, 191], MSFT: [400] };
    render(<Tree />);
    act(() => select("AAPL"));
    expect(screen.getByTestId("main-chart")).toHaveAttribute("data-ticker", "AAPL");
    expect(lastValues()).toEqual([190, 191]);
    act(() => select("MSFT"));
    expect(screen.getByTestId("main-chart")).toHaveAttribute("data-ticker", "MSFT");
    expect(lastValues()).toEqual([400]);
    expect(JSON.stringify(adapter.setSeries.mock.lastCall)).not.toMatch(/19[01]/);
  });

  it("TC-6.2 empty state, then empty series, then series as events arrive", () => {
    const { rerender } = render(<Tree />);
    expect(screen.getByTestId("main-chart-empty")).toBeInTheDocument();
    expect(screen.queryByTestId("main-chart")).toBeNull();
    expect(adapter.setSeries).not.toHaveBeenCalled();

    act(() => select("NVDA"));
    expect(screen.getByTestId("main-chart")).toHaveAttribute("data-ticker", "NVDA");
    expect(screen.queryByTestId("main-chart-empty")).toBeNull();
    expect(lastValues()).toEqual([]);

    stream.value = { ...stream.value, history: { NVDA: [1] } };
    rerender(<Tree />);
    expect(lastValues()).toEqual([1]);
  });

  it("TC-6.49 chart title for the selected ticker carries the primary accent", () => {
    stream.value.history = { AAPL: [190] };
    render(<Tree />);
    expect(screen.getByTestId("main-chart-title")).not.toHaveClass("text-primary");
    act(() => select("AAPL"));
    const title = screen.getByTestId("main-chart-title");
    expect(title).toHaveClass("text-primary");
    expect(title).toHaveTextContent("AAPL");
  });
});
