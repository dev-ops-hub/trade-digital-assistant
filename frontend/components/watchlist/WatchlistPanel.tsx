"use client";

import AddTickerForm from "./AddTickerForm";
import { usePriceStream } from "./PriceStreamProvider";
import { useWatchlist } from "./useWatchlist";
import WatchlistRow from "./WatchlistRow";
import styles from "./watchlist.module.css";

const NO_HISTORY: number[] = [];

export default function WatchlistPanel() {
  const { tickers, notice, addError, busy, add, remove } = useWatchlist();
  const { latest, history, baseline, flash } = usePriceStream();

  return (
    <section className={styles.panel} aria-labelledby="watchlist-title">
      <h2 id="watchlist-title" className={styles.title}>
        Watchlist
      </h2>
      {tickers === null || tickers.length === 0 ? (
        <p className={styles.empty} data-testid="watchlist-empty">
          No tickers on your watchlist. Add one below.
        </p>
      ) : (
        <ul className={styles.list}>
          {tickers.map((t) => (
            <WatchlistRow
              key={t}
              ticker={t}
              quote={latest[t]}
              history={history[t] ?? NO_HISTORY}
              baseline={baseline[t]}
              flash={flash[t]}
              busy={busy}
              onRemove={remove}
            />
          ))}
        </ul>
      )}
      {notice && (
        <p className={styles.notice} data-testid="watchlist-notice" role="status">
          {notice}
        </p>
      )}
      <AddTickerForm onAdd={add} error={addError} busy={busy} />
    </section>
  );
}
