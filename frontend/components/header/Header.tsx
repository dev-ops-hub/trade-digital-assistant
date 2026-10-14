"use client";

import { formatMoney, NO_VALUE } from "../watchlist/format";
import ConnectionDot from "./ConnectionDot";
import styles from "./header.module.css";
import { usePortfolio } from "./usePortfolio";

export default function Header() {
  const { totalValue, cash } = usePortfolio();
  return (
    <header className={styles.header}>
      <div className={styles.figure}>
        <span className={styles.label}>Total value</span>
        <span className={styles.lead} data-testid="header-total-value">
          {totalValue === null ? NO_VALUE : formatMoney(totalValue)}
        </span>
      </div>
      <div className={styles.figure}>
        <span className={styles.label}>Cash</span>
        <span className={styles.stat} data-testid="header-cash">
          {cash === null ? NO_VALUE : formatMoney(cash)}
        </span>
      </div>
      <div className={styles.spacer} />
      <ConnectionDot />
    </header>
  );
}
