import styles from "./chat.module.css";

interface Props {
  value: string;
  onChange: (v: string) => void;
  onSend: () => void;
  sending: boolean;
}

export default function ChatInput({ value, onChange, onSend, sending }: Props) {
  return (
    <div className={styles.inputRow}>
      <input
        type="text"
        aria-label="Message to the assistant"
        placeholder="Ask the assistant"
        className={styles.input}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          if (e.key !== "Enter") return;
          e.preventDefault();
          if (!e.shiftKey) onSend();
        }}
      />
      <button type="button" className={styles.send} disabled={sending} onClick={onSend}>
        Send
      </button>
    </div>
  );
}
