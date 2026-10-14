"use client";

import { useState, type FormEvent } from "react";
import styles from "./watchlist.module.css";

interface Props {
  onAdd: (ticker: string) => Promise<boolean>;
  error: string | null;
  busy: boolean;
}

export default function AddTickerForm({ onAdd, error, busy }: Props) {
  const [value, setValue] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (value.trim() === "") return;
    if (await onAdd(value)) setValue("");
  }

  return (
    <form className={styles.addForm} onSubmit={submit}>
      <label className={styles.addLabel} htmlFor="watchlist-add-input">
        Add ticker
      </label>
      <div className={styles.addRow}>
        <input
          id="watchlist-add-input"
          className={styles.addInput}
          data-testid="watchlist-add-input"
          value={value}
          onChange={(e) => setValue(e.target.value)}
          placeholder="e.g. AAPL"
          autoComplete="off"
          aria-describedby={error ? "watchlist-add-error" : undefined}
          aria-invalid={error ? true : undefined}
        />
        <button
          type="submit"
          className={styles.addButton}
          data-testid="watchlist-add-submit"
          disabled={busy}
        >
          Add
        </button>
      </div>
      {error && (
        <p
          id="watchlist-add-error"
          className={styles.addError}
          data-testid="watchlist-add-error"
          role="alert"
        >
          {error}
        </p>
      )}
    </form>
  );
}
