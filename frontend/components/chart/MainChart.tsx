"use client";

import { useMemo } from "react";
import { formatMoney } from "../positions/format";
import { usePriceStream } from "../watchlist/PriceStreamProvider";
import type { ChartPoint } from "./chartAdapter";
import LineChartCanvas from "./LineChartCanvas";
import { useSelectedTicker } from "./SelectedTickerProvider";

const NO_POINTS: number[] = [];

export default function MainChart() {
  const { selected } = useSelectedTicker();
  const { history, latest } = usePriceStream();
  const prices = (selected !== null ? history[selected] : undefined) ?? NO_POINTS;
  const points = useMemo<ChartPoint[]>(
    () => prices.map((value, i) => ({ time: i + 1, value })),
    [prices],
  );
  const latestPrice = selected !== null ? latest[selected]?.price : undefined;

  let summary = "";
  if (selected !== null) {
    summary =
      prices.length === 0
        ? `${selected} price trend since page load: no points yet`
        : `${selected} price trend since page load, from ${formatMoney(prices[0])} to ${formatMoney(prices[prices.length - 1])}`;
  }

  return (
    <section
      className="card bg-base-200 border border-base-300"
      data-testid="main-chart-panel"
      aria-labelledby="main-chart-title"
    >
      <div className="card-body gap-2 p-3">
        <h2
          id="main-chart-title"
          data-testid="main-chart-title"
          className={`card-title text-sm ${selected === null ? "text-base-content/70" : "text-primary"}`}
        >
          {selected === null ? (
            "Select a ticker"
          ) : (
            <>
              <span>{selected}</span>
              {latestPrice !== undefined && (
                <span className="font-mono text-base-content tabular-nums">{formatMoney(latestPrice)}</span>
              )}
            </>
          )}
        </h2>
        {selected === null ? (
          <p className="text-sm text-base-content/70" data-testid="main-chart-empty">
            Select a ticker to chart it.
          </p>
        ) : (
          <div data-testid="main-chart" data-ticker={selected}>
            <LineChartCanvas points={points} ariaLabel={summary} indexAxis />
          </div>
        )}
      </div>
    </section>
  );
}
