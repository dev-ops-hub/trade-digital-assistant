import type { ChatEnvelope } from "../types";

// Envelopes POST /api/chat returns for the Sprint 7 mock outputs (stub prices AAPL 190, MSFT 400).
export const message_only: ChatEnvelope = {
  message: "Mock response: I can analyze your portfolio, suggest trades, and manage your watchlist.",
  trades_executed: [],
  watchlist_changes_applied: [],
  errors: [],
};

export const trades: ChatEnvelope = {
  message: "Mock response: buying 10 shares of AAPL for you.",
  trades_executed: [{ ticker: "AAPL", side: "buy", quantity: 10.0, price: 190.0 }],
  watchlist_changes_applied: [],
  errors: [],
};

export const watchlist_changes: ChatEnvelope = {
  message: "Mock response: adding PYPL to your watchlist.",
  trades_executed: [],
  watchlist_changes_applied: [{ ticker: "PYPL", action: "add" }],
  errors: [],
};

export const combination: ChatEnvelope = {
  message: "Mock response: buying AAPL and MSFT and adding PYPL.",
  trades_executed: [
    { ticker: "AAPL", side: "buy", quantity: 5.0, price: 190.0 },
    { ticker: "MSFT", side: "buy", quantity: 2.0, price: 400.0 },
  ],
  watchlist_changes_applied: [{ ticker: "PYPL", action: "add" }],
  errors: [],
};

export const malformed: ChatEnvelope = {
  message: "Sorry, I couldn't process that — try rephrasing",
  trades_executed: [],
  watchlist_changes_applied: [],
  errors: [],
};

export const INSUFFICIENT_CASH = "Insufficient cash: requires $190,000,000.00, have $10,000.00";

export const overdraw: ChatEnvelope = {
  message: "Mock response: buying 1000000 shares of AAPL.",
  trades_executed: [],
  watchlist_changes_applied: [],
  errors: [
    { type: "trade", ticker: "AAPL", side: "buy", quantity: 1000000.0, error: INSUFFICIENT_CASH },
  ],
};

export const envelopes = { message_only, trades, watchlist_changes, combination, malformed, overdraw };
