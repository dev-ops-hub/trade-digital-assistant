import { act, cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import WatchlistPanel from "../../watchlist/WatchlistPanel";
import WatchlistRow from "../../watchlist/WatchlistRow";
import { flush, installFetch, WATCHLIST_AAPL_MSFT } from "../../watchlist/__tests__/helpers";
import MainChart from "../MainChart";
import { SelectedTickerProvider } from "../SelectedTickerProvider";

const adapter = vi.hoisted(() => ({ setSeries: vi.fn(), dispose: vi.fn() }));
vi.mock("../chartAdapter", () => ({
  createLineChart: () => ({ setSeries: adapter.setSeries, dispose: adapter.dispose }),
  CHART_LINE_COLOR: "#c9d1d9",
}));
vi.mock("../../watchlist/PriceStreamProvider", () => ({
  usePriceStream: () => ({
    status: "connected",
    quotes: [],
    latest: {},
    history: { AAPL: [190, 191], MSFT: [400] },
    baseline: {},
    flash: {},
  }),
}));

const ACCENT = ["bg-primary/15", "border-l-2", "border-primary"];
const lastValues = (): number[] =>
  (adapter.setSeries.mock.lastCall?.[0] as Array<{ value: number }>).map((p) => p.value);

async function setup(extra: Record<string, never> = {}) {
  const mock = installFetch({
    "GET /api/watchlist": WATCHLIST_AAPL_MSFT,
    "DELETE /api/watchlist/AAPL": { status: 200, body: {} },
    ...extra,
  });
  render(
    <SelectedTickerProvider>
      <WatchlistPanel />
      <MainChart />
    </SelectedTickerProvider>,
  );
  await flush();
  return mock;
}

beforeEach(() => {
  vi.useFakeTimers();
  adapter.setSeries.mockClear();
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

describe("watchlist row selection", () => {
  it("TC-6.38 clicking rows selects them and replaces the chart series", async () => {
    await setup();
    fireEvent.click(screen.getByTestId("watchlist-row-AAPL"));
    expect(screen.getByTestId("main-chart")).toHaveAttribute("data-ticker", "AAPL");
    expect(lastValues()).toEqual([190, 191]);
    fireEvent.click(screen.getByTestId("watchlist-row-MSFT"));
    expect(screen.getByTestId("main-chart")).toHaveAttribute("data-ticker", "MSFT");
    expect(lastValues()).toEqual([400]);
  });

  it("TC-6.38 a bare WatchlistRow (no provider) can be clicked without throwing", () => {
    render(
      <ul>
        <WatchlistRow
          ticker="AAPL"
          quote={undefined}
          history={[]}
          baseline={undefined}
          flash={undefined}
          busy={false}
          onRemove={() => {}}
        />
      </ul>,
    );
    expect(() => fireEvent.click(screen.getByTestId("watchlist-row-AAPL"))).not.toThrow();
  });

  it("TC-6.39 the remove control does not select, with nothing selected", async () => {
    const mock = await setup();
    fireEvent.click(screen.getByTestId("watchlist-remove-AAPL"));
    await flush();
    expect(mock.count("DELETE /api/watchlist/AAPL")).toBe(1);
    expect(screen.getByTestId("main-chart-empty")).toBeInTheDocument();
    expect(screen.queryByTestId("main-chart")).toBeNull();
  });

  it("TC-6.39 the remove control leaves an existing selection unchanged", async () => {
    const mock = await setup();
    fireEvent.click(screen.getByTestId("watchlist-row-MSFT"));
    fireEvent.click(screen.getByTestId("watchlist-remove-AAPL"));
    await flush();
    expect(mock.count("DELETE /api/watchlist/AAPL")).toBe(1);
    expect(screen.getByTestId("main-chart")).toHaveAttribute("data-ticker", "MSFT");
  });

  it("TC-6.49 the selected row carries data-selected and the accent, others do not", async () => {
    await setup();
    const aapl = () => screen.getByTestId("watchlist-row-AAPL");
    const msft = () => screen.getByTestId("watchlist-row-MSFT");
    expect(aapl()).toHaveAttribute("data-selected", "false");
    fireEvent.click(aapl());
    expect(aapl()).toHaveAttribute("data-selected", "true");
    for (const c of ACCENT) expect(aapl()).toHaveClass(c);
    expect(msft()).toHaveAttribute("data-selected", "false");
    for (const c of ACCENT) expect(msft()).not.toHaveClass(c);
    act(() => {
      fireEvent.click(msft());
    });
    expect(msft()).toHaveAttribute("data-selected", "true");
    for (const c of ACCENT) expect(msft()).toHaveClass(c);
    expect(aapl()).toHaveAttribute("data-selected", "false");
    for (const c of ACCENT) expect(aapl()).not.toHaveClass(c);
  });

  it("TC-6.49 a bare row renders unselected with no accent", () => {
    render(
      <ul>
        <WatchlistRow
          ticker="AAPL"
          quote={undefined}
          history={[]}
          baseline={undefined}
          flash={undefined}
          busy={false}
          onRemove={() => {}}
        />
      </ul>,
    );
    const row = screen.getByTestId("watchlist-row-AAPL");
    expect(row).toHaveAttribute("data-selected", "false");
    for (const c of ACCENT) expect(row).not.toHaveClass(c);
  });
});
