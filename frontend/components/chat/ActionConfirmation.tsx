import styles from "./chat.module.css";
import type { TradeExecuted, WatchlistApplied } from "./types";

function num(v: unknown): string {
  return typeof v === "number" || typeof v === "string" ? String(v) : "";
}

export function tradeText(t: TradeExecuted): string {
  const verb = t.side === "sell" ? "Sold" : t.side === "buy" ? "Bought" : String(t.side);
  const price = typeof t.price === "number" ? ` @ $${t.price.toFixed(2)}` : "";
  return `${verb} ${num(t.quantity)} ${t.ticker}${price}`;
}

export function watchlistText(w: WatchlistApplied): string {
  return w.action === "remove"
    ? `Removed ${w.ticker} from watchlist`
    : `Added ${w.ticker} to watchlist`;
}

export default function ActionConfirmation(
  props: { trade: TradeExecuted } | { watchlist: WatchlistApplied },
) {
  const trade = "trade" in props ? props.trade : null;
  const text = trade ? tradeText(trade) : watchlistText((props as { watchlist: WatchlistApplied }).watchlist);
  return (
    <div
      data-kind="confirmation"
      data-side={trade ? trade.side : undefined}
      className={styles.confirmation}
    >
      {text}
    </div>
  );
}
