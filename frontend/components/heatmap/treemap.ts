export interface TreemapPosition {
  ticker: string;
  quantity: number;
  current_price?: number;
}

export interface TreemapRect {
  ticker: string;
  x: number;
  y: number;
  w: number;
  h: number;
  /** (quantity * current_price) / total_value */
  weight: number;
}

interface Item {
  ticker: string;
  weight: number;
  area: number;
}

interface Box {
  x: number;
  y: number;
  w: number;
  h: number;
}

function worst(row: Item[], side: number): number {
  const sum = row.reduce((a, i) => a + i.area, 0);
  let max = 0;
  let min = Number.POSITIVE_INFINITY;
  for (const i of row) {
    if (i.area > max) max = i.area;
    if (i.area < min) min = i.area;
  }
  const s2 = sum * sum;
  const w2 = side * side;
  return Math.max((w2 * max) / s2, s2 / (w2 * min));
}

/**
 * Pure treemap: each rect's area is `weight x (width x height)`. The weights sum to
 * less than 1 (cash is part of total_value); the used area is a full-height strip on
 * the left, squarified, and the remainder on the right is left blank.
 * A position with no price, no quantity or a non-finite weight is skipped.
 */
export function layout(
  positions: TreemapPosition[],
  totalValue: number,
  width: number,
  height: number,
): TreemapRect[] {
  if (!(totalValue > 0) || !(width > 0) || !(height > 0)) return [];
  const items: Item[] = [];
  for (const p of positions) {
    if (p.current_price === undefined) continue;
    const weight = (p.quantity * p.current_price) / totalValue;
    if (!Number.isFinite(weight) || !(weight > 0)) continue;
    items.push({ ticker: p.ticker, weight, area: 0 });
  }
  if (items.length === 0) return [];

  const sum = items.reduce((a, i) => a + i.weight, 0);
  const scale = sum > 1 ? 1 / sum : 1; // inconsistent data: shrink to fit rather than overflow
  const container = width * height;
  for (const i of items) i.area = i.weight * scale * container;
  items.sort((a, b) => b.area - a.area);

  const usedFraction = Math.min(sum, 1);
  const box: Box = { x: 0, y: 0, w: width * usedFraction, h: height };
  const rects: TreemapRect[] = [];

  const place = (row: Item[]) => {
    const rowArea = row.reduce((a, i) => a + i.area, 0);
    if (box.w >= box.h) {
      const colW = rowArea / box.h;
      let y = box.y;
      for (const i of row) {
        const h = i.area / colW;
        rects.push({ ticker: i.ticker, x: box.x, y, w: colW, h, weight: i.weight });
        y += h;
      }
      box.x += colW;
      box.w -= colW;
    } else {
      const rowH = rowArea / box.w;
      let x = box.x;
      for (const i of row) {
        const w = i.area / rowH;
        rects.push({ ticker: i.ticker, x, y: box.y, w, h: rowH, weight: i.weight });
        x += w;
      }
      box.y += rowH;
      box.h -= rowH;
    }
  };

  let row: Item[] = [];
  for (const item of items) {
    const side = Math.min(box.w, box.h);
    if (row.length === 0 || worst([...row, item], side) <= worst(row, side)) {
      row.push(item);
    } else {
      place(row);
      row = [item];
    }
  }
  if (row.length > 0) place(row);
  return rects;
}
