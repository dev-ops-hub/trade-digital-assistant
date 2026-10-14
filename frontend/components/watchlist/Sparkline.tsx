const W = 80;
const H = 24;
const PAD = 2;

type Trend = "up" | "down" | "flat";

function trendOf(points: number[]): Trend {
  if (points.length < 2) return "flat";
  const first = points[0];
  const last = points[points.length - 1];
  return last > first ? "up" : last < first ? "down" : "flat";
}

export default function Sparkline({ points, ticker }: { points: number[]; ticker?: string }) {
  const trend = trendOf(points);
  let polyline: string | null = null;
  if (points.length >= 2) {
    let min = Infinity;
    let max = -Infinity;
    for (const p of points) {
      if (p < min) min = p;
      if (p > max) max = p;
    }
    const range = max - min;
    const last = points.length - 1;
    polyline = points
      .map((p, i) => {
        const x = (i / last) * W;
        const y = range === 0 ? H / 2 : PAD + (1 - (p - min) / range) * (H - 2 * PAD);
        return `${x.toFixed(2)},${y.toFixed(2)}`;
      })
      .join(" ");
  }
  const color =
    trend === "up" ? "var(--wl-up)" : trend === "down" ? "var(--wl-down)" : "var(--wl-flat)";
  return (
    <svg
      data-testid={ticker ? `sparkline-${ticker}` : "sparkline"}
      data-points={points.length}
      role="img"
      aria-label={`Price trend since page load: ${trend}`}
      viewBox={`0 0 ${W} ${H}`}
      preserveAspectRatio="none"
      style={{ width: "100%", height: H, display: "block" }}
    >
      {polyline !== null && (
        <polyline
          points={polyline}
          fill="none"
          stroke={color}
          strokeWidth={1.5}
          vectorEffect="non-scaling-stroke"
        />
      )}
    </svg>
  );
}
