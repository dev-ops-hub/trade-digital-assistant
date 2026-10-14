import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach, vi } from "vitest";

export interface MockPos {
  ticker: string;
  quantity: number;
  avg_cost: number;
  current_price?: number;
  unrealized_pnl?: number;
}

export function pos(
  ticker: string,
  quantity: number,
  avg_cost: number,
  current_price: number,
  unrealized_pnl: number,
): MockPos {
  return { ticker, quantity, avg_cost, current_price, unrealized_pnl };
}

export function portfolioReply(positions: MockPos[], total_value = 10000, cash_balance = 8000) {
  return { status: 200, body: { cash_balance, total_value, positions } };
}

/** Fake timers + clean-up shared by the Sprint 6 component tests. */
export function setupSprint6Env() {
  beforeEach(() => {
    vi.useFakeTimers();
  });
  afterEach(() => {
    cleanup();
    vi.useRealTimers();
    vi.unstubAllGlobals();
    vi.restoreAllMocks();
  });
}

export const HISTORY_EMPTY = { status: 200, body: [] };
