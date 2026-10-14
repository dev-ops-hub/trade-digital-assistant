"use client";

import {
  createContext,
  useContext,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";

export const RECONNECT_RED_MS = 10000;
export const FLASH_MS = 500;
const STREAM_URL = "/api/stream/prices";

export type ConnectionStatus = "connected" | "reconnecting" | "disconnected";

export interface StreamQuote {
  ticker: string;
  price: number;
  previous_price: number;
  timestamp: string;
  change_direction: "up" | "down" | "flat";
}

export interface FlashState {
  direction: "up" | "down" | "none";
  /** Changes on every price change; used as the React key to restart the animation. */
  count: number;
}

export interface PriceStreamState {
  status: ConnectionStatus;
  /** Latest valid event, in event order. */
  quotes: StreamQuote[];
  /** Last quote received per ticker (kept when a ticker is absent from a later event). */
  latest: Record<string, StreamQuote>;
  /** Per ticker, one price per valid event since page load. */
  history: Record<string, number[]>;
  /** First price seen per ticker since page load. */
  baseline: Record<string, number>;
  flash: Record<string, FlashState>;
}

const EMPTY: PriceStreamState = {
  status: "reconnecting",
  quotes: [],
  latest: {},
  history: {},
  baseline: {},
  flash: {},
};

const PriceStreamContext = createContext<PriceStreamState | null>(null);

function parseEvent(raw: unknown): StreamQuote[] | null {
  if (typeof raw !== "string") return null;
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return null;
  }
  if (!Array.isArray(parsed)) return null;
  const quotes: StreamQuote[] = [];
  for (const el of parsed) {
    if (typeof el !== "object" || el === null) continue;
    const e = el as Record<string, unknown>;
    if (typeof e.ticker !== "string" || typeof e.price !== "number" || !Number.isFinite(e.price)) {
      continue;
    }
    quotes.push({
      ticker: e.ticker,
      price: e.price,
      previous_price: typeof e.previous_price === "number" ? e.previous_price : e.price,
      timestamp: typeof e.timestamp === "string" ? e.timestamp : "",
      change_direction:
        e.change_direction === "up" || e.change_direction === "down" ? e.change_direction : "flat",
    });
  }
  return quotes.length > 0 ? quotes : null;
}

export function PriceStreamProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<PriceStreamState>(EMPTY);

  useEffect(() => {
    // Browser-only: created after mount, never during prerender.
    const es = new EventSource(STREAM_URL);
    let redTimer: ReturnType<typeof setTimeout> | null = null;
    let status: ConnectionStatus = "reconnecting";
    const flashTimers = new Map<string, ReturnType<typeof setTimeout>>();
    const lastPrice = new Map<string, number>();

    const setStatus = (next: ConnectionStatus) => {
      status = next;
      setState((s) => (s.status === next ? s : { ...s, status: next }));
    };
    const clearRed = () => {
      if (redTimer !== null) {
        clearTimeout(redTimer);
        redTimer = null;
      }
    };

    const onOpen = () => {
      clearRed();
      setStatus("connected");
    };

    const onError = () => {
      if (es.readyState === 2) {
        clearRed();
        setStatus("disconnected");
        return;
      }
      // Native reconnection continues; this timer only changes the display colour.
      if (redTimer !== null || status === "disconnected") return;
      setStatus("reconnecting");
      redTimer = setTimeout(() => {
        redTimer = null;
        setStatus("disconnected");
      }, RECONNECT_RED_MS);
    };

    const onMessage = (ev: Event) => {
      const quotes = parseEvent((ev as MessageEvent).data);
      if (quotes === null) return;
      const changes: Array<[string, "up" | "down"]> = [];
      for (const q of quotes) {
        const prev = lastPrice.get(q.ticker);
        if (prev !== undefined && prev !== q.price) {
          changes.push([q.ticker, q.price > prev ? "up" : "down"]);
        }
        lastPrice.set(q.ticker, q.price);
      }
      for (const [ticker] of changes) {
        const t = flashTimers.get(ticker);
        if (t !== undefined) clearTimeout(t);
        flashTimers.set(
          ticker,
          setTimeout(() => {
            flashTimers.delete(ticker);
            setState((s) => ({
              ...s,
              flash: { ...s.flash, [ticker]: { direction: "none", count: s.flash[ticker]?.count ?? 0 } },
            }));
          }, FLASH_MS),
        );
      }
      setState((s) => {
        const latest = { ...s.latest };
        const history = { ...s.history };
        const baseline = { ...s.baseline };
        const flash = { ...s.flash };
        for (const q of quotes) {
          latest[q.ticker] = q;
          history[q.ticker] = [...(history[q.ticker] ?? []), q.price];
          if (baseline[q.ticker] === undefined) baseline[q.ticker] = q.price;
        }
        for (const [ticker, direction] of changes) {
          flash[ticker] = { direction, count: (flash[ticker]?.count ?? 0) + 1 };
        }
        return { ...s, quotes, latest, history, baseline, flash };
      });
    };

    es.addEventListener("open", onOpen);
    es.addEventListener("error", onError);
    es.addEventListener("message", onMessage);

    return () => {
      es.removeEventListener("open", onOpen);
      es.removeEventListener("error", onError);
      es.removeEventListener("message", onMessage);
      es.close();
      clearRed();
      for (const t of flashTimers.values()) clearTimeout(t);
      flashTimers.clear();
    };
  }, []);

  return <PriceStreamContext.Provider value={state}>{children}</PriceStreamContext.Provider>;
}

export function usePriceStream(): PriceStreamState {
  const ctx = useContext(PriceStreamContext);
  if (ctx === null) throw new Error("usePriceStream must be used inside PriceStreamProvider");
  return ctx;
}
