import { act, cleanup, render } from "@testing-library/react";
import { useEffect } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import Header from "../../header/Header";
import { PriceStreamProvider, RECONNECT_RED_MS, usePriceStream, type PriceStreamState } from "../PriceStreamProvider";
import Sparkline from "../Sparkline";
import WatchlistPanel from "../WatchlistPanel";
import {
  advance,
  currentSource,
  FakeEventSource,
  flush,
  installFakeEventSource,
  installFetch,
  listOf,
  PORTFOLIO_DEFAULT,
  quote,
} from "./helpers";

const probe: { current: PriceStreamState | null } = { current: null };

function Probe() {
  const state = usePriceStream();
  useEffect(() => {
    probe.current = state;
  });
  return null;
}

const state = () => probe.current!;

beforeEach(() => {
  vi.useFakeTimers();
  installFakeEventSource();
  probe.current = null;
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("PriceStreamProvider", () => {
  it("TC-5.8 accumulates history in order, in memory only", () => {
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    const fetchMock = installFetch({});
    const first = render(
      <PriceStreamProvider>
        <Probe />
      </PriceStreamProvider>,
    );
    for (const p of [190.0, 190.1, 190.1]) currentSource().emitMessage([quote("AAPL", p)]);
    expect(state().history.AAPL).toEqual([190.0, 190.1, 190.1]);
    first.unmount();
    probe.current = null;
    render(
      <PriceStreamProvider>
        <Probe />
      </PriceStreamProvider>,
    );
    expect(state().history).toEqual({});
    expect(setItem).not.toHaveBeenCalled();
    expect(fetchMock.fn).not.toHaveBeenCalled();
  });

  it("TC-5.9 opens one EventSource and the only timer is the red timeout", () => {
    const setTimeoutSpy = vi.spyOn(globalThis, "setTimeout");
    const setIntervalSpy = vi.spyOn(globalThis, "setInterval");
    render(
      <PriceStreamProvider>
        <Probe />
      </PriceStreamProvider>,
    );
    expect(FakeEventSource.instances).toHaveLength(1);
    expect(FakeEventSource.instances[0].url).toBe("/api/stream/prices");
    const es = currentSource();
    es.emitOpen();
    setTimeoutSpy.mockClear();
    es.emitError(0);
    const delays = setTimeoutSpy.mock.calls.map((c) => c[1]);
    expect(delays).toEqual([RECONNECT_RED_MS]);
    expect(RECONNECT_RED_MS).toBe(10000);
    es.emitOpen();
    expect(setIntervalSpy).not.toHaveBeenCalled();
    es.emitError(0);
    act(() => {
      vi.advanceTimersByTime(RECONNECT_RED_MS);
    });
    expect(state().status).toBe("disconnected");
    expect(FakeEventSource.instances).toHaveLength(1);
  });

  it("TC-5.17 ignores invalid events and skips invalid elements", () => {
    render(
      <PriceStreamProvider>
        <Probe />
      </PriceStreamProvider>,
    );
    const es = currentSource();
    const consoleError = vi.spyOn(console, "error");
    es.emitMessage([quote("AAPL", 100)]);
    const before = state();
    for (const bad of [
      "not json",
      { ticker: "AAPL" },
      [{ ticker: "AAPL" }],
      [{ ticker: "AAPL", price: "x" }],
    ]) {
      es.emitMessage(bad);
      expect(state().quotes).toEqual(before.quotes);
      expect(state().history).toEqual({ AAPL: [100] });
    }
    es.emitMessage([quote("AAPL", 101)]);
    expect(state().history.AAPL).toEqual([100, 101]);
    es.emitMessage([{ ticker: "MSFT", price: 410 }, { bogus: 1 }]);
    expect(state().quotes.map((q) => q.ticker)).toEqual(["MSFT"]);
    expect(state().history).toEqual({ AAPL: [100, 101], MSFT: [410] });
    expect(consoleError).not.toHaveBeenCalled();
  });

  it("TC-5.20 unmount closes the stream, clears timers and updates no state", async () => {
    let resolveList: (v: { status: number; body: unknown }) => void = () => {};
    const pending = new Promise<{ status: number; body: unknown }>((r) => {
      resolveList = r;
    });
    installFetch({ "GET /api/watchlist": pending, "GET /api/portfolio": PORTFOLIO_DEFAULT });
    const consoleError = vi.spyOn(console, "error");
    const { unmount } = render(
      <PriceStreamProvider>
        <Header />
        <WatchlistPanel />
      </PriceStreamProvider>,
    );
    await flush();
    const es = currentSource();
    es.emitOpen();
    es.emitMessage([quote("AAPL", 100)]);
    es.emitMessage([quote("AAPL", 101)]); // flash timer armed
    es.emitError(0); // red timeout armed; portfolio poll pending
    expect(vi.getTimerCount()).toBeGreaterThan(0);
    unmount();
    expect(es.close).toHaveBeenCalledTimes(1);
    expect(vi.getTimerCount()).toBe(0);
    resolveList({ status: 200, body: listOf("AAPL") });
    await flush();
    await advance(20000);
    expect(consoleError).not.toHaveBeenCalled();
    expect(vi.getTimerCount()).toBe(0);
  });

  it("TC-5.24 keeps 7,200 points uncapped and the sparkline stays one polyline", () => {
    render(
      <PriceStreamProvider>
        <Probe />
      </PriceStreamProvider>,
    );
    const es = currentSource();
    act(() => {
      for (let i = 0; i < 7200; i++) es.emitMessage([quote("AAPL", i % 2 ? 190 : 191)]);
    });
    expect(state().history.AAPL).toHaveLength(7200);
    const { container } = render(<Sparkline points={state().history.AAPL} />);
    expect(container.querySelectorAll("polyline")).toHaveLength(1);
  });
});
