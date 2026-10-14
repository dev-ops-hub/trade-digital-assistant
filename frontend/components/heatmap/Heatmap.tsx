"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { formatSignedMoney } from "../positions/format";
import { usePortfolioData } from "../positions/PortfolioDataProvider";
import { layout } from "./treemap";

export const HEATMAP_FALLBACK_SIZE = { width: 400, height: 300 } as const;
/** Below this share of the container only the ticker is printed on a tile. */
const LABEL_MIN_WEIGHT = 0.04;

type Tone = "green" | "red" | "neutral";
const TONE_CLASS: Record<Tone, string> = {
  green: "bg-success/28",
  red: "bg-error/28",
  neutral: "bg-neutral",
};

export default function Heatmap() {
  const { data } = usePortfolioData();
  const containerRef = useRef<HTMLDivElement>(null);
  const [size, setSize] = useState<{ width: number; height: number }>(HEATMAP_FALLBACK_SIZE);

  useEffect(() => {
    const el = containerRef.current;
    if (el === null || typeof ResizeObserver === "undefined") return;
    const measure = () => {
      const rect = el.getBoundingClientRect();
      setSize(
        rect.width > 0 && rect.height > 0
          ? { width: rect.width, height: rect.height }
          : HEATMAP_FALLBACK_SIZE,
      );
    };
    const ro = new ResizeObserver(measure);
    ro.observe(el);
    return () => ro.disconnect();
  }, []);

  const tiles = useMemo(() => {
    if (data === null) return [];
    const byTicker = new Map(data.positions.map((p) => [p.ticker, p]));
    return layout(data.positions, data.total_value, size.width, size.height).flatMap((rect) => {
      const pos = byTicker.get(rect.ticker);
      if (pos === undefined) return [];
      const pnl = pos.unrealized_pnl;
      const sign: "positive" | "negative" | "zero" =
        pnl !== undefined && pnl > 0 ? "positive" : pnl !== undefined && pnl < 0 ? "negative" : "zero";
      const tone: Tone = sign === "positive" ? "green" : sign === "negative" ? "red" : "neutral";
      return [{ rect, pnl, sign, tone }];
    });
  }, [data, size]);

  return (
    <section className="card bg-base-200 border border-base-300" aria-labelledby="heatmap-title">
      <div className="card-body gap-2 p-3">
        <h2 id="heatmap-title" className="card-title text-xs uppercase tracking-wider text-base-content/70">
          Holdings
        </h2>
        <div ref={containerRef} className="relative h-64 w-full overflow-hidden" data-testid="heatmap">
          {tiles.length === 0 ? (
            <p className="p-1 text-sm text-base-content/70" data-testid="heatmap-empty">
              No open positions yet. Buy a ticker to see your mix.
            </p>
          ) : (
            tiles.map(({ rect, pnl, sign, tone }) => {
              const signed = pnl !== undefined ? formatSignedMoney(pnl) : null;
              return (
                <div
                  key={rect.ticker}
                  role="group"
                  tabIndex={0}
                  aria-label={signed !== null ? `${rect.ticker} ${signed}` : rect.ticker}
                  data-testid={`heatmap-tile-${rect.ticker}`}
                  data-weight={rect.weight.toFixed(6)}
                  data-pnl-sign={sign}
                  data-area={(rect.w * rect.h).toFixed(6)}
                  data-color={tone}
                  className={`absolute overflow-hidden border border-base-300 p-1 text-xs text-base-content ${TONE_CLASS[tone]}`}
                  style={{ left: rect.x, top: rect.y, width: rect.w, height: rect.h }}
                >
                  <div className="font-mono font-bold">{rect.ticker}</div>
                  {signed !== null && rect.weight >= LABEL_MIN_WEIGHT && (
                    <div className="tabular-nums">{signed}</div>
                  )}
                </div>
              );
            })
          )}
        </div>
      </div>
    </section>
  );
}
