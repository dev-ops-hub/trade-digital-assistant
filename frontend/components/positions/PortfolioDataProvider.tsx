"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";

export const POSITIONS_POLL_MS = 2000;
const PORTFOLIO_URL = "/api/portfolio";

export interface PortfolioPosition {
  ticker: string;
  quantity: number;
  avg_cost: number;
  /** Absent when the backend has no cached quote (FR-6.41). */
  current_price?: number;
  unrealized_pnl?: number;
}

export interface PortfolioData {
  cash_balance: number;
  total_value: number;
  positions: PortfolioPosition[];
}

export interface PortfolioDataState {
  data: PortfolioData | null;
  refresh: () => Promise<void>;
  tradeCount: number;
  notifyTrade: () => void;
}

const isNum = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/** A whole, well-formed response or null: a partial picture is never rendered. */
function parsePortfolio(raw: unknown): PortfolioData | null {
  if (typeof raw !== "object" || raw === null) return null;
  const r = raw as Record<string, unknown>;
  if (!isNum(r.cash_balance) || !isNum(r.total_value) || !Array.isArray(r.positions)) return null;
  const positions: PortfolioPosition[] = [];
  for (const el of r.positions) {
    if (typeof el !== "object" || el === null) return null;
    const p = el as Record<string, unknown>;
    if (typeof p.ticker !== "string" || !isNum(p.quantity) || !isNum(p.avg_cost)) return null;
    const pos: PortfolioPosition = { ticker: p.ticker, quantity: p.quantity, avg_cost: p.avg_cost };
    if (isNum(p.current_price)) pos.current_price = p.current_price;
    if (isNum(p.unrealized_pnl)) pos.unrealized_pnl = p.unrealized_pnl;
    positions.push(pos);
  }
  return { cash_balance: r.cash_balance, total_value: r.total_value, positions };
}

const PortfolioDataContext = createContext<PortfolioDataState | null>(null);

export function PortfolioDataProvider({ children }: { children: ReactNode }) {
  const [data, setData] = useState<PortfolioData | null>(null);
  const [tradeCount, setTradeCount] = useState(0);
  const alive = useRef(false);
  const issued = useRef(0);
  const applied = useRef(0);

  const refresh = useCallback(async () => {
    // Apply a response only if no response from a later-issued request was applied already.
    const seq = ++issued.current;
    try {
      const res = await fetch(PORTFOLIO_URL, { cache: "no-store" });
      if (!res.ok) return;
      const parsed = parsePortfolio(await res.json());
      if (parsed === null || !alive.current || seq < applied.current) return;
      applied.current = seq;
      setData(parsed);
    } catch {
      // keep the last good data; polling continues
    }
  }, []);

  const notifyTrade = useCallback(() => {
    if (!alive.current) return;
    setTradeCount((c) => c + 1);
    void refresh();
  }, [refresh]);

  useEffect(() => {
    alive.current = true;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data load on mount
    void refresh();
    const id = setInterval(() => void refresh(), POSITIONS_POLL_MS);
    return () => {
      alive.current = false;
      clearInterval(id);
    };
  }, [refresh]);

  const value = useMemo<PortfolioDataState>(
    () => ({ data, refresh, tradeCount, notifyTrade }),
    [data, refresh, tradeCount, notifyTrade],
  );
  return <PortfolioDataContext.Provider value={value}>{children}</PortfolioDataContext.Provider>;
}

export function usePortfolioData(): PortfolioDataState {
  const ctx = useContext(PortfolioDataContext);
  if (ctx === null) throw new Error("usePortfolioData must be used inside PortfolioDataProvider");
  return ctx;
}
