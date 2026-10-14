import { cleanup, render } from "@testing-library/react";
import { afterEach, beforeEach, vi } from "vitest";
import Home from "../../../app/page";
import { HISTORY_EMPTY, portfolioReply, pos } from "../../positions/__tests__/s6-helpers";
import {
  flush,
  installFakeEventSource,
  installFetch,
  WATCHLIST_AAPL_MSFT,
  type FetchMock,
  type Handler,
} from "../../watchlist/__tests__/helpers";

export function setupPageEnv() {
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
}

export async function renderPage(extra: Record<string, Handler> = {}): Promise<FetchMock> {
  const mock = installFetch({
    "GET /api/portfolio": portfolioReply([]),
    "GET /api/portfolio/history": HISTORY_EMPTY,
    "GET /api/watchlist": WATCHLIST_AAPL_MSFT,
    "POST /api/portfolio/trade": { status: 200, body: {} },
    ...extra,
  });
  render(<Home />);
  await flush();
  return mock;
}

export { portfolioReply, pos };
