"use client";

import { useState } from "react";
import ChatInput from "./ChatInput";
import MessageList from "./MessageList";
import styles from "./chat.module.css";
import { HISTORY_LOAD_FAILURE } from "./types";
import { useChat } from "./useChat";

export default function ChatPanel() {
  const chat = useChat();
  const [expanded, setExpanded] = useState(true);
  const empty = chat.historyStatus === "loaded" && chat.entries.length === 0;

  return (
    <aside
      aria-label="AI chat"
      data-testid="ai-panel"
      className={`${styles.panel} ${expanded ? "" : styles.collapsed}`}
    >
      <div className={styles.header}>
        {expanded ? <h2 className={styles.title}>AI assistant</h2> : null}
        <button
          type="button"
          className={styles.toggle}
          aria-expanded={expanded}
          aria-label={expanded ? "Collapse chat panel" : "Expand chat panel"}
          onClick={() => setExpanded((v) => !v)}
        >
          {expanded ? "Hide" : "Chat"}
        </button>
      </div>
      {expanded ? (
        <>
          {chat.historyStatus === "failed" ? (
            <div data-testid="ai-history-failure" className={styles.notice}>
              {HISTORY_LOAD_FAILURE}
            </div>
          ) : null}
          {empty ? (
            <p data-testid="ai-empty" className={styles.empty}>
              Ask about your simulated portfolio, or tell the assistant what to do.
            </p>
          ) : (
            <MessageList entries={chat.entries} />
          )}
          {chat.loading ? (
            <div role="status" aria-label="Waiting for the assistant" className={styles.loading}>
              Thinking...
            </div>
          ) : null}
          {chat.requestError !== null ? (
            <div role="alert" data-kind="failure" className={styles.requestFailure}>
              {chat.requestError}
            </div>
          ) : null}
          <ChatInput
            value={chat.input}
            onChange={chat.setInput}
            onSend={chat.send}
            sending={chat.loading}
          />
          <p className={styles.note}>Simulated trades only. Not financial advice.</p>
        </>
      ) : null}
    </aside>
  );
}
