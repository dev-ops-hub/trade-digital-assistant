"use client";

import { useId, useState } from "react";
import { useTrade } from "./useTrade";

export default function TradeBar() {
  const [ticker, setTicker] = useState("");
  const [quantity, setQuantity] = useState("");
  const { submit, inflight, error, notice } = useTrade();
  const tickerId = useId();
  const quantityId = useId();

  async function press(side: "buy" | "sell") {
    // Transform only (trim + uppercase, plain Number()); the backend validates.
    const ok = await submit(ticker.trim().toUpperCase(), Number(quantity), side);
    if (ok) setQuantity("");
  }

  return (
    <section className="card bg-base-200 border border-base-300" aria-labelledby="tradebar-title">
      <div className="card-body gap-2 p-3">
        <h2 id="tradebar-title" className="card-title text-xs uppercase tracking-wider text-base-content/70">
          Trade
        </h2>
        <div className="flex flex-wrap items-end gap-2" role="group" aria-labelledby="tradebar-title">
          <div className="flex flex-col gap-1">
            <label htmlFor={tickerId} className="text-xs text-base-content/70">
              Ticker
            </label>
            <input
              id={tickerId}
              data-testid="tradebar-ticker"
              className="input input-sm w-28"
              type="text"
              placeholder="e.g. AAPL"
              autoComplete="off"
              value={ticker}
              onChange={(e) => setTicker(e.target.value)}
            />
          </div>
          <div className="flex flex-col gap-1">
            <label htmlFor={quantityId} className="text-xs text-base-content/70">
              Quantity
            </label>
            <input
              id={quantityId}
              data-testid="tradebar-quantity"
              className="input input-sm w-28"
              type="number"
              inputMode="decimal"
              step="any"
              placeholder="e.g. 10"
              value={quantity}
              onChange={(e) => setQuantity(e.target.value)}
            />
          </div>
          <button
            type="button"
            data-testid="tradebar-buy"
            className="btn btn-secondary btn-sm"
            disabled={inflight}
            onClick={() => void press("buy")}
          >
            Buy
          </button>
          <button
            type="button"
            data-testid="tradebar-sell"
            className="btn btn-neutral btn-sm"
            disabled={inflight}
            onClick={() => void press("sell")}
          >
            Sell
          </button>
        </div>
        {error !== null && (
          <p role="alert" data-testid="tradebar-error" className="text-sm text-signal-red-text">
            {error}
          </p>
        )}
        {notice !== null && (
          <p role="alert" data-testid="tradebar-notice" className="text-sm text-base-content/70">
            {notice}
          </p>
        )}
      </div>
    </section>
  );
}
