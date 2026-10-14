import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PriceStreamProvider } from "../../watchlist/PriceStreamProvider";
import {
  advance,
  flush,
  installFakeEventSource,
  installFetch,
  portfolio,
  type FetchMock,
  type Handler,
} from "../../watchlist/__tests__/helpers";
import Header from "../Header";
import { PORTFOLIO_POLL_MS } from "../usePortfolio";

let mock: FetchMock;

async function setup(reply: Handler) {
  mock = installFetch({ "GET /api/portfolio": reply });
  render(
    <PriceStreamProvider>
      <Header />
    </PriceStreamProvider>,
  );
  await flush();
}

const total = () => screen.getByTestId("header-total-value");
const cash = () => screen.getByTestId("header-cash");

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

describe("Header", () => {
  it("TC-5.12 shows total value and cash formatted from /api/portfolio", async () => {
    await setup(portfolio(10000.0, 8100.0));
    expect(total()).toHaveTextContent("$10,000.00");
    expect(cash()).toHaveTextContent("$8,100.00");
    expect(mock.fn).toHaveBeenCalledWith("/api/portfolio", expect.anything());
  });

  it("TC-5.13 a fresh portfolio shows the same amount for both with no placeholder", async () => {
    await setup(portfolio(10000.0, 10000.0));
    expect(total()).toHaveTextContent("$10,000.00");
    expect(cash()).toHaveTextContent("$10,000.00");
    expect(screen.queryByText("—")).toBeNull();
    expect(screen.queryByText(/error/i)).toBeNull();
  });

  it("TC-5.14 passes total_value through without recomputing", async () => {
    await setup(portfolio(12345.67, 1.5));
    expect(total()).toHaveTextContent("$12,345.67");
    expect(cash()).toHaveTextContent("$1.50");
  });

  it("TC-5.15 shows placeholders, then polls every PORTFOLIO_POLL_MS", async () => {
    let resolveFirst: (v: unknown) => void = () => {};
    const first = new Promise((r) => {
      resolveFirst = r;
    });
    await setup(first as never);
    expect(total()).toHaveTextContent("—");
    expect(cash()).toHaveTextContent("—");
    mock.routes["GET /api/portfolio"] = portfolio(10050.0, 10000.0);
    resolveFirst(portfolio(10000.0, 10000.0));
    await flush();
    expect(PORTFOLIO_POLL_MS).toBe(2000);
    expect(total()).toHaveTextContent("$10,000.00");
    await advance(1999);
    expect(mock.count("GET /api/portfolio")).toBe(1);
    expect(total()).toHaveTextContent("$10,000.00");
    await advance(1);
    expect(mock.count("GET /api/portfolio")).toBe(2);
    expect(total()).toHaveTextContent("$10,050.00");
    await advance(1999);
    expect(mock.count("GET /api/portfolio")).toBe(2);
    await advance(1);
    expect(mock.count("GET /api/portfolio")).toBe(3);
  });

  it("TC-5.16 keeps the last values through failures and keeps polling", async () => {
    const replies = [
      portfolio(10000.0, 10000.0),
      new Error("network"),
      { status: 500, body: { error: "boom" } },
    ];
    let i = 0;
    await setup(() => replies[Math.min(i++, replies.length - 1)]);
    expect(total()).toHaveTextContent("$10,000.00");
    await advance(PORTFOLIO_POLL_MS);
    expect(mock.count("GET /api/portfolio")).toBe(2);
    expect(total()).toHaveTextContent("$10,000.00");
    expect(cash()).toHaveTextContent("$10,000.00");
    await advance(PORTFOLIO_POLL_MS);
    expect(mock.count("GET /api/portfolio")).toBe(3);
    expect(total()).toHaveTextContent("$10,000.00");
    expect(cash()).toHaveTextContent("$10,000.00");
  });
});
