import { memo, type MouseEvent } from "react";
import { useSelectedTicker } from "../chart/SelectedTickerProvider";
import type { FlashState, StreamQuote } from "./PriceStreamProvider";
import { formatChangePct, formatPrice, NO_VALUE } from "./format";
import Sparkline from "./Sparkline";
import styles from "./watchlist.module.css";

interface Props {
  ticker: string;
  quote: StreamQuote | undefined;
  history: number[];
  baseline: number | undefined;
  flash: FlashState | undefined;
  busy: boolean;
  onRemove: (ticker: string) => void;
}

const NO_POINTS: number[] = [];
const SELECTED_ACCENT = "bg-primary/15 border-l-2 border-primary";

function WatchlistRow({ ticker, quote, history, baseline, flash, busy, onRemove }: Props) {
  const { selected, select } = useSelectedTicker();
  const isSelected = selected === ticker;
  const priceText = quote ? formatPrice(quote.price) : NO_VALUE;
  const changeText = quote && baseline !== undefined ? formatChangePct(quote.price, baseline) : NO_VALUE;
  return (
    <li
      className={isSelected ? `${styles.row} ${SELECTED_ACCENT}` : styles.row}
      data-testid={`watchlist-row-${ticker}`}
      data-selected={isSelected ? "true" : "false"}
      onClick={() => select(ticker)}
    >
      <span className={styles.symbol}>{ticker}</span>
      <span
        key={flash?.count ?? 0}
        className={styles.price}
        data-testid={`price-${ticker}`}
        data-flash={flash?.direction ?? "none"}
      >
        {priceText}
      </span>
      <span className={styles.change} data-testid={`change-pct-${ticker}`}>
        {changeText}
      </span>
      <span className={styles.spark}>
        <Sparkline ticker={ticker} points={history.length ? history : NO_POINTS} />
      </span>
      <button
        type="button"
        className={styles.remove}
        data-testid={`watchlist-remove-${ticker}`}
        aria-label={`Remove ${ticker} from watchlist`}
        disabled={busy}
        onClick={(event: MouseEvent) => {
          event.stopPropagation();
          onRemove(ticker);
        }}
      >
        <span aria-hidden="true">&times;</span>
      </button>
    </li>
  );
}

export default memo(WatchlistRow);
