import { useEffect, useRef } from "react";
import ActionConfirmation from "./ActionConfirmation";
import ActionFailure from "./ActionFailure";
import ChatMessage from "./ChatMessage";
import styles from "./chat.module.css";
import type { ChatEntry } from "./types";

function list<T>(v: T[] | null | undefined): T[] {
  return Array.isArray(v) ? v : [];
}

function Actions({ entry }: { entry: ChatEntry }) {
  const a = entry.actions;
  if (!a) return null;
  const trades = list(a.trades_executed);
  const changes = list(a.watchlist_changes_applied);
  const errors = list(a.errors);
  if (trades.length + changes.length + errors.length === 0) return null;
  return (
    <div data-testid="ai-actions" className={styles.actions}>
      {trades.map((t, i) => (
        <ActionConfirmation key={`t${i}`} trade={t} />
      ))}
      {changes.map((w, i) => (
        <ActionConfirmation key={`w${i}`} watchlist={w} />
      ))}
      {errors.map((e, i) => (
        <ActionFailure key={`e${i}`} error={e} />
      ))}
    </div>
  );
}

export default function MessageList({ entries }: { entries: ChatEntry[] }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const el = ref.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [entries.length]);
  return (
    <div ref={ref} data-testid="ai-list" className={styles.list}>
      {entries.map((e) => (
        <div key={e.key} data-testid="ai-turn" data-role={e.role} className={styles.turn}>
          <span className={styles.roleLabel}>{e.role === "user" ? "You" : "Assistant"}</span>
          <ChatMessage role={e.role} text={e.content} />
          {e.role === "assistant" ? <Actions entry={e} /> : null}
        </div>
      ))}
    </div>
  );
}
