import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { afterEach, describe, expect, it, vi } from "vitest";
import ChatPanel from "../ChatPanel";
import styles from "../chat.module.css";
import { GENERIC_REQUEST_FAILURE, HISTORY_LOAD_FAILURE, NOT_SAVED_LABEL } from "../types";
import { envelopes, INSUFFICIENT_CASH } from "./fixtures";
import {
  deferred,
  envelope,
  input,
  json,
  kinds,
  mockNet,
  renderPanel,
  sendButton,
  sendText,
  type,
} from "./helpers";

afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.unstubAllGlobals();
});

const assistantMsgs = () => kinds("message").filter((e) => e.dataset.role === "assistant");
const loading = () => screen.queryByRole("status", { name: "Waiting for the assistant" });

async function sendAndSettle(reply: unknown, text = "go") {
  const net = mockNet(json(200, []), json(200, reply));
  await renderPanel();
  await sendText(text);
  await waitFor(() => expect(loading()).toBeNull());
  await screen.findAllByTestId("ai-turn");
  return net;
}

const persist = envelope("saved?", {
  trades_executed: [{ ticker: "AAPL", side: "buy", quantity: 1, price: 190 }],
  errors: [{ type: "persistence", error: "Could not save the conversation" }],
});

describe("ChatPanel", () => {
  it("TC-8.1 sends only {message} and shows the loading indicator with no reply content", async () => {
    const net = mockNet(json(200, []), new Promise<Response>(() => {}));
    await renderPanel();
    await sendText("How am I doing?");
    expect(net.posts()).toHaveLength(1);
    expect(net.posts()[0].url).toBe("/api/chat");
    expect(JSON.parse(net.posts()[0].body)).toEqual({ message: "How am I doing?" });
    expect(loading()).toBeInTheDocument();
    expect(assistantMsgs()).toHaveLength(0);
  });

  it("TC-8.2 resolves: loading gone, user then assistant, input cleared, one POST", async () => {
    const d = deferred<Response>();
    const net = mockNet(json(200, []), d.promise);
    await renderPanel();
    await sendText("How am I doing?");
    await act(async () => d.resolve(json(200, envelope("Hi"))));
    await waitFor(() => expect(loading()).toBeNull());
    expect(kinds("message").map((e) => e.textContent)).toEqual(["How am I doing?", "Hi"]);
    expect(input().value).toBe("");
    expect(net.posts()).toHaveLength(1);
  });

  it("TC-8.2b text typed while the request is pending survives a successful send", async () => {
    const d = deferred<Response>();
    mockNet(json(200, []), d.promise);
    await renderPanel();
    await sendText("first");
    type("second draft");
    await act(async () => d.resolve(json(200, envelope("Hi"))));
    await waitFor(() => expect(loading()).toBeNull());
    expect(kinds("message").map((e) => e.textContent)).toEqual(["first", "Hi"]);
    expect(input().value).toBe("second draft");
  });

  it("TC-8.3 renders the message as literal plain text", async () => {
    const msg = "<b>x</b>\nline2 " + "A".repeat(500);
    await sendAndSettle(envelope(msg));
    expect(assistantMsgs()[0].textContent).toBe(msg);
    expect(document.querySelector("b")).toBeNull();
  });

  it("TC-8.4 history renders in order with actions, on every mount", async () => {
    const rows = [
      { id: 1, role: "user", content: "q1", actions: null, created_at: "t" },
      {
        id: 2,
        role: "assistant",
        content: "a1",
        actions: {
          trades_executed: [{ ticker: "AAPL", side: "buy", quantity: 1, price: 190 }],
          watchlist_changes_applied: [],
          errors: [{ type: "trade", ticker: "TSLA", side: "sell", quantity: 1, error: "nope" }],
        },
        created_at: "t",
      },
      { id: 3, role: "user", content: "q2", actions: null, created_at: "t" },
      { id: 4, role: "assistant", content: "a2", actions: null, created_at: "t" },
    ];
    mockNet(() => json(200, rows));
    for (let i = 0; i < 2; i++) {
      const { unmount } = render(<ChatPanel />);
      await screen.findByText("a2");
      expect(kinds("message").map((e) => e.textContent)).toEqual(["q1", "a1", "q2", "a2"]);
      const turns = screen.getAllByTestId("ai-turn");
      expect(kinds("confirmation", turns[1])).toHaveLength(1);
      expect(kinds("failure", turns[1])).toHaveLength(1);
      expect(kinds("confirmation", turns[3])).toHaveLength(0);
      expect(kinds("failure", turns[3])).toHaveLength(0);
      unmount();
    }
  });

  it.each([
    [400, "Message must not be empty"],
    [500, "Internal error"],
    [502, "The AI assistant is unavailable right now. Please try again."],
  ])("TC-8.5 %i shows the body error verbatim and keeps the text", async (status, text) => {
    mockNet(json(200, []), json(status, { error: text }));
    await renderPanel();
    await sendText("hello");
    const alert = await screen.findByRole("alert");
    expect(alert.textContent).toBe(text);
    expect(loading()).toBeNull();
    expect(input().value).toBe("hello");
    expect(kinds("message")).toHaveLength(0);
  });

  it("TC-8.6 resending clears the failure at once and then shows the turn", async () => {
    const d = deferred<Response>();
    let n = 0;
    const net = mockNet(json(200, []), () =>
      n++ === 0 ? json(502, { error: "down" }) : (d.promise as unknown as Response),
    );
    await renderPanel();
    await sendText("hello");
    await screen.findByRole("alert");
    fireEvent.click(sendButton());
    await waitFor(() => expect(screen.queryByRole("alert")).toBeNull());
    expect(loading()).toBeInTheDocument();
    expect(JSON.parse(net.posts()[1].body)).toEqual({ message: "hello" });
    await act(async () => d.resolve(json(200, envelope("ok"))));
    await screen.findByText("ok");
  });

  it("TC-8.7 a trade confirmation is inline: no dialog, only GET and POST /api/chat", async () => {
    const net = await sendAndSettle(
      envelope("ok", { trades_executed: [{ ticker: "AAPL", side: "buy", quantity: 10, price: 190 }] }),
    );
    const c = kinds("confirmation");
    expect(c).toHaveLength(1);
    expect(c[0]).toHaveTextContent(/bought/i);
    expect(c[0].dataset.side).toBe("buy");
    expect(c[0]).toHaveTextContent("10");
    expect(c[0]).toHaveTextContent("AAPL");
    expect(c[0]).toHaveTextContent("190.00");
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.queryByRole("alertdialog")).toBeNull();
    expect(net.urls()).toEqual(["GET /api/chat", "POST /api/chat"]);
  });

  it("TC-8.7 a watchlist add makes no other request either; ChatPanel takes no props", async () => {
    const net = await sendAndSettle(
      envelope("ok", { watchlist_changes_applied: [{ ticker: "PYPL", action: "add" }] }),
    );
    expect(net.urls()).toEqual(["GET /api/chat", "POST /api/chat"]);
    expect(ChatPanel.length).toBe(0);
  });

  it("TC-8.8 message stays verbatim next to the rejection notice", async () => {
    await sendAndSettle(
      envelope("Done, I bought 1000000 AAPL", {
        errors: [{ type: "trade", ticker: "AAPL", side: "buy", quantity: 1000000, error: INSUFFICIENT_CASH }],
      }),
    );
    expect(assistantMsgs()[0].textContent).toBe("Done, I bought 1000000 AAPL");
    const f = kinds("failure");
    expect(f).toHaveLength(1);
    expect(f[0]).toHaveTextContent(/buy/i);
    expect(f[0]).toHaveTextContent("1000000");
    expect(f[0]).toHaveTextContent("AAPL");
    expect(f[0]).toHaveTextContent(INSUFFICIENT_CASH);
  });

  it("TC-8.9 executed, rejected, executed: three separate elements", async () => {
    await sendAndSettle(
      envelope("m", {
        trades_executed: [
          { ticker: "AAPL", side: "buy", quantity: 5, price: 190 },
          { ticker: "MSFT", side: "buy", quantity: 2, price: 400 },
        ],
        errors: [{ type: "trade", ticker: "TSLA", side: "sell", quantity: 1, error: "no shares" }],
      }),
    );
    const c = kinds("confirmation");
    expect(c.map((e) => /AAPL|MSFT/.exec(e.textContent ?? "")?.[0])).toEqual(["AAPL", "MSFT"]);
    const f = kinds("failure");
    expect(f).toHaveLength(1);
    expect(f[0]).toHaveTextContent("TSLA");
    expect(screen.getByTestId("ai-actions").children).toHaveLength(3);
  });

  it("TC-8.10 watchlist add confirmation", async () => {
    await sendAndSettle(envelope("m", { watchlist_changes_applied: [{ ticker: "PYPL", action: "add" }] }));
    const c = kinds("confirmation");
    expect(c).toHaveLength(1);
    expect(c[0]).toHaveTextContent(/added PYPL/i);
  });

  it("TC-8.11 an add of an already-present ticker is an ordinary confirmation", async () => {
    await sendAndSettle(envelope("m", { watchlist_changes_applied: [{ ticker: "AAPL", action: "add" }] }));
    expect(kinds("confirmation")).toHaveLength(1);
    expect(kinds("failure")).toHaveLength(0);
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("TC-8.12 watchlist error is a failure notice with verbatim text", async () => {
    const error = "Ticker 'ZZZZ' not found on watchlist";
    await sendAndSettle(envelope("m", { errors: [{ type: "watchlist", ticker: "ZZZZ", action: "remove", error }] }));
    const f = kinds("failure");
    expect(f).toHaveLength(1);
    expect(f[0]).toHaveTextContent("ZZZZ");
    expect(f[0]).toHaveTextContent(/remove/i);
    expect(f[0]).toHaveTextContent(error);
    expect(kinds("confirmation")).toHaveLength(0);
  });

  it("TC-8.13 message and confirmations are separate nodes", async () => {
    await sendAndSettle(
      envelope("the message", {
        trades_executed: [{ ticker: "AAPL", side: "buy", quantity: 1, price: 1 }],
        watchlist_changes_applied: [{ ticker: "PYPL", action: "add" }],
      }),
    );
    const m = assistantMsgs()[0];
    const c = kinds("confirmation");
    expect(c).toHaveLength(2);
    expect(new Set([m, ...c]).size).toBe(3);
    for (const e of c) expect(m.textContent).not.toContain(e.textContent ?? "x");
  });

  it("TC-8.14 failure carries a label and a distinct class", async () => {
    await sendAndSettle(
      envelope("m", {
        trades_executed: [{ ticker: "AAPL", side: "buy", quantity: 1, price: 1 }],
        errors: [{ type: "trade", ticker: "MSFT", side: "buy", quantity: 1, error: "x" }],
      }),
    );
    const f = kinds("failure")[0];
    expect(f).toHaveTextContent("Failed");
    expect(f.className).not.toBe(kinds("confirmation")[0].className);
    expect(f.className).not.toBe(assistantMsgs()[0].className);
    expect(styles.failure).not.toBe(styles.confirmation);
  });

  it("TC-8.15 a long message is one element and three notices follow", async () => {
    const msg = "M".repeat(400);
    await sendAndSettle(
      envelope(msg, {
        errors: [
          { type: "trade", ticker: "A", side: "buy", quantity: 1, error: "e1" },
          { type: "watchlist", ticker: "B", action: "add", error: "e2" },
          { type: "trade", ticker: "C", side: "sell", quantity: 1, error: "e3" },
        ],
      }),
    );
    const m = assistantMsgs()[0];
    expect(m.textContent).toBe(msg);
    const f = kinds("failure");
    expect(f).toHaveLength(3);
    for (const n of f) expect(m.compareDocumentPosition(n) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(m.textContent).not.toContain("e1");
  });

  it("TC-8.16 pending forever: still loading after ten minutes, no alert", async () => {
    mockNet(json(200, []), new Promise<Response>(() => {}));
    await renderPanel();
    vi.useFakeTimers();
    await sendText("hi");
    await act(async () => {
      await vi.advanceTimersByTimeAsync(600000);
    });
    expect(loading()).toBeInTheDocument();
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("TC-8.17 persistence error shows not-saved after the confirmation", async () => {
    await sendAndSettle(persist);
    const c = kinds("confirmation")[0];
    const f = kinds("failure")[0];
    expect(c.compareDocumentPosition(f) & Node.DOCUMENT_POSITION_FOLLOWING).toBeTruthy();
    expect(f).toHaveTextContent(NOT_SAVED_LABEL);
    expect(f).toHaveTextContent("Could not save the conversation");
    expect(assistantMsgs()[0].textContent).toBe("saved?");
  });

  it("TC-8.18 the unsaved turn is gone after a remount", async () => {
    await sendAndSettle(persist);
    cleanup();
    mockNet(json(200, []));
    render(<ChatPanel />);
    await screen.findByTestId("ai-empty");
    expect(kinds("message")).toHaveLength(0);
  });

  it("TC-8.19 empty and blank input sends nothing", async () => {
    const net = mockNet(json(200, []), json(200, envelope("x")));
    await renderPanel();
    for (const v of ["", "   "]) {
      type(v);
      fireEvent.click(sendButton());
      fireEvent.keyDown(input(), { key: "Enter" });
    }
    expect(net.posts()).toHaveLength(0);
    expect(screen.queryByRole("alert")).toBeNull();
  });

  it("TC-8.20 double click and Enter make one request", async () => {
    const net = mockNet(json(200, []), new Promise<Response>(() => {}));
    await renderPanel();
    type("hi");
    fireEvent.click(sendButton());
    fireEvent.click(sendButton());
    fireEvent.keyDown(input(), { key: "Enter" });
    expect(net.posts()).toHaveLength(1);
    expect(sendButton()).toBeDisabled();
  });

  it("TC-8.21 non-JSON 500 and a rejected fetch show the generic text", async () => {
    mockNet(json(200, []), json(500, "<html>"));
    await renderPanel();
    await sendText("keep");
    expect(await screen.findByRole("alert")).toHaveTextContent(GENERIC_REQUEST_FAILURE);
    expect(input().value).toBe("keep");
    cleanup();
    mockNet(json(200, []), new Error("network"));
    await renderPanel();
    await sendText("keep2");
    expect(await screen.findByRole("alert")).toHaveTextContent(GENERIC_REQUEST_FAILURE);
    expect(input().value).toBe("keep2");
  });

  it("TC-8.22 history failure shows a notice and sending still works", async () => {
    mockNet(json(500, { error: "x" }), json(200, envelope("hello back")));
    render(<ChatPanel />);
    expect(await screen.findByText(HISTORY_LOAD_FAILURE)).toBeInTheDocument();
    expect(screen.queryByTestId("ai-empty")).toBeNull();
    await sendText("hey");
    await screen.findByText("hello back");
  });

  it("TC-8.23 collapse keeps the in-flight request; expand shows the reply", async () => {
    const d = deferred<Response>();
    mockNet(json(200, []), d.promise);
    await renderPanel();
    const toggle = screen.getByRole("button", { name: /collapse chat panel/i });
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    await sendText("hi");
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "false");
    expect(screen.queryByText("hi")).toBeNull();
    expect(screen.queryByTestId("ai-list")).toBeNull();
    await act(async () => d.resolve(json(200, envelope("reply"))));
    expect(screen.queryByText("reply")).toBeNull();
    fireEvent.click(toggle);
    expect(toggle).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText("reply")).toBeInTheDocument();
  });

  it.each([
    ["generic reply", envelope("Sorry, I couldn't process that — try rephrasing")],
    ["null list", { message: "only me", trades_executed: null, watchlist_changes_applied: [], errors: [] }],
  ])("TC-8.24 %s renders the message alone", async (_n, reply) => {
    await sendAndSettle(reply);
    expect(assistantMsgs()).toHaveLength(1);
    expect(kinds("confirmation")).toHaveLength(0);
    expect(kinds("failure")).toHaveLength(0);
    expect(screen.queryByTestId("ai-actions")).toBeNull();
  });

  it("TC-8.25 an unknown error type is still a failure notice", async () => {
    await sendAndSettle(
      envelope("m", {
        errors: [
          { type: "mystery", error: "boom" },
          { type: "trade", ticker: "AAPL", side: "buy", quantity: 1, error: "x" },
        ],
      }),
    );
    const f = kinds("failure");
    expect(f).toHaveLength(2);
    expect(f[0]).toHaveTextContent("boom");
  });

  it("TC-8.26 fractional values: price to two decimals, quantity as received", async () => {
    await sendAndSettle(
      envelope("m", {
        trades_executed: [{ ticker: "AAPL", side: "buy", quantity: 2.5, price: 190.123 }],
        errors: [{ type: "trade", ticker: "AAPL", side: "sell", quantity: 1, error: "no" }],
      }),
    );
    expect(kinds("confirmation")[0]).toHaveTextContent("2.5 AAPL @ $190.12");
    expect(kinds("failure")).toHaveLength(1);
  });

  it("TC-8.28 copy constants and the honest-framing denylist", async () => {
    expect(HISTORY_LOAD_FAILURE).toBe("Could not load chat history.");
    expect(GENERIC_REQUEST_FAILURE).toBe("Request failed. Please try again.");
    expect(NOT_SAVED_LABEL).toBe("This turn was not saved");
    const texts: string[] = [HISTORY_LOAD_FAILURE, GENERIC_REQUEST_FAILURE, NOT_SAVED_LABEL];
    const collect = () => {
      const panel = screen.getByTestId("ai-panel");
      texts.push(panel.textContent ?? "");
      panel.querySelectorAll("[aria-label],[placeholder]").forEach((e) => {
        texts.push(e.getAttribute("aria-label") ?? "", e.getAttribute("placeholder") ?? "");
      });
    };
    mockNet(json(200, []), json(502, { error: "down" }));
    await renderPanel();
    collect();
    await sendText("x");
    await screen.findByRole("alert");
    collect();
    cleanup();
    mockNet(json(500, {}), json(200, persist));
    render(<ChatPanel />);
    await screen.findByText(HISTORY_LOAD_FAILURE);
    collect();
    await sendText("y");
    await screen.findByText(/This turn was not saved/);
    collect();
    const deny = /financial advice|real money|invest/i;
    for (const t of texts) {
      const rest = t.replace(/not financial advice/gi, "").replace(/no real money/gi, "");
      expect(rest, t).not.toMatch(deny);
    }
  });

  it.each(Object.entries(envelopes))("TC-8.29 fixture %s", async (name, env) => {
    await sendAndSettle(env);
    expect(assistantMsgs()).toHaveLength(1);
    expect(assistantMsgs()[0].textContent).toBe(env.message);
    const expected: Record<string, [number, number]> = {
      message_only: [0, 0],
      trades: [1, 0],
      watchlist_changes: [1, 0],
      combination: [3, 0],
      malformed: [0, 0],
      overdraw: [0, 1],
    };
    expect([kinds("confirmation").length, kinds("failure").length]).toEqual(expected[name]);
    if (name === "combination") {
      const c = kinds("confirmation").map((e) => e.textContent);
      expect(c[0]).toContain("AAPL");
      expect(c[1]).toContain("MSFT");
      expect(c[2]).toContain("PYPL");
    }
    if (name === "trades") expect(kinds("confirmation")[0]).toHaveTextContent("10 AAPL @ $190.00");
    if (name === "overdraw") {
      expect(kinds("failure")[0]).toHaveTextContent("Buy 1000000 AAPL failed");
      expect(kinds("failure")[0]).toHaveTextContent(INSUFFICIENT_CASH);
    }
    if (["message_only", "malformed"].includes(name)) expect(screen.queryByTestId("ai-actions")).toBeNull();
  });

  it("TC-8.30 layout class and CSS text", async () => {
    mockNet(json(200, []));
    await renderPanel();
    expect(screen.getByTestId("ai-panel").classList.contains(styles.panel)).toBe(true);
    const css = readFileSync(join(__dirname, "..", "chat.module.css"), "utf8");
    const block = /\.panel\s*\{([^}]*)\}/.exec(css);
    expect(block).not.toBeNull();
    expect(block![1]).toMatch(/position:\s*fixed/);
    for (const m of css.matchAll(/(?:^|[\s;{])(?:min-)?width:\s*([^;]+);/g)) {
      for (const px of m[1].matchAll(/(\d+(?:\.\d+)?)px/g)) expect(Number(px[1])).toBeLessThanOrEqual(768);
    }
  });

  it("TC-8.31 late history merges before the local turn, no duplicates", async () => {
    const hist = deferred<Response>();
    mockNet(() => hist.promise as unknown as Response, json(200, envelope("ok")));
    render(<ChatPanel />);
    await sendText("hi");
    await screen.findByText("ok");
    await act(async () =>
      hist.resolve(
        json(200, [
          { id: 1, role: "user", content: "old q", actions: null, created_at: "t" },
          { id: 2, role: "assistant", content: "old a", actions: null, created_at: "t" },
        ]),
      ),
    );
    await screen.findByText("old q");
    expect(kinds("message").map((e) => e.textContent)).toEqual(["old q", "old a", "hi", "ok"]);
    expect(loading()).toBeNull();
  });

  it("TC-8.32 sent as typed; Shift+Enter does not send", async () => {
    const net = mockNet(json(200, []), json(200, envelope("ok")));
    await renderPanel();
    await sendText("  hello  ");
    await screen.findByText("ok");
    expect(net.posts()[0].body).toBe('{"message":"  hello  "}');
    cleanup();
    const net2 = mockNet(json(200, []), json(200, envelope("ok")));
    await renderPanel();
    type("a");
    fireEvent.keyDown(input(), { key: "Enter", shiftKey: true });
    expect(net2.posts()).toHaveLength(0);
    expect(input().value).toBe("a");
    fireEvent.keyDown(input(), { key: "Enter" });
    expect(net2.posts()).toHaveLength(1);
  });

  it("EC-8.1 empty history shows the empty-state prompt and an enabled input", async () => {
    mockNet(json(200, []));
    await renderPanel();
    expect(screen.getByTestId("ai-empty")).toBeInTheDocument();
    expect(input()).toBeEnabled();
    expect(within(screen.getByTestId("ai-panel")).getByRole("heading")).toBeInTheDocument();
  });
});
