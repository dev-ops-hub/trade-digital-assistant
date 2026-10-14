import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PriceStreamProvider } from "../../watchlist/PriceStreamProvider";
import WatchlistPanel from "../../watchlist/WatchlistPanel";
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
} from "../../watchlist/__tests__/helpers";
import Header from "../Header";

const status = () => screen.getByTestId("connection-dot").getAttribute("data-status");

beforeEach(() => {
  vi.useFakeTimers();
  installFakeEventSource();
  installFetch({
    "GET /api/portfolio": PORTFOLIO_DEFAULT,
    "GET /api/watchlist": listOf("AAPL", "MSFT"),
  });
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("ConnectionDot", () => {
  it("TC-5.10 follows open/error, goes red at RECONNECT_RED_MS from the first error", async () => {
    render(
      <PriceStreamProvider>
        <Header />
      </PriceStreamProvider>,
    );
    await flush();
    const es = currentSource();
    expect(status()).toBe("reconnecting");
    es.emitOpen();
    expect(status()).toBe("connected");
    expect(screen.getByTestId("connection-dot")).toHaveAttribute("aria-label", "connected");
    es.emitError(0);
    expect(status()).toBe("reconnecting");
    await advance(9999);
    expect(status()).toBe("reconnecting");
    await advance(1);
    expect(status()).toBe("disconnected");
    es.emitOpen();
    expect(status()).toBe("connected");
    es.emitError(0);
    expect(status()).toBe("reconnecting");
    es.emitOpen();
    expect(status()).toBe("connected");
    await advance(20000);
    expect(status()).toBe("connected");

    // repeated errors do not re-arm the timer
    es.emitError(0);
    expect(status()).toBe("reconnecting");
    await advance(5000);
    es.emitError(0);
    expect(status()).toBe("reconnecting");
    await advance(5000);
    expect(status()).toBe("disconnected");
    es.emitError(0);
    expect(status()).toBe("disconnected");
    es.emitOpen();
    expect(status()).toBe("connected");
    await advance(20000);
    expect(status()).toBe("connected");
    es.emitError(2);
    expect(status()).toBe("disconnected");
    expect(FakeEventSource.instances).toHaveLength(1);
  });

  it("TC-5.11 keeps data through a drop and appends one point after recovery", async () => {
    render(
      <PriceStreamProvider>
        <Header />
        <WatchlistPanel />
      </PriceStreamProvider>,
    );
    await flush();
    const es = currentSource();
    es.emitOpen();
    for (const p of [190, 191, 192]) es.emitMessage([quote("AAPL", p)]);
    es.emitError(0);
    expect(status()).toBe("reconnecting");
    expect(screen.getByTestId("price-AAPL")).toHaveTextContent("192.00");
    expect(screen.getByTestId("sparkline-AAPL")).toHaveAttribute("data-points", "3");
    es.emitOpen();
    es.emitMessage([quote("AAPL", 193)]);
    expect(status()).toBe("connected");
    expect(screen.getByTestId("sparkline-AAPL")).toHaveAttribute("data-points", "4");
    expect(FakeEventSource.instances).toHaveLength(1);
  });
});
