import styles from "./chat.module.css";

export default function ChatMessage({ role, text }: { role: "user" | "assistant"; text: string }) {
  // Plain text only: React escapes the string; CSS keeps line breaks and wraps long words.
  return (
    <div
      data-kind="message"
      data-role={role}
      className={`${styles.message} ${role === "user" ? styles.user : styles.assistant}`}
    >
      {text}
    </div>
  );
}
