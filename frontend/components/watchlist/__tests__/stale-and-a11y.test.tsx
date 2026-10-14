import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import Header from "../../header/Header";
import { PORTFOLIO_POLL_MS } from "../../header/usePortfolio";
import { PriceStreamProvider } from "../PriceStreamProvider";
import WatchlistPanel from "../WatchlistPanel";
import { advance, flush, installFakeEventSource, installFetch, listOf, portfolio } from "./helpers";

function deferred<T>() {
  let resolve!: (v: T) => void;
  const promise = new Promise<T>((r) => {
    resolve = r;
  });
  return { promise, resolve };
}

beforeEach(() => {
  vi.useFakeTimers();
  installFakeEventSource();
});

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
  vi.restoreAllMocks();
});

describe("stale-response guards (review N2)", () => {
  it("watchlist: an older slow GET does not overwrite a newer list", async () => {
    const slow = deferred<unknown>();
    let calls = 0;
    installFetch({
      "GET /api/watchlist": () => {
        calls += 1;
        return calls === 1 ? (slow.promise as Promise<unknown>) : listOf("AAPL", "MSFT");
      },
      "POST /api/watchlist": { status: 200, body: {} },
    });
    render(
      <PriceStreamProvider>
        <WatchlistPanel />
      </PriceStreamProvider>,
    );
    await flush();
    fireEvent.change(screen.getByTestId("watchlist-add-input"), { target: { value: "MSFT" } });
    fireEvent.click(screen.getByTestId("watchlist-add-submit"));
    await flush();
    expect(screen.getByTestId("watchlist-remove-MSFT")).toBeInTheDocument();
    // the first (older) read now resolves with an outdated list
    slow.resolve({ status: 200, body: [{ ticker: "AAPL" }] });
    await flush();
    expect(screen.getByTestId("watchlist-remove-AAPL")).toBeInTheDocument();
    expect(screen.getByTestId("watchlist-remove-MSFT")).toBeInTheDocument();
  });

  it("portfolio: an older slow poll does not overwrite a newer figure", async () => {
    const slow = deferred<unknown>();
    let calls = 0;
    installFetch({
      "GET /api/portfolio": () => {
        calls += 1;
        if (calls === 1) return slow.promise as Promise<unknown>;
        return portfolio(12345, 6789);
      },
      "GET /api/watchlist": listOf("AAPL"),
    });
    render(
      <PriceStreamProvider>
        <Header />
      </PriceStreamProvider>,
    );
    await flush();
    await advance(PORTFOLIO_POLL_MS);
    expect(screen.getByTestId("header-total-value")).toHaveTextContent("12,345.00");
    slow.resolve({ status: 200, body: { total_value: 1, cash_balance: 1 } });
    await flush();
    expect(screen.getByTestId("header-total-value")).toHaveTextContent("12,345.00");
    expect(screen.getByTestId("header-cash")).toHaveTextContent("6,789.00");
  });
});

describe("connection dot announces once (review N3)", () => {
  it("keeps the pinned aria-label but hides the dot from assistive tech; the live label announces", async () => {
    installFetch({ "GET /api/portfolio": portfolio(1, 1), "GET /api/watchlist": listOf("AAPL") });
    render(
      <PriceStreamProvider>
        <Header />
      </PriceStreamProvider>,
    );
    await flush();
    const dot = screen.getByTestId("connection-dot");
    expect(dot).toHaveAttribute("aria-label", "reconnecting");
    expect(dot).toHaveAttribute("aria-hidden", "true");
    const live = document.querySelector("[aria-live='polite']");
    expect(live).toHaveTextContent("Reconnecting");
    expect(live?.getAttribute("aria-hidden")).toBeNull();
  });
});
