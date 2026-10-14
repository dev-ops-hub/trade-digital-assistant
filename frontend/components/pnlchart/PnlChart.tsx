"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import type { ChartPoint } from "../chart/chartAdapter";
import LineChartCanvas from "../chart/LineChartCanvas";
import { formatMoney } from "../positions/format";
import { usePortfolioData } from "../positions/PortfolioDataProvider";

export const HISTORY_POLL_MS = 30000;
const HISTORY_URL = "/api/portfolio/history";

interface Snapshot {
  total_value: number;
  recorded_at: string;
}

function parseHistory(raw: unknown): Snapshot[] | null {
  if (!Array.isArray(raw)) return null;
  const out: Snapshot[] = [];
  for (const el of raw) {
    if (typeof el !== "object" || el === null) return null;
    const s = el as Record<string, unknown>;
    if (typeof s.total_value !== "number" || !Number.isFinite(s.total_value)) return null;
    if (typeof s.recorded_at !== "string") return null;
    out.push({ total_value: s.total_value, recorded_at: s.recorded_at });
  }
  return out;
}

export default function PnlChart() {
  const { tradeCount } = usePortfolioData();
  const [history, setHistory] = useState<Snapshot[]>([]);
  const alive = useRef(false);
  const issued = useRef(0);
  const applied = useRef(0);

  const load = useCallback(async () => {
    const seq = ++issued.current;
    try {
      const res = await fetch(HISTORY_URL, { cache: "no-store" });
      if (!res.ok) return;
      const parsed = parseHistory(await res.json());
      if (parsed === null || !alive.current || seq < applied.current) return;
      applied.current = seq;
      setHistory(parsed);
    } catch {
      // keep the last drawn series
    }
  }, []);

  useEffect(() => {
    alive.current = true;
    const id = setInterval(() => void load(), HISTORY_POLL_MS);
    return () => {
      alive.current = false;
      clearInterval(id);
    };
  }, [load]);

  // Mount (tradeCount 0) and again after every successful trade.
  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- data load on mount and after a trade
    void load();
  }, [load, tradeCount]);

  const points = useMemo<ChartPoint[]>(
    () => history.map((s) => ({ time: Date.parse(s.recorded_at) / 1000, value: s.total_value })),
    [history],
  );

  const summary =
    history.length === 0
      ? ""
      : `Total portfolio value over time, from ${formatMoney(history[0].total_value)} to ${formatMoney(history[history.length - 1].total_value)}`;

  return (
    <section className="card bg-base-200 border border-base-300" aria-labelledby="pnl-title">
      <div className="card-body gap-2 p-3">
        <h2 id="pnl-title" className="card-title text-xs uppercase tracking-wider text-base-content/70">
          Portfolio value
        </h2>
        {history.length === 0 ? (
          <p className="text-sm text-base-content/70" data-testid="pnl-chart-empty">
            Portfolio value will appear once a snapshot records (every 30 s).
          </p>
        ) : (
          <div data-testid="pnl-chart" data-points={history.length}>
            <LineChartCanvas points={points} ariaLabel={summary} referenceFirst />
          </div>
        )}
      </div>
    </section>
  );
}
