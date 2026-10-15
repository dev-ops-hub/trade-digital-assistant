import styles from "./chat.module.css";
import { NOT_SAVED_LABEL, type ChatError } from "./types";

function cap(s: string): string {
  return s.charAt(0).toUpperCase() + s.slice(1);
}

export function failureText(e: ChatError): { label: string; text: string } {
  const error = typeof e.error === "string" ? e.error : "";
  if (e.type === "persistence") {
    return { label: NOT_SAVED_LABEL, text: `: ${error}` };
  }
  if (e.type === "trade" && e.ticker) {
    return { label: "Failed", text: ` ${cap(String(e.side ?? ""))} ${e.quantity ?? ""} ${e.ticker} failed: ${error}` };
  }
  if (e.type === "watchlist" && e.ticker) {
    return { label: "Failed", text: ` ${cap(String(e.action ?? ""))} ${e.ticker} failed: ${error}` };
  }
  return { label: "Failed", text: ` ${error}` };
}

export default function ActionFailure({ error }: { error: ChatError }) {
  const { label, text } = failureText(error);
  return (
    <div data-kind="failure" className={styles.failure}>
      <strong className={styles.failureLabel}>{label}</strong>
      <span>{text}</span>
    </div>
  );
}
