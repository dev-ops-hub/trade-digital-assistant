export const NO_VALUE = "—";

const MONEY = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

const QUANTITY = new Intl.NumberFormat("en-US", {
  minimumFractionDigits: 0,
  maximumFractionDigits: 4,
});

/** Round to cents and drop a negative zero so a tiny loss never reads `-$0.00`. */
function cents(value: number): number {
  return Number(value.toFixed(2)) + 0;
}

/** `$` + thousands separators + two decimals; negatives as `-$12.50`. */
export function formatMoney(value: number): string {
  if (!Number.isFinite(value)) return NO_VALUE;
  return MONEY.format(cents(value));
}

/** Like formatMoney with an explicit `+` on gains (a non-colour cue for tiles). */
export function formatSignedMoney(value: number): string {
  if (!Number.isFinite(value)) return NO_VALUE;
  const c = cents(value);
  return c > 0 ? `+${MONEY.format(c)}` : MONEY.format(c);
}

/** No currency symbol, thousands separator, at most 4 decimals, trailing zeros trimmed. */
export function formatQuantity(value: number): string {
  if (!Number.isFinite(value)) return NO_VALUE;
  return QUANTITY.format(value);
}

/**
 * Return vs cost, `(price - avgCost) / avgCost * 100`, explicit sign decided after
 * rounding (a value rounding to zero is `+0.00%`).
 */
export function formatChangePct(price: number, avgCost: number): string {
  if (!Number.isFinite(price) || !Number.isFinite(avgCost) || !(avgCost > 0)) return NO_VALUE;
  const fixed = (((price - avgCost) / avgCost) * 100).toFixed(2);
  if (Number(fixed) === 0) return "+0.00%";
  return `${fixed.startsWith("-") ? "" : "+"}${fixed}%`;
}
