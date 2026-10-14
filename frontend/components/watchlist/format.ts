const PLACEHOLDER = "—";

export const NO_VALUE = PLACEHOLDER;

/** Price with two decimals. */
export function formatPrice(price: number): string {
  return price.toFixed(2);
}

/** Money as `$` + thousands separators + two decimals. */
export function formatMoney(value: number): string {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  }).format(value);
}

/**
 * Change % against the first price seen since page load, with an explicit sign
 * decided after rounding (a value rounding to zero is always `+0.00%`).
 */
export function formatChangePct(price: number, baseline: number): string {
  if (!(baseline > 0)) return PLACEHOLDER;
  const fixed = ((price - baseline) / baseline * 100).toFixed(2);
  if (Number(fixed) === 0) return "+0.00%";
  return `${fixed.startsWith("-") ? "" : "+"}${fixed}%`;
}
