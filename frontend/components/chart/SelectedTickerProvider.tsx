"use client";

import { createContext, useContext, useMemo, useState, type ReactNode } from "react";

export interface SelectedTickerState {
  selected: string | null;
  select: (ticker: string) => void;
}

/** Used outside a provider so bare components (and Sprint 5 tests) keep working. */
export const DEFAULT_SELECTED_TICKER: SelectedTickerState = {
  selected: null,
  select: () => {},
};

const SelectedTickerContext = createContext<SelectedTickerState>(DEFAULT_SELECTED_TICKER);

export function SelectedTickerProvider({ children }: { children: ReactNode }) {
  const [selected, setSelected] = useState<string | null>(null);
  const value = useMemo<SelectedTickerState>(
    () => ({ selected, select: (ticker: string) => setSelected(ticker) }),
    [selected],
  );
  return <SelectedTickerContext.Provider value={value}>{children}</SelectedTickerContext.Provider>;
}

export function useSelectedTicker(): SelectedTickerState {
  return useContext(SelectedTickerContext);
}
