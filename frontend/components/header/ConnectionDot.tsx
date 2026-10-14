"use client";

import { usePriceStream, type ConnectionStatus } from "../watchlist/PriceStreamProvider";
import styles from "./header.module.css";

const LABEL: Record<ConnectionStatus, string> = {
  connected: "Connected",
  reconnecting: "Reconnecting",
  disconnected: "Disconnected",
};

export default function ConnectionDot() {
  const { status } = usePriceStream();
  return (
    <span className={styles.connection}>
      <span
        className={styles.dot}
        data-testid="connection-dot"
        data-status={status}
        role="img"
        aria-label={status}
        aria-hidden="true"
      />
      <span className={styles.connectionLabel} aria-live="polite">
        {LABEL[status]}
      </span>
    </span>
  );
}
