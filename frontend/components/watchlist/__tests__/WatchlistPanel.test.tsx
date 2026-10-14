import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PriceStreamProvider } from "../PriceStreamProvider";
import { GENERIC_FAILURE_NOTICE } from "../useWatchlist";
import WatchlistPanel from "../WatchlistPanel";
import {
  advance,
  currentSource,
  flush,
  installFakeEventSource,
  installFetch,
  listOf,
  quote,
  WATCHLIST_AAPL_MSFT,
  type FetchMock,
  type Handler,
} from "./helpers";

let mock: FetchMock;

async function setup(extra: Record<string, Handler> = {}) {
  mock = installFetch({ "GET /api/watchlist": WATCHLIST_AAPL_MSFT, ...extra });
  const utils = render(
    <PriceStreamProvider>
      <WatchlistPanel />
    </PriceStreamProvider>,
  );
  await flush();
  return utils;
}

function emit(...quotes: Array<[string, number]>) {
  currentSource().emitMessage(quotes.map(([t, p]) => quote(t, p)));
}

const price = (t: string) => screen.getByTestId(`price-${t}`);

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

describe("WatchlistPanel quotes and flash", () => {
  it("TC-5.1 renders ordered rows with price, signed change and sparkline", async () => {
    await setup();
    currentSource().emitOpen();
    emit(["AAPL", 190.12], ["MSFT", 410.0]);
    const rows = screen.getAllByTestId(/^watchlist-row-/);
    expect(rows.map((r) => r.getAttribute("data-testid"))).toEqual([
      "watchlist-row-AAPL",
      "watchlist-row-MSFT",
    ]);
    expect(price("AAPL")).toHaveTextContent("190.12");
    expect(screen.getByTestId("change-pct-AAPL")).toHaveTextContent("+0.00%");
    expect(screen.getByTestId("sparkline-AAPL")).toBeInTheDocument();
  });

  it("TC-5.2 flashes up on rise, down on fall, none on repeat", async () => {
    await setup();
    emit(["AAPL", 190.0]);
    expect(price("AAPL")).toHaveAttribute("data-flash", "none");
    emit(["AAPL", 190.5]);
    expect(price("AAPL")).toHaveAttribute("data-flash", "up");
    await advance(600);
    emit(["AAPL", 190.2]);
    expect(price("AAPL")).toHaveAttribute("data-flash", "down");
    await advance(600);
    emit(["AAPL", 190.2]);
    expect(price("AAPL")).toHaveAttribute("data-flash", "none");
  });

  it("TC-5.3 flash clears exactly 500ms after the change", async () => {
    await setup();
    emit(["AAPL", 190.0]);
    emit(["AAPL", 190.5]);
    await advance(499);
    expect(price("AAPL")).toHaveAttribute("data-flash", "up");
    await advance(1);
    expect(price("AAPL")).toHaveAttribute("data-flash", "none");
  });

  it("TC-5.4 a second change restarts the flash on a new element", async () => {
    await setup();
    emit(["AAPL", 190.0]);
    emit(["AAPL", 190.5]);
    const e1 = price("AAPL");
    expect(e1).toHaveAttribute("data-flash", "up");
    await advance(300);
    emit(["AAPL", 190.2]);
    const e2 = price("AAPL");
    expect(e2).toHaveAttribute("data-flash", "down");
    expect(e2).not.toBe(e1);
    expect(screen.getAllByTestId("price-AAPL")).toHaveLength(1);
    await advance(400);
    expect(price("AAPL")).toHaveAttribute("data-flash", "down");
    await advance(100);
    expect(price("AAPL")).toHaveAttribute("data-flash", "none");
    expect(screen.getAllByTestId("price-AAPL")).toHaveLength(1);
  });

  it("TC-5.5 tickers in one event flash independently", async () => {
    await setup();
    emit(["AAPL", 100], ["MSFT", 200]);
    emit(["AAPL", 101], ["MSFT", 199]);
    expect(price("AAPL")).toHaveAttribute("data-flash", "up");
    expect(price("MSFT")).toHaveAttribute("data-flash", "down");
    await advance(500);
    expect(price("AAPL")).toHaveAttribute("data-flash", "none");
    expect(price("MSFT")).toHaveAttribute("data-flash", "none");
  });

  it("TC-5.6 change % uses first price as baseline and signs after rounding", async () => {
    await setup();
    const pct = () => screen.getByTestId("change-pct-AAPL").textContent;
    emit(["AAPL", 100.0]);
    expect(pct()).toBe("+0.00%");
    emit(["AAPL", 101.0]);
    expect(pct()).toBe("+1.00%");
    emit(["AAPL", 99.0]);
    expect(pct()).toBe("-1.00%");
    emit(["AAPL", 99.9996]);
    expect(pct()).toBe("+0.00%");
  });
});

describe("WatchlistPanel list handling", () => {
  it("TC-5.18 shows the empty state until the list resolves, then placeholders, then price", async () => {
    let resolveList: (v: { status: number; body: unknown }) => void = () => {};
    const pending = new Promise<{ status: number; body: unknown }>((r) => {
      resolveList = r;
    });
    await setup({ "GET /api/watchlist": pending });
    expect(screen.getByTestId("watchlist-empty")).toBeInTheDocument();
    await vi.advanceTimersByTimeAsync(0);
    resolveList({ status: 200, body: [{ ticker: "AAPL" }] });
    await flush();
    expect(screen.queryByTestId("watchlist-empty")).toBeNull();
    expect(price("AAPL")).toHaveTextContent("—");
    emit(["AAPL", 190.12]);
    expect(price("AAPL")).toHaveTextContent("190.12");
  });

  it("TC-5.19 keeps a row whose ticker is missing from a later event", async () => {
    await setup();
    emit(["AAPL", 190], ["MSFT", 410]);
    const pts = () => screen.getByTestId("sparkline-MSFT").getAttribute("data-points");
    expect(pts()).toBe("1");
    emit(["AAPL", 191]);
    expect(screen.getByTestId("watchlist-row-MSFT")).toBeInTheDocument();
    expect(price("MSFT")).toHaveTextContent("410.00");
    expect(price("MSFT")).toHaveAttribute("data-flash", "none");
    expect(pts()).toBe("1");
    emit(["AAPL", 192], ["MSFT", 411]);
    expect(pts()).toBe("2");
    const poly = screen.getByTestId("sparkline-MSFT").querySelector("polyline");
    expect(poly?.getAttribute("points")?.trim().split(/\s+/)).toHaveLength(2);
  });

  it("TC-5.25 renders only watchlist tickers, in list order, one list read", async () => {
    await setup();
    emit(["AAPL", 190], ["MSFT", 410], ["TSLA", 250]);
    const ids = screen
      .getAllByTestId(/^watchlist-row-/)
      .map((r) => r.getAttribute("data-testid"));
    expect(ids).toEqual(["watchlist-row-AAPL", "watchlist-row-MSFT"]);
    expect(screen.queryByTestId("watchlist-row-TSLA")).toBeNull();
    expect(mock.count("GET /api/watchlist")).toBe(1);
  });

  it("TC-5.26 removing a ticker re-reads the list and the row stays gone", async () => {
    await setup({ "DELETE /api/watchlist/MSFT": { status: 200, body: { ticker: "MSFT", status: "removed" } } });
    emit(["AAPL", 190], ["MSFT", 410]);
    mock.routes["GET /api/watchlist"] = listOf("AAPL");
    fireEvent.click(screen.getByTestId("watchlist-remove-MSFT"));
    await flush();
    expect(mock.count("DELETE /api/watchlist/MSFT")).toBe(1);
    expect(mock.count("GET /api/watchlist")).toBe(2);
    expect(screen.queryByTestId("watchlist-row-MSFT")).toBeNull();
    for (let i = 0; i < 3; i++) emit(["AAPL", 190 + i], ["MSFT", 411 + i]);
    expect(screen.queryByTestId("watchlist-row-MSFT")).toBeNull();
    expect(screen.getByTestId("watchlist-row-AAPL")).toBeInTheDocument();
  });

  it("TC-5.27 shows the backend 400 text verbatim and clears it on a later success", async () => {
    await setup({ "POST /api/watchlist": { status: 400, body: { error: "Unknown ticker" } } });
    fireEvent.change(screen.getByTestId("watchlist-add-input"), { target: { value: "ZZZZ" } });
    fireEvent.click(screen.getByTestId("watchlist-add-submit"));
    await flush();
    expect(mock.count("POST /api/watchlist")).toBe(1);
    const post = mock.calls().find((c) => c.method === "POST");
    expect(JSON.parse(post!.body!)).toEqual({ ticker: "ZZZZ" });
    expect(screen.getByTestId("watchlist-add-error").textContent).toBe("Unknown ticker");
    expect(mock.count("GET /api/watchlist")).toBe(1);
    expect(screen.queryByTestId("watchlist-row-ZZZZ")).toBeNull();
    mock.routes["POST /api/watchlist"] = { status: 200, body: { ticker: "ZZZZ", status: "added" } };
    fireEvent.change(screen.getByTestId("watchlist-add-input"), { target: { value: "ZZZZ" } });
    fireEvent.click(screen.getByTestId("watchlist-add-submit"));
    await flush();
    expect(screen.queryByTestId("watchlist-add-error")).toBeNull();
  });

  it("TC-5.29 an already-present add shows no error and keeps one row", async () => {
    await setup({
      "GET /api/watchlist": listOf("AAPL"),
      "POST /api/watchlist": { status: 200, body: { ticker: "AAPL", status: "already_present" } },
    });
    fireEvent.change(screen.getByTestId("watchlist-add-input"), { target: { value: "AAPL" } });
    fireEvent.click(screen.getByTestId("watchlist-add-submit"));
    await flush();
    expect(screen.queryByTestId("watchlist-add-error")).toBeNull();
    expect(mock.count("GET /api/watchlist")).toBe(2);
    expect(screen.getAllByTestId("watchlist-row-AAPL")).toHaveLength(1);
  });

  it("TC-5.30 a successful add re-reads, shows the new row and clears the input", async () => {
    await setup({
      "GET /api/watchlist": listOf("AAPL"),
      "POST /api/watchlist": { status: 200, body: { ticker: "NVDA", status: "added" } },
    });
    mock.routes["GET /api/watchlist"] = listOf("AAPL", "NVDA");
    fireEvent.change(screen.getByTestId("watchlist-add-input"), { target: { value: "NVDA" } });
    fireEvent.click(screen.getByTestId("watchlist-add-submit"));
    await flush();
    expect(screen.getByTestId("watchlist-row-NVDA")).toBeInTheDocument();
    expect(screen.getByTestId("watchlist-add-input")).toHaveValue("");
  });

  it("TC-5.31 a remove 404 shows the notice and keeps the row", async () => {
    await setup({
      "GET /api/watchlist": listOf("GONE"),
      "DELETE /api/watchlist/GONE": {
        status: 404,
        body: { error: "Ticker 'GONE' not found on watchlist" },
      },
    });
    fireEvent.click(screen.getByTestId("watchlist-remove-GONE"));
    await flush();
    expect(screen.getByTestId("watchlist-notice")).toHaveTextContent(
      "Ticker 'GONE' not found on watchlist",
    );
    expect(screen.getByTestId("watchlist-row-GONE")).toBeInTheDocument();
  });

  it("TC-5.32 network and 5xx failures show the generic notice only", async () => {
    await setup({
      "GET /api/watchlist": listOf("AAPL"),
      "POST /api/watchlist": new Error("network down"),
      "DELETE /api/watchlist/AAPL": { status: 500, body: "boom" },
    });
    fireEvent.change(screen.getByTestId("watchlist-add-input"), { target: { value: "NVDA" } });
    fireEvent.click(screen.getByTestId("watchlist-add-submit"));
    await flush();
    expect(screen.getByTestId("watchlist-notice").textContent).toBe(GENERIC_FAILURE_NOTICE);
    expect(GENERIC_FAILURE_NOTICE).toBe("Request failed. Please try again.");
    expect(screen.queryByTestId("watchlist-add-error")).toBeNull();
    expect(screen.getByTestId("watchlist-row-AAPL")).toBeInTheDocument();

    fireEvent.click(screen.getByTestId("watchlist-remove-AAPL"));
    await flush();
    expect(screen.getByTestId("watchlist-notice").textContent).toBe(GENERIC_FAILURE_NOTICE);
    expect(screen.queryByTestId("watchlist-add-error")).toBeNull();
    expect(screen.getAllByTestId(/^watchlist-row-/)).toHaveLength(1);
  });

  it("TC-5.33 empty and whitespace-only input sends no request", async () => {
    await setup({ "POST /api/watchlist": { status: 200, body: {} } });
    fireEvent.click(screen.getByTestId("watchlist-add-submit"));
    await flush();
    fireEvent.change(screen.getByTestId("watchlist-add-input"), { target: { value: "   " } });
    fireEvent.click(screen.getByTestId("watchlist-add-submit"));
    await flush();
    expect(mock.count("POST /api/watchlist")).toBe(0);
  });

  it("TC-5.34 empty, failed and placeholder states", async () => {
    // [] -> empty state, add control still present
    await setup({ "GET /api/watchlist": { status: 200, body: [] } });
    expect(screen.getByTestId("watchlist-empty")).toBeInTheDocument();
    expect(screen.getByTestId("watchlist-add-input")).toBeInTheDocument();
    cleanup();

    // GET rejects on mount -> empty state, no crash
    await setup({ "GET /api/watchlist": new Error("down") });
    expect(screen.getByTestId("watchlist-empty")).toBeInTheDocument();
    cleanup();

    // null quotes, no stream event -> placeholders and empty sparkline
    await setup({ "GET /api/watchlist": listOf("AAPL") });
    expect(price("AAPL")).toHaveTextContent("—");
    expect(screen.getByTestId("change-pct-AAPL")).toHaveTextContent("—");
    expect(screen.getByTestId("sparkline-AAPL")).toHaveAttribute("data-points", "0");

    // good list, then a successful add whose re-read fails -> rows stay
    mock.routes["POST /api/watchlist"] = { status: 200, body: { ticker: "X", status: "added" } };
    mock.routes["GET /api/watchlist"] = { status: 500, body: {} };
    fireEvent.change(screen.getByTestId("watchlist-add-input"), { target: { value: "X" } });
    fireEvent.click(screen.getByTestId("watchlist-add-submit"));
    await flush();
    expect(mock.count("GET /api/watchlist")).toBe(2);
    expect(screen.getByTestId("watchlist-row-AAPL")).toBeInTheDocument();
  });

  it("TC-5.35 only watchlist endpoints are called and nothing is persisted", async () => {
    const setItem = vi.spyOn(Storage.prototype, "setItem");
    await setup({
      "POST /api/watchlist": { status: 200, body: { ticker: "NVDA", status: "added" } },
      "DELETE /api/watchlist/MSFT": { status: 200, body: { ticker: "MSFT", status: "removed" } },
    });
    fireEvent.change(screen.getByTestId("watchlist-add-input"), { target: { value: "NVDA" } });
    fireEvent.click(screen.getByTestId("watchlist-add-submit"));
    await flush();
    fireEvent.click(screen.getByTestId("watchlist-remove-MSFT"));
    await flush();
    const calls = mock.calls();
    expect(calls.length).toBeGreaterThan(3);
    for (const c of calls) {
      const pair = `${c.method} ${c.url}`;
      const ok =
        pair === "GET /api/watchlist" ||
        pair === "POST /api/watchlist" ||
        /^DELETE \/api\/watchlist\/[^/]+$/.test(pair);
      expect(ok, pair).toBe(true);
      expect(c.url).not.toMatch(/trade|portfolio|chat/);
    }
    expect(setItem).not.toHaveBeenCalled();
  });
});
