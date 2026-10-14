"use client";

import { useCallback, useEffect, useRef, useState } from "react";

export const GENERIC_FAILURE_NOTICE = "Request failed. Please try again.";

async function errorText(res: Response): Promise<string | null> {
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

export function useWatchlist() {
  const [tickers, setTickers] = useState<string[] | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [addError, setAddError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const alive = useRef(false);
  const refreshSeq = useRef(0);

  const refresh = useCallback(async () => {
    // Only the most recently started read may update the list (ignore out-of-order responses).
    const seq = ++refreshSeq.current;
    try {
      const res = await fetch("/api/watchlist", { cache: "no-store" });
      if (!res.ok) return;
      const body: unknown = await res.json();
      if (!Array.isArray(body) || !alive.current || seq !== refreshSeq.current) return;
      const list = body
        .map((el) => (el as { ticker?: unknown } | null)?.ticker)
        .filter((t): t is string => typeof t === "string");
      setTickers(list);
    } catch {
      // keep the last good list
    }
  }, []);

  useEffect(() => {
    alive.current = true;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data load on mount
    void refresh();
    return () => {
      alive.current = false;
    };
  }, [refresh]);

  /** Resolves true when the add was accepted (200). */
  const add = useCallback(
    async (ticker: string): Promise<boolean> => {
      if (ticker.trim() === "") return false;
      setAddError(null);
      setNotice(null);
      setBusy(true);
      let ok = false;
      try {
        const res = await fetch("/api/watchlist", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ ticker }),
        });
        if (res.status === 200) {
          ok = true;
        } else {
          const text = res.status === 400 ? await errorText(res) : null;
          if (!alive.current) return false;
          if (text !== null) setAddError(text);
          else setNotice(GENERIC_FAILURE_NOTICE);
        }
      } catch {
        if (alive.current) setNotice(GENERIC_FAILURE_NOTICE);
      }
      if (ok) await refresh();
      if (alive.current) setBusy(false);
      return ok && alive.current;
    },
    [refresh],
  );

  const remove = useCallback(
    async (ticker: string): Promise<void> => {
      setAddError(null);
      setNotice(null);
      setBusy(true);
      let ok = false;
      try {
        const res = await fetch(`/api/watchlist/${encodeURIComponent(ticker)}`, {
          method: "DELETE",
        });
        if (res.status === 200) {
          ok = true;
        } else {
          const text = res.status === 404 ? await errorText(res) : null;
          if (alive.current) setNotice(text ?? GENERIC_FAILURE_NOTICE);
        }
      } catch {
        if (alive.current) setNotice(GENERIC_FAILURE_NOTICE);
      }
      if (ok) await refresh();
      if (alive.current) setBusy(false);
    },
    [refresh],
  );

  return { tickers, notice, addError, busy, add, remove };
}
