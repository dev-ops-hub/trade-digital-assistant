import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { expect, vi } from "vitest";
import ChatPanel from "../ChatPanel";
import type { ChatEnvelope } from "../types";

export const EMPTY = { trades_executed: [], watchlist_changes_applied: [], errors: [] };
export const envelope = (message: string, extra: Partial<ChatEnvelope> = {}): ChatEnvelope => ({
  message,
  ...EMPTY,
  ...extra,
});

export function json(status: number, body: unknown): Response {
  return new Response(typeof body === "string" ? body : JSON.stringify(body), { status });
}

export function deferred<T>() {
  let resolve!: (v: T) => void;
  const promise = new Promise<T>((r) => (resolve = r));
  return { promise, resolve };
}

type Reply = Response | Error | Promise<Response>;
export interface Net {
  fn: ReturnType<typeof vi.fn>;
  posts: () => Array<{ url: string; body: string }>;
  urls: () => string[];
}

/** get/post may be a reply or a function returning a reply (evaluated per call). */
export function mockNet(get: Reply | (() => Reply), post?: Reply | (() => Reply)): Net {
  const fn = vi.fn(async (input: string, init?: { method?: string }) => {
    const method = init?.method ?? "GET";
    const h = method === "POST" ? post : get;
    if (h === undefined) throw new Error(`unexpected ${method} ${input}`);
    const r = typeof h === "function" ? h() : h;
    if (r instanceof Error) throw r;
    return r;
  });
  vi.stubGlobal("fetch", fn);
  return {
    fn,
    urls: () => fn.mock.calls.map((c) => `${(c[1] as { method?: string } | undefined)?.method ?? "GET"} ${c[0]}`),
    posts: () =>
      fn.mock.calls
        .filter((c) => (c[1] as { method?: string } | undefined)?.method === "POST")
        .map((c) => ({ url: String(c[0]), body: String((c[1] as { body?: string }).body) })),
  };
}

export const input = () => screen.getByLabelText("Message to the assistant") as HTMLInputElement;
export const sendButton = () => screen.getByRole("button", { name: "Send" });

export function type(text: string) {
  fireEvent.change(input(), { target: { value: text } });
}

export async function renderPanel() {
  const r = render(<ChatPanel />);
  await waitFor(() => expect(screen.queryByTestId("ai-empty") || screen.queryByTestId("ai-list") || screen.queryByTestId("ai-history-failure")).not.toBeNull());
  return r;
}

export async function sendText(text: string) {
  type(text);
  fireEvent.click(sendButton());
}

export const kinds = (kind: string, root: ParentNode = document) =>
  Array.from(root.querySelectorAll(`[data-kind="${kind}"]`)) as HTMLElement[];
