export const DISCLAIMER_TEXT =
  "Simulated trading: all money, prices, and trades are simulated. This is not financial advice.";

/** Static strip pinned to the viewport bottom; no state, no requests, no dismiss control. */
export default function Disclaimer() {
  return (
    <footer
      data-testid="disclaimer"
      className="fixed bottom-0 inset-x-0 z-10 bg-base-200 border-t border-base-300 px-4 py-2 text-xs leading-4 text-base-content/70"
    >
      {DISCLAIMER_TEXT}
    </footer>
  );
}
