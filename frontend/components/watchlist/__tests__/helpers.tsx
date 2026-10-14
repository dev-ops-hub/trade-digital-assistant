import { act, type RenderResult } from "@testing-library/react";
import { vi } from "vitest";

/** Fake EventSource driven by the tests (emitOpen / emitMessage / emitError). */
export class FakeEventSource {
  static instances: FakeEventSource[] = [];
  static readonly CONNECTING = 0;
  static readonly OPEN = 1;
  static readonly CLOSED = 2;

  url: string;
  readyState = 0;
  close = vi.fn(() => {
    this.readyState = 2;
  });
  private listeners: Record<string, Array<(ev: unknown) => void>> = {};

  constructor(url: string) {
    this.url = url;
    FakeEventSource.instances.push(this);
  }

  addEventListener(type: string, fn: (ev: unknown) => void) {
    (this.listeners[type] ??= []).push(fn);
  }

  removeEventListener(type: string, fn: (ev: unknown) => void) {
    this.listeners[type] = (this.listeners[type] ?? []).filter((f) => f !== fn);
  }

  private fire(type: string, ev: unknown) {
    for (const fn of this.listeners[type] ?? []) fn(ev);
  }

  emitOpen() {
    this.readyState = 1;
    act(() => this.fire("open", { type: "open" }));
  }

  emitMessage(data: unknown) {
    const payload = typeof data === "string" ? data : JSON.stringify(data);
    act(() => this.fire("message", { type: "message", data: payload }));
  }

  emitError(readyState: 0 | 2) {
    this.readyState = readyState;
    act(() => this.fire("error", { type: "error" }));
  }
}

export function installFakeEventSource() {
  FakeEventSource.instances = [];
  vi.stubGlobal("EventSource", FakeEventSource);
}

export function currentSource(): FakeEventSource {
  const list = FakeEventSource.instances;
  return list[list.length - 1];
}

export function quote(ticker: string, price: number) {
  return {
    ticker,
    price,
    previous_price: price,
    timestamp: "2026-10-10T12:00:00.000Z",
    change_direction: "flat",
  };
}

/** Flush resolved promises (and zero-delay timers) inside act. */
export async function flush() {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(0);
  });
}

export async function advance(ms: number) {
  await act(async () => {
    await vi.advanceTimersByTimeAsync(ms);
  });
}

export type Reply = { status: number; body?: unknown } | Error | Promise<unknown>;
export type Handler = Reply | (() => Reply);

export interface FetchMock {
  fn: ReturnType<typeof vi.fn>;
  routes: Record<string, Handler>;
  calls: () => Array<{ method: string; url: string; body?: string }>;
  count: (key: string) => number;
}

/**
 * Install a routed fetch mock. Keys are "METHOD /path". A route may be a reply,
 * a function returning one (re-evaluated per call), an Error (rejects) or a
 * pending promise. Unmocked requests answer 599 and are recorded.
 */
export function installFetch(routes: Record<string, Handler>): FetchMock {
  const fn = vi.fn(async (input: string, init?: { method?: string }) => {
    const method = init?.method ?? "GET";
    const key = `${method} ${input}`;
    let handler = mock.routes[key];
    if (handler === undefined) {
      return new Response(JSON.stringify({ error: `unmocked ${key}` }), { status: 599 });
    }
    if (typeof handler === "function") handler = handler();
    if (handler instanceof Error) throw handler;
    if (handler instanceof Promise) {
      const resolved = (await handler) as { status: number; body?: unknown };
      handler = resolved;
    }
    const reply = handler as { status: number; body?: unknown };
    const text =
      typeof reply.body === "string" ? reply.body : JSON.stringify(reply.body ?? {});
    return new Response(text, { status: reply.status });
  });
  const mock: FetchMock = {
    fn,
    routes,
    calls: () =>
      fn.mock.calls.map((c) => ({
        method: (c[1] as { method?: string } | undefined)?.method ?? "GET",
        url: String(c[0]),
        body: (c[1] as { body?: string } | undefined)?.body,
      })),
    count: (key) =>
      fn.mock.calls.filter(
        (c) => `${(c[1] as { method?: string } | undefined)?.method ?? "GET"} ${c[0]}` === key,
      ).length,
  };
  vi.stubGlobal("fetch", fn);
  return mock;
}

export const WATCHLIST_AAPL_MSFT: Handler = {
  status: 200,
  body: [
    { ticker: "AAPL", price: null, previous_price: null, timestamp: null, change_direction: null },
    { ticker: "MSFT", price: null, previous_price: null, timestamp: null, change_direction: null },
  ],
};

export function listOf(...tickers: string[]): Reply {
  return {
    status: 200,
    body: tickers.map((ticker) => ({
      ticker,
      price: null,
      previous_price: null,
      timestamp: null,
      change_direction: null,
    })),
  };
}

export const PORTFOLIO_DEFAULT: Handler = {
  status: 200,
  body: { cash_balance: 10000.0, total_value: 10000.0, positions: [] },
};

export function portfolio(total: number, cash: number): Reply {
  return { status: 200, body: { cash_balance: cash, total_value: total, positions: [] } };
}

export type { RenderResult };
