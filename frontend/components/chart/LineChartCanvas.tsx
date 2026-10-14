"use client";

import { useEffect, useRef } from "react";
import { createLineChart, type ChartHandle, type ChartOptions, type ChartPoint } from "./chartAdapter";

interface Props extends ChartOptions {
  points: ChartPoint[];
  ariaLabel: string;
}

/** Owns one chart instance: created after mount, fed on every change, disposed on unmount. */
export default function LineChartCanvas({ points, ariaLabel, indexAxis, referenceFirst }: Props) {
  const ref = useRef<HTMLDivElement>(null);
  const handle = useRef<ChartHandle | null>(null);

  useEffect(() => {
    const el = ref.current;
    if (el === null) return;
    const h = createLineChart(el, { indexAxis, referenceFirst });
    handle.current = h;
    return () => {
      handle.current = null;
      h.dispose();
    };
  }, [indexAxis, referenceFirst]);

  useEffect(() => {
    handle.current?.setSeries(points);
  }, [points, indexAxis, referenceFirst]);

  return <div ref={ref} role="img" aria-label={ariaLabel} className="h-56 w-full" />;
}
