export interface TradeExecuted {
  ticker: string;
  side: string;
  quantity: number;
  price: number;
}

export interface WatchlistApplied {
  ticker: string;
  action: string;
}

export interface ChatError {
  type?: string;
  ticker?: string;
  side?: string;
  quantity?: number;
  action?: string;
  error?: string;
}

export interface ChatActions {
  trades_executed?: TradeExecuted[] | null;
  watchlist_changes_applied?: WatchlistApplied[] | null;
  errors?: ChatError[] | null;
}

export interface ChatEnvelope extends ChatActions {
  message: string;
}

export interface HistoryRow {
  id: number | string;
  role: "user" | "assistant";
  content: string;
  actions: ChatActions | null;
  created_at?: string;
}

/** One conversation entry as the panel renders it (stored or local). */
export interface ChatEntry {
  key: string;
  role: "user" | "assistant";
  content: string;
  actions: ChatActions | null;
}

export const GENERIC_REQUEST_FAILURE = "Request failed. Please try again.";
export const HISTORY_LOAD_FAILURE = "Could not load chat history.";
export const NOT_SAVED_LABEL = "This turn was not saved";
