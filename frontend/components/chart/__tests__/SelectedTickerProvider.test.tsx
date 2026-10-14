import { act, cleanup, render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import MainChart from "../MainChart";
import { SelectedTickerProvider, useSelectedTicker } from "../SelectedTickerProvider";

const adapter = vi.hoisted(() => ({ setSeries: vi.fn(), dispose: vi.fn() }));
vi.mock("../chartAdapter", () => ({
  createLineChart: () => ({ setSeries: adapter.setSeries, dispose: adapter.dispose }),
  CHART_LINE_COLOR: "#c9d1d9",
}));
vi.mock("../../watchlist/PriceStreamProvider", () => ({
  // AAPL is no longer on any watchlist, but the stream still carries its history.
  usePriceStream: () => ({
    status: "connected",
    quotes: [],
    latest: {},
    history: { AAPL: [190, 191], MSFT: [400] },
    baseline: {},
    flash: {},
  }),
}));

afterEach(cleanup);

describe("SelectedTickerProvider", () => {
  it("TC-6.4 selected starts null, follows select(), and the chart survives watchlist removal", () => {
    let state: ReturnType<typeof useSelectedTicker> | null = null;
    function Probe() {
      state = useSelectedTicker();
      return null;
    }
    render(
      <SelectedTickerProvider>
        <Probe />
        <MainChart />
      </SelectedTickerProvider>,
    );
    expect(state!.selected).toBeNull();
    act(() => state!.select("AAPL"));
    expect(state!.selected).toBe("AAPL");
    expect(screen.getByTestId("main-chart")).toHaveAttribute("data-ticker", "AAPL");
    expect(adapter.setSeries.mock.lastCall?.[0].map((p: { value: number }) => p.value)).toEqual([190, 191]);
    act(() => state!.select("MSFT"));
    expect(state!.selected).toBe("MSFT");
  });

  it("returns a null selection and a no-op select outside a provider", () => {
    let state: ReturnType<typeof useSelectedTicker> | null = null;
    function Probe() {
      state = useSelectedTicker();
      return null;
    }
    render(<Probe />);
    expect(state!.selected).toBeNull();
    expect(() => state!.select("AAPL")).not.toThrow();
  });
});
