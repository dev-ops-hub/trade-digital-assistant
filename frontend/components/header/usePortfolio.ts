"use client";

import { useEffect, useState } from "react";

export const PORTFOLIO_POLL_MS = 2000;

export interface PortfolioFigures {
  totalValue: number | null;
  cash: number | null;
}

export function usePortfolio(): PortfolioFigures {
  const [figures, setFigures] = useState<PortfolioFigures>({ totalValue: null, cash: null });

  useEffect(() => {
    let alive = true;
    let seq = 0;

    async function load() {
      // Only the most recently started poll may update the figures (ignore out-of-order responses).
      const mine = ++seq;
      try {
        const res = await fetch("/api/portfolio", { cache: "no-store" });
        if (!res.ok) return;
        const body = (await res.json()) as { total_value?: unknown; cash_balance?: unknown };
        if (!alive || mine !== seq) return;
        if (typeof body.total_value !== "number" || typeof body.cash_balance !== "number") return;
        setFigures({ totalValue: body.total_value, cash: body.cash_balance });
      } catch {
        // keep the last good values and keep polling
      }
    }

    void load();
    const id = setInterval(() => void load(), PORTFOLIO_POLL_MS);
    return () => {
      alive = false;
      clearInterval(id);
    };
  }, []);

  return figures;
}
