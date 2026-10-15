"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import {
  GENERIC_REQUEST_FAILURE,
  type ChatActions,
  type ChatEntry,
  type ChatEnvelope,
  type HistoryRow,
} from "./types";

export type HistoryStatus = "loading" | "loaded" | "failed";

function toEntries(rows: HistoryRow[]): ChatEntry[] {
  return rows.map((r) => ({
    key: `h${r.id}`,
    role: r.role,
    content: String(r.content ?? ""),
    actions: r.actions && typeof r.actions === "object" ? r.actions : null,
  }));
}

function isEnvelope(b: unknown): b is ChatEnvelope {
  return typeof b === "object" && b !== null && typeof (b as ChatEnvelope).message === "string";
}

export function useChat() {
  const [history, setHistory] = useState<ChatEntry[]>([]);
  const [local, setLocal] = useState<ChatEntry[]>([]);
  const [historyStatus, setHistoryStatus] = useState<HistoryStatus>("loading");
  const [loading, setLoading] = useState(false);
  const [requestError, setRequestError] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const inFlight = useRef(false);
  const seq = useRef(0);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await fetch("/api/chat");
        if (res.status !== 200) throw new Error("history");
        const rows = (await res.json()) as HistoryRow[];
        if (!Array.isArray(rows)) throw new Error("history");
        if (cancelled) return;
        setHistory(toEntries(rows));
        setHistoryStatus("loaded");
      } catch {
        if (!cancelled) setHistoryStatus("failed");
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const send = useCallback(async () => {
    const text = input;
    if (inFlight.current || text.trim() === "") return;
    inFlight.current = true;
    setLoading(true);
    setRequestError(null);
    try {
      const res = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: text }),
      });
      let body: unknown = null;
      try {
        body = await res.json();
      } catch {
        body = null;
      }
      if (res.status !== 200) {
        const err = (body as { error?: unknown } | null)?.error;
        setRequestError(typeof err === "string" ? err : GENERIC_REQUEST_FAILURE);
        return;
      }
      if (!isEnvelope(body)) {
        setRequestError(GENERIC_REQUEST_FAILURE);
        return;
      }
      const n = seq.current++;
      const actions: ChatActions = {
        trades_executed: body.trades_executed,
        watchlist_changes_applied: body.watchlist_changes_applied,
        errors: body.errors,
      };
      setLocal((prev) => [
        ...prev,
        { key: `l${n}u`, role: "user", content: text, actions: null },
        { key: `l${n}a`, role: "assistant", content: body.message, actions },
      ]);
      // Clear only if the box still holds what was sent; keep text typed while pending.
      setInput((cur) => (cur === text ? "" : cur));
    } catch {
      setRequestError(GENERIC_REQUEST_FAILURE);
    } finally {
      inFlight.current = false;
      setLoading(false);
    }
  }, [input]);

  return {
    entries: [...history, ...local],
    historyStatus,
    loading,
    requestError,
    input,
    setInput,
    send,
  };
}
