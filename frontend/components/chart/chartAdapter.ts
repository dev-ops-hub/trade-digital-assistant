import {
  ColorType,
  LineSeries,
  LineStyle,
  createChart,
  type IPriceLine,
  type ISeriesApi,
  type Time,
  type UTCTimestamp,
} from "lightweight-charts";

// Canvas colours cannot use CSS variables; they mirror chart.series and chart.zero-line
// of planning/ux/design-tokens.md section 5a (base-content and base-300 of the terminal theme).
export const CHART_LINE_COLOR = "#c9d1d9";
export const CHART_TEXT_COLOR = "#c9d1d9";
export const CHART_GRID_COLOR = "#21262d";
export const CHART_ZERO_LINE_COLOR = "#21262d";

export interface ChartPoint {
  /** Seconds (event index for the main chart, epoch seconds for portfolio value). */
  time: number;
  value: number;
}

export interface ChartOptions {
  /** The time axis is an event index, not a clock: label ticks with plain numbers. */
  indexAxis?: boolean;
  /** Draw a dashed reference line at the first value. */
  referenceFirst?: boolean;
}

export interface ChartHandle {
  setSeries(points: ChartPoint[]): void;
  dispose(): void;
}

/** The library requires strictly ascending times; keep every point, nudging equal times apart. */
export function strictlyAscending(points: ChartPoint[]): Array<{ time: UTCTimestamp; value: number }> {
  let prev = Number.NEGATIVE_INFINITY;
  return points.map((p) => {
    let t = p.time;
    if (!Number.isFinite(t)) t = prev === Number.NEGATIVE_INFINITY ? 0 : prev + 1;
    else if (t <= prev) t = prev + 1;
    prev = t;
    return { time: t as UTCTimestamp, value: p.value };
  });
}

/** Browser only: call from an effect after mount, never during render or prerender. */
export function createLineChart(container: HTMLElement, options: ChartOptions = {}): ChartHandle {
  const chart = createChart(container, {
    autoSize: true,
    layout: {
      background: { type: ColorType.Solid, color: "transparent" },
      textColor: CHART_TEXT_COLOR,
    },
    grid: {
      vertLines: { color: CHART_GRID_COLOR },
      horzLines: { color: CHART_GRID_COLOR },
    },
    rightPriceScale: { borderColor: CHART_GRID_COLOR },
    timeScale: {
      borderColor: CHART_GRID_COLOR,
      timeVisible: !options.indexAxis,
      tickMarkFormatter: options.indexAxis ? (time: Time) => String(time) : undefined,
    },
    localization: options.indexAxis ? { timeFormatter: (time: Time) => String(time) } : undefined,
  });
  const series: ISeriesApi<"Line"> = chart.addSeries(LineSeries, {
    color: CHART_LINE_COLOR,
    lineWidth: 2,
    priceLineVisible: false,
  });
  let reference: IPriceLine | null = null;

  return {
    setSeries(points) {
      series.setData(strictlyAscending(points));
      if (reference) {
        series.removePriceLine(reference);
        reference = null;
      }
      if (options.referenceFirst && points.length > 0) {
        reference = series.createPriceLine({
          price: points[0].value,
          color: CHART_ZERO_LINE_COLOR,
          lineWidth: 1,
          lineStyle: LineStyle.Dashed,
          axisLabelVisible: false,
          title: "",
        });
      }
      chart.timeScale().fitContent();
    },
    dispose() {
      chart.remove();
    },
  };
}
