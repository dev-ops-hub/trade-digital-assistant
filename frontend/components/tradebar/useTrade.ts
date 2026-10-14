"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { usePortfolioData } from "../positions/PortfolioDataProvider";

export const TRADE_GENERIC_FAILURE = "Trade request failed. Please try again.";
const TRADE_URL = "/api/portfolio/trade";

/** The backend's own 400 text, or null when the body carries none. */
async function backendError(res: Response): Promise<string | null> {
  try {
    const body: unknown = await res.json();
    if (typeof body === "object" && body !== null) {
      const e = (body as { error?: unknown }).error;
      if (typeof e === "string" && e.length > 0) return e;
    }
  } catch {
    // unparseable body: no backend text
  }
  return null;
}

export function useTrade() {
  const { notifyTrade } = usePortfolioData();
  const [inflight, setInflight] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const busy = useRef(false);
  const alive = useRef(false);

  useEffect(() => {
    alive.current = true;
    return () => {
      alive.current = false;
    };
  }, []);

  /** Resolves true when the backend answered 200 (the trade executed). */
  const submit = useCallback(
    async (ticker: string, quantity: number, side: "buy" | "sell"): Promise<boolean> => {
      if (busy.current) return false; // guards two presses in the same tick
      busy.current = true;
      setInflight(true);
      setError(null);
      setNotice(null);
      let ok = false;
      try {
        const res = await fetch(TRADE_URL, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ticker, quantity, side }),
        });
        if (res.status === 200) {
          ok = true;
          notifyTrade();
        } else {
          const text = res.status === 400 ? await backendError(res) : null;
          if (alive.current) {
            if (text !== null) setError(text);
            else setNotice(TRADE_GENERIC_FAILURE);
          }
        }
      } catch {
        if (alive.current) setNotice(TRADE_GENERIC_FAILURE);
      }
      busy.current = false;
      if (alive.current) setInflight(false);
      return ok && alive.current;
    },
    [notifyTrade],
  );

  return { submit, inflight, error, notice };
}
