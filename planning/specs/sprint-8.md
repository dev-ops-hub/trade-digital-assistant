# Spec: Sprint 8 — AI Chat Frontend

**Track:** default  **Stories:** US-17, US-18, US-19, US-20 (EP-4)  **Status:** ready
**Sources:** `planning/product-req-document(PRD).md` §5 (EP-4), §6 (FR-5, FR-22, FR-24, FR-25, FR-26, FR-27, FR-28, FR-34, EC-12..EC-15), §7 (NFR-8, NFR-14), §10 (R2); `agent-docs/idea.md` §2 (AI chat panel), §8, §9, §10, §12; `planning/sprint.md` Sprint 8; `planning/specs/sprint-7.md` (envelope and endpoint shapes); `planning/specs/sprint-5.md` (test tooling, stream provider); constitution v1.0.0
**Depends on:** Sprint 7 (`POST /api/chat`, `GET /api/chat`, the envelope `{message, trades_executed[], watchlist_changes_applied[], errors[]}`, the 400 and 502 error bodies), Sprint 6 (the app shell; `planning/specs/sprint-6.md` puts the chat panel out of scope and has no chat mount in its Touches, so this spec depends on none of its contents; the mount is owned here, D5), Sprint 5 (Vitest + React Testing Library tooling, jsdom setup, reused not re-created; and the `frontend/app/page.tsx` wiring that this sprint extends by one `ChatPanel` mount), and Sprint 6's edit of `frontend/app/page.tsx` (`planning/specs/sprint-6.md` D8: providers plus `MainChart`, `Heatmap`, `PositionsTable`, `TradeBar`, `PnlChart`, `Disclaimer`), on top of which the mount is added without changing it
**Touches:** `frontend/components/chat/**`, `frontend/app/page.tsx` (mounting `ChatPanel` only, user-approved 2026-10-10)

<!-- Status is "ready" only when section 9 has no open Q or C. -->

## 1. User scenarios

**Primary flow (US-17, the trader asks the AI).** The trader opens the app and sees the AI chat panel, a docked sidebar that can be collapsed. Earlier conversation reappears, oldest first, after a page load or refresh. The trader types a question about the portfolio and sends it. A loading indicator shows until the complete answer arrives (the answer is never streamed). The assistant's words appear exactly as written.

**Alternate flow (US-18, US-19, the AI acts).** The trader writes "buy 10 AAPL and add PYPL to my watchlist". With no confirmation dialog, the answer shows the assistant's words, then one confirmation for each trade that executed and one for each watchlist change that was applied, all visually distinct from the assistant's words. Adding a ticker that is already on the watchlist shows as a normal applied change.

**Alternate flow (US-20, honest failures).** One action of a turn is rejected (overspend, selling shares not owned, removing a ticker that is not on the watchlist). It appears as its own failure notice, in a style different from both the assistant's words and the confirmations. The assistant's words are still shown in full, even when they claim success for something that failed (accepted risk R2): the panel neither reconciles nor hides either. The other actions of the turn are shown independently.

**Alternate flow (request fails).** The request itself fails (empty message rejected, assistant unavailable, server error, network down). The panel shows a failure state with the server's error text, and the trader's typed text stays in the input so it can be sent again.

**Alternate flow (turn not saved).** The trade or watchlist change executed but the conversation could not be saved. The response carries a persistence error; the panel shows a failure notice saying the turn was not saved, next to the confirmations of what did execute.

## 2. Functional requirements

Retired ID: FR-8.20 (the provisional `onTurnComplete` hook) was dropped by user decision 2026-10-10 (D6); the ID is not reused. Plan-ID to spec-ID mapping (the plan's S8 IDs differ in meaning from some spec IDs): plan FR-8.9 (distinct confirmation/failure rendering) = spec FR-8.11; plan FR-8.10 (render only after the complete response) = spec FR-8.2; plan NFR-8.2 (prompt rendering, no numeric latency target) = spec FR-8.2 (spec NFR-8.2 is plain-text rendering). Spec FR-8.9 and FR-8.10 are the trade failure notice and trade confirmation rows. Other plan IDs keep their number.

| ID | Requirement | Source |
|---|---|---|
| FR-8.1 | On send, the chat panel MUST submit `POST /api/chat` with the JSON body `{"message": "<text typed>"}` and nothing else; it MUST NOT build or send portfolio context, history or any trade data (the backend assembles context) | PRD FR-22 (consumption); US-17/1; FR-8.1 (plan) |
| FR-8.2 | From the moment a message is submitted until the complete response (success or failure) returns, the panel MUST show a loading indicator and MUST NOT render partial or streamed content; it MUST NOT apply a numeric timeout of its own | PRD FR-27, NFR-3 (qualitative, no numeric target); US-17/1; US-20/4; FR-8.2, FR-8.10, NFR-8.2 (plan) |
| FR-8.3 | On mount the panel MUST request `GET /api/chat` and render the returned messages oldest first (the API order), each with its role; an assistant message whose `actions` is an object MUST render its `trades_executed`, `watchlist_changes_applied` and `errors` entries with the same components, order and styling as a live turn; a user message (`actions` null) renders text only | PRD FR-28; US-17/2; FR-8.3 (plan); idea.md §7 (actions stored so the UI renders a turn from one row) |
| FR-8.4 | For an assistant reply the panel MUST render, as separate visual elements, the `message` text and then each `trades_executed[]` entry as a confirmation and each `errors[]` entry as a failure notice, and MUST render `message` exactly as received (no edit, no truncation, no merging with confirmations or notices) even when `errors[]` is non-empty | PRD FR-25, R2; US-18/2; US-20/3; FR-8.4 (plan) |
| FR-8.5 | The panel MUST NOT show a confirmation, cancel or approval dialog before or after an AI action, and MUST NOT itself call any trade or watchlist endpoint; confirmations and failures are rendered only from the envelope the backend returned | PRD FR-6, FR-24; US-18/1; FR-8.5 (plan); Constitution II |
| FR-8.6 | Each `watchlist_changes_applied[]` entry `{ticker, action}` MUST render inline as a confirmation that names the action (`add` or `remove`) and the ticker | PRD FR-24; US-19/1; FR-8.6 (plan) |
| FR-8.7 | A watchlist `add` for a ticker already on the watchlist reaches the panel as an ordinary `watchlist_changes_applied` entry (the backend returns it as applied, Sprint 7 FR-7.18); the panel MUST render it with the confirmation style, with no error styling and no distinction from a first-time add | PRD FR-5; US-19/2; FR-8.7 (plan); sprint-7.md FR-7.18 |
| FR-8.8 | An `errors[]` entry of `type` `"watchlist"` (for example a remove of a ticker not on the watchlist) MUST render as a failure notice that names the action and ticker and shows the entry's `error` text verbatim, in the failure style and not in the confirmation style | PRD FR-34; US-19/3; FR-8.8 (plan) |
| FR-8.9 | An `errors[]` entry of `type` `"trade"` MUST render as a failure notice that names the side, quantity and ticker and shows the entry's `error` text verbatim | PRD FR-24, FR-25; US-20/2 |
| FR-8.10 | Each `trades_executed[]` entry `{ticker, side, quantity, price}` MUST render inline as a confirmation that names the side, quantity, ticker and execution price | PRD FR-24; US-18/1; US-20/1 |
| FR-8.11 | Confirmations (trades, watchlist changes) and failure notices MUST be visually distinct from each other and from the assistant `message`: each kind carries its own container marker (`data-kind` of `message`, `confirmation` or `failure`) and its own styling, and a failure notice also carries a visible text label so it is not identified by colour alone | PRD FR-25; US-20/1; US-20/2; idea.md §10 (inline confirmations) |
| FR-8.12 | If an `errors[]` entry has `type` `"persistence"` (it has only `type` and `error`), the panel MUST render it as a failure notice stating that the turn was not saved, showing the entry's `error` text, placed with the other notices of that turn after the confirmations of any actions that executed; the confirmations and the `message` MUST still render | user decision 2026-10-10 (sprint.md US-20/5); sprint-7.md FR-7.28; A3 |
| FR-8.13 | If `POST /api/chat` returns a non-200 status (400, 500, 502 or any other), the panel MUST end the loading state, MUST render a visible failure state in the chat panel showing the response body's `error` string verbatim, and MUST keep the trader's typed text in the input so it can be resent; the failed message MUST NOT be added to the conversation as a stored turn | sprint.md US-17/3 (user decision 2026-10-10); sprint-7.md FR-7.15, FR-7.21; A4 |
| FR-8.14 | If the request fails without a usable `{"error"}` body (network failure, non-JSON body), the panel MUST show the failure state with the fixed text `Request failed. Please try again.` and keep the typed text | sprint.md US-17/3 (extension); A5 |
| FR-8.15 | A 200 response MUST render the trader's sent text as a user message followed by the assistant reply (message, confirmations, notices), clear the input, and end the loading state; a 200 whose three lists are empty (for example the backend's generic "try rephrasing" reply) renders the `message` alone | PRD FR-25, EC-12; US-17/2; sprint-7.md FR-7.13; A6 |
| FR-8.16 | The panel MUST be docked as a sidebar and collapsible: a visible control collapses and expands it, collapsing keeps the conversation and any in-flight request, and the panel is expanded on first render | idea.md §10 (AI chat panel: docked/collapsible sidebar); PRD NFR-14; A7, A13 |
| FR-8.17 | The panel MUST provide a message input with a send control (Enter in the input also sends); while a request is in flight the send control MUST be disabled so a second submit cannot start; a whitespace-only input MUST NOT be sent | idea.md §10 (message input); A8 |
| FR-8.18 | If `GET /api/chat` on load fails (non-200 or network failure), the panel MUST show a visible notice that history could not be loaded, still allow sending messages, and not show an empty conversation as if no history existed | PRD FR-28; A9 |
| FR-8.19 | The panel MUST render each turn's actions for the whole turn from its `trades_executed`, `watchlist_changes_applied` and `errors` arrays in this order: all trade confirmations, then all watchlist confirmations, then all failure notices, each entry as its own element; an absent or `null` array is treated as empty | PRD FR-24, NFR-8; US-18/3; A10 |
| FR-8.21 | The panel's layout MUST NOT impose a fixed or minimum width above 768 px, so it can be used at tablet width; phone optimisation is not required. Verified in tests only as a class and CSS-text check (jsdom does no layout); the visual width check is manual (section 8) | PRD NFR-14 |
| FR-8.22 | Panel copy (labels, placeholder, empty state) MUST NOT present the app as giving real financial advice or as a real-money venue | Constitution III |
| FR-8.23 | `frontend/app/page.tsx` MUST import and render `ChatPanel` (from `frontend/components/chat/ChatPanel.tsx`) with no props, and nothing else in that file changes; the static export MUST still build with the panel mounted. `ChatPanel` MUST NOT refresh or refetch any other panel after an AI action: its only requests are `GET /api/chat` and `POST /api/chat`, and it exposes no refresh hook, callback or prop; the trader reloads | user decision 2026-10-10 (D5, D6); sprint.md Sprint 8 Touches note; Constitution I |

**Non-functional requirements**

| ID | Requirement | Source |
|---|---|---|
| NFR-8.1 | One action's failure MUST NOT block, hide or alter the rendering of any other action or the `message` in the same turn; every entry of every array renders as its own element, and an entry with an unrecognised `type` renders as a generic failure notice showing its `error` text instead of being dropped | PRD NFR-8; US-18/3; FR-8.19 |
| NFR-8.2 | Assistant text and all backend strings MUST be rendered as plain text (no HTML interpretation, no `dangerouslySetInnerHTML`, no markdown conversion), with line breaks and long unbroken text wrapping inside the panel | PRD FR-25 (message unmodified); US-17/2 (verbatim); US-18/2; A2 |

**Success criteria:**
- 100% of the six envelope fixtures in section 3.5 (built from the Sprint 7 mock fixtures: message only, trades, watchlist changes, combination, malformed generic reply, overdraw failure) render with the message verbatim and each action as its own element.
- In a turn with a success and a failure, both appear, and are told apart by kind marker and label, in every test.
- Each failure of the request (400, 502, 500, network) leaves the typed text in the input and shows a visible failure state.
- After a refresh, the history shows every earlier turn in order with its confirmations and notices.

## 3. Interfaces and data

### 3.1 Consumed endpoints (Sprint 7, no backend change)

```
POST /api/chat   body {"message": string}
  200 {message: string,
       trades_executed:           [{ticker, side, quantity, price}],
       watchlist_changes_applied: [{ticker, action: "add"|"remove"}],
       errors: [ {type:"trade", ticker, side, quantity, error}
               | {type:"watchlist", ticker, action, error}
               | {type:"persistence", error} ]}
  400 {"error": "Message must not be empty"}
  502 {"error": "The AI assistant is unavailable right now. Please try again."}
GET /api/chat
  200 [{id, role: "user"|"assistant", content, actions: null | {trades_executed, watchlist_changes_applied, errors}, created_at}]   (oldest first)
```

Relative URLs, same origin as the static export. `fetch` is used (D2). The request is a single call; the panel does not retry.

### 3.2 Files (D1; names may be adjusted, the directory may not)

```
frontend/components/chat/
  types.ts                  # ChatEnvelope, TradeExecuted, WatchlistApplied, ChatError, HistoryRow
  ChatPanel.tsx             # 'use client'. Docked collapsible sidebar; no props
  MessageList.tsx           # scrolling conversation
  ChatMessage.tsx           # one user or assistant message text (data-kind="message")
  ActionConfirmation.tsx    # trade or watchlist confirmation (data-kind="confirmation")
  ActionFailure.tsx         # failure notice incl. persistence and unknown type (data-kind="failure")
  ChatInput.tsx             # input + send control
  useChat.ts                # history load, send, loading, request-failure state, kept input
  chat.module.css           # three visual kinds, collapse, tablet layout; panel root is a fixed-position right dock (A13)
  __tests__/                # Vitest + React Testing Library (TC-8.x), static-export.test.ts
frontend/app/page.tsx       # outside the directory: one import and one <ChatPanel /> element (3.4)
```

Constants (in `useChat.ts` or `types.ts`): `GENERIC_REQUEST_FAILURE = "Request failed. Please try again."`, `HISTORY_LOAD_FAILURE = "Could not load chat history."`, `NOT_SAVED_LABEL = "This turn was not saved"`.

### 3.3 Rendering contract (one turn)

```
[ user text                                          ]  data-kind="message", role user
[ assistant message (verbatim)                       ]  data-kind="message", role assistant
[ confirmation: Bought 10 AAPL @ $190.00             ]  data-kind="confirmation"   (per trades_executed entry)
[ confirmation: Added PYPL to watchlist              ]  data-kind="confirmation"   (per watchlist_changes_applied entry)
[ failure label + text: Buy 1000000 AAPL failed: ... ]  data-kind="failure"        (per errors entry)
[ failure: This turn was not saved: <error>          ]  data-kind="failure"        (persistence entry)
```

Wording of confirmations and failure labels is A1. The backend `error` string is always shown unmodified. The request-failure state (FR-8.13) is a separate element with `role="alert"` and `data-kind="failure"`, outside the conversation list. The loading indicator has `role="status"` and the accessible name `Waiting for the assistant`.

### 3.4 Mounting

The panel is a self-contained component exported as `ChatPanel` from `frontend/components/chat/ChatPanel.tsx`. `frontend/app/page.tsx` (Sprint 5 wiring) imports `ChatPanel` and renders it with no props; nothing else in that file changes (no restyle, no layout change, no new provider, no refresh wiring). Because `page.tsx` may not change layout, the panel docks itself with fixed positioning on the right edge of the viewport and may overlay page content (A13); the page's own layout is not reflowed around it. Other panels are not refreshed after an AI action; the trader reloads (D6).

### 3.5 Envelope fixtures

Sprint 7 section 3.6 defines six raw LLM output strings, not envelopes. The envelopes below are what `POST /api/chat` returns for them under the Sprint 7 stub prices (AAPL 190.0, MSFT 400.0), built from Sprint 7 sections 3.5 and 3.6 (message texts are the fixture messages). They are exported from `__tests__/fixtures.ts` and used by TC-8.29.

```
message_only:
{"message":"Mock response: I can analyze your portfolio, suggest trades, and manage your watchlist.",
 "trades_executed":[],"watchlist_changes_applied":[],"errors":[]}

trades:
{"message":"Mock response: buying 10 shares of AAPL for you.",
 "trades_executed":[{"ticker":"AAPL","side":"buy","quantity":10.0,"price":190.0}],
 "watchlist_changes_applied":[],"errors":[]}

watchlist_changes:
{"message":"Mock response: adding PYPL to your watchlist.","trades_executed":[],
 "watchlist_changes_applied":[{"ticker":"PYPL","action":"add"}],"errors":[]}

combination:
{"message":"Mock response: buying AAPL and MSFT and adding PYPL.",
 "trades_executed":[{"ticker":"AAPL","side":"buy","quantity":5.0,"price":190.0},
                    {"ticker":"MSFT","side":"buy","quantity":2.0,"price":400.0}],
 "watchlist_changes_applied":[{"ticker":"PYPL","action":"add"}],"errors":[]}

malformed:
{"message":"Sorry, I couldn't process that — try rephrasing",
 "trades_executed":[],"watchlist_changes_applied":[],"errors":[]}

overdraw:
{"message":"Mock response: buying 1000000 shares of AAPL.","trades_executed":[],
 "watchlist_changes_applied":[],
 "errors":[{"type":"trade","ticker":"AAPL","side":"buy","quantity":1000000.0,
            "error":"Insufficient cash: requires $190,000,000.00, have $10,000.00"}]}
```

## 4. Acceptance criteria

| ID | Refines | Given / When / Then | Covers |
|---|---|---|---|
| AC-8.1 | US-17/1 | Given the panel is shown and `POST /api/chat` has not yet resolved, when the trader types "How am I doing?" and sends, then one request with body exactly `{"message":"How am I doing?"}` is made and a loading indicator is visible until the response returns, and no content from the reply shows before then | FR-8.1, FR-8.2 |
| AC-8.2 | US-17/1 | Given a request in flight, when the response arrives, then the loading indicator is removed and the reply is shown in one piece, with no streaming and no timer-based hiding | FR-8.2, FR-8.15 |
| AC-8.3 | US-17/2 | Given a 200 reply whose `message` contains markup, line breaks and a very long unbroken word, when it is rendered, then the displayed text equals the received string exactly as plain text | FR-8.4, NFR-8.2 |
| AC-8.4 | US-17/2 | Given `GET /api/chat` returns two turns (a user row, an assistant row with actions, a user row, an assistant row with `actions` null), when the panel mounts or is re-mounted (refresh), then all four appear in the returned order and the first assistant row shows its confirmations and notices | FR-8.3 |
| AC-8.5 | US-17/3 | Given the server answers 400, 500 or 502 with `{"error": "<text>"}`, when the trader sends "hello", then a visible failure state shows `<text>` verbatim, the loading indicator is gone, the input still holds "hello", and no user message for it is added to the conversation | FR-8.13 |
| AC-8.6 | US-17/3 | Given the first send failed with 502, when the trader presses send again with the kept text and the server now returns 200, then the request is made again with the same text, the failure state is removed, and the turn is shown | FR-8.13, FR-8.15 |
| AC-8.7 | US-18/1 | Given a 200 reply with `trades_executed: [{ticker:"AAPL",side:"buy",quantity:10,price:190}]`, when it renders, then one confirmation naming buy, 10, AAPL and the price 190 shows inline, no dialog (`role="dialog"`/`alertdialog`) exists, and no trade or watchlist endpoint call is made (only `GET /api/chat` and `POST /api/chat`) | FR-8.5, FR-8.10 |
| AC-8.8 | US-18/2 | Given a 200 reply with `message` "Done, I bought 1000000 AAPL" and an `errors[]` trade entry rejecting it, when it renders, then the message text is shown in full and unmodified, and the failure notice is shown separately with the backend error text | FR-8.4, FR-8.9 |
| AC-8.9 | US-18/3 | Given a reply with trades A (executed), B (error) and C (executed), when it renders, then the confirmations for A and C and the failure notice for B each appear as their own element and none is hidden | FR-8.19, NFR-8.1 |
| AC-8.10 | US-19/1 | Given `watchlist_changes_applied: [{ticker:"PYPL",action:"add"}]`, when it renders, then a confirmation naming the add and PYPL shows inline | FR-8.6 |
| AC-8.11 | US-19/2 | Given an `add` entry for a ticker already on the watchlist (shape identical to a first add), when it renders, then it shows in confirmation style with no failure marker and no error text | FR-8.7 |
| AC-8.12 | US-19/3 | Given `errors: [{type:"watchlist",ticker:"ZZZZ",action:"remove",error:"Ticker 'ZZZZ' not found on watchlist"}]`, when it renders, then a failure notice names the remove and ZZZZ and shows the error text verbatim, in `data-kind="failure"` | FR-8.8 |
| AC-8.13 | US-20/1 | Given a reply with a message, one trade confirmation and one watchlist confirmation, when it renders, then the message has `data-kind="message"` and each confirmation has `data-kind="confirmation"`, and the three are separate elements | FR-8.11 |
| AC-8.14 | US-20/2 | Given a reply with one confirmation and one failure notice, when it renders, then the failure has `data-kind="failure"` and a visible failure label, and differs from the confirmation and the message in kind marker and class | FR-8.9, FR-8.11 |
| AC-8.15 | US-20/3 | Given `errors[]` with three entries and a `message` of 400 characters, when it renders, then the full 400-character message is present in one element, not truncated, not appended with errors, and all three notices follow it | FR-8.4 |
| AC-8.16 | US-20/4 | Given a send that stays pending for any length of time (fake timers advanced by 10 minutes), when nothing has returned, then the loading indicator is still shown and no timeout error appears | FR-8.2 |
| AC-8.17 | US-20/5 | Given a 200 reply with one `trades_executed` entry and `errors: [{type:"persistence",error:"Could not save the conversation"}]`, when it renders, then the trade confirmation shows, followed by a failure notice containing "This turn was not saved" and the error text, and the message still shows | FR-8.12 |
| AC-8.18 | US-20/5 | Given the same persistence reply, when the history is later fetched without that turn, then the panel shows only stored turns (the panel does not locally persist the unsaved turn) | FR-8.12, FR-8.3 |
| AC-8.19 | user decision 2026-10-10 | Given the app is built as a static export, when `frontend/app/page.tsx` imports and renders `ChatPanel`, then the build succeeds and `frontend/out/index.html` exists; and given an AI turn adds a ticker, then `ChatPanel` makes no request other than `GET /api/chat` and `POST /api/chat` and exposes no refresh hook or callback (panel-level, TC-8.7) | FR-8.23 |

## 5. Edge cases

| ID | Category | Condition | Expected behaviour | Source |
|---|---|---|---|---|
| EC-8.1 | Empty state | `GET /api/chat` returns `[]` | Empty conversation shown with a short neutral prompt; input enabled | FR-8.3, A1 |
| EC-8.2 | Input boundary | Input is empty or only spaces and the trader presses send or Enter | Nothing is sent, no request, no failure state | FR-8.17, A8 |
| EC-8.3 | Input boundary | Backend returns a very long `message` (thousands of characters, no spaces) | Rendered in full, wrapped inside the panel without horizontal overflow of the page | FR-8.4, NFR-8.2 |
| EC-8.4 | Error / failure | Non-200 response with a body that is not JSON, or JSON without a string `error` | Failure state shows `Request failed. Please try again.`; input kept | FR-8.14, A5 |
| EC-8.5 | Error / failure | `fetch` rejects (network down) | Same as EC-8.4 | FR-8.14 |
| EC-8.6 | Error / failure | `GET /api/chat` fails on load | History-failure notice shown; sending still works | FR-8.18, A9 |
| EC-8.7 | Concurrency | Trader double-clicks send or presses Enter twice while pending | Only one request is made | FR-8.17 |
| EC-8.8 | Concurrency | Panel collapsed while a request is in flight | Request continues; reply is in the conversation when expanded again | FR-8.16 |
| EC-8.9 | Data shape | 200 with all three lists empty (generic "try rephrasing" reply, or message-only turn) | Message shown alone, no empty confirmation or notice containers | FR-8.15, PRD EC-12 |
| EC-8.10 | Data shape | An array is missing or `null` in an envelope or in stored `actions` | Treated as empty; no crash | FR-8.19, A10 |
| EC-8.11 | Data shape | An `errors[]` entry has an unknown `type` or lacks `ticker` | Generic failure notice with its `error` text; other entries unaffected | NFR-8.1 |
| EC-8.12 | Data shape | Two trades for the same ticker in one turn, one executed and one failed | Each shown as its own element in its own kind | FR-8.19, PRD EC-14 |
| EC-8.13 | Data shape | `message` claims success but `errors[]` lists the rejection (R2) | Both shown; neither suppressed nor reconciled | FR-8.4, PRD R2 |
| EC-8.14 | Data shape | Fractional quantity or price with many decimals in an entry | Shown without altering the value's meaning (price to two decimals, quantity as received) | FR-8.10, A1 |
| EC-8.15 | Data shape | Assistant message contains HTML such as `<script>` or `<b>` | Shown as literal text | NFR-8.2 |
| EC-8.16 | Error / failure | Failure state from a previous send is visible and the trader sends again | The earlier failure state is cleared when the new send starts, before the new response returns | FR-8.13, A4 |
| EC-8.17 | Concurrency | The trader sends while the initial `GET /api/chat` is still pending, and the history response arrives after the POST has returned | History rows are merged with, not overwritten over, the local turns: the stored rows appear first in API order and the locally added turn is kept once (no duplicate, none lost) | FR-8.3, FR-8.15, A6, A12 |

## 6. Test cases

Retired ID: TC-8.27 (test of the dropped `onTurnComplete` hook) is not used and not reused.

All in `frontend/components/chat/__tests__/` using Vitest and React Testing Library (Sprint 5 tooling) with `fetch` mocked; fixtures are the Sprint 7 envelope shapes. End-to-end tests with the real backend in `LLM_MOCK=true` mode belong to Sprint 10.

| ID | Type | File | Input / steps | Expected | Covers |
|---|---|---|---|---|---|
| TC-8.1 | unit | `ChatPanel.test.tsx` | Mock `GET` returning `[]`, `POST` pending (unresolved promise). Type "How am I doing?", click Send | `fetch` called with `POST /api/chat` and body `{"message":"How am I doing?"}` (only key `message`); element `role="status"` named "Waiting for the assistant" present; no assistant text present | FR-8.1, FR-8.2, AC-8.1 |
| TC-8.2 | unit | `ChatPanel.test.tsx` | Resolve the pending POST with `{message:"Hi",trades_executed:[],watchlist_changes_applied:[],errors:[]}` | Loading indicator gone; user text "How am I doing?" and assistant text "Hi" shown in that order; input empty; single `POST` call | FR-8.15, AC-8.2 |
| TC-8.3 | unit | `ChatPanel.test.tsx` | Reply `message` = `"<b>x</b>\nline2 " + "A".repeat(500)` | The assistant element text content equals the string exactly; no `<b>` element exists in the DOM | FR-8.4, NFR-8.2, AC-8.3, EC-8.3, EC-8.15 |
| TC-8.4 | unit | `ChatPanel.test.tsx` | `GET` returns rows user "q1", assistant "a1" with actions (one trade, one failure), user "q2", assistant "a2" with `actions: null`; mount, unmount, mount again | Four messages in order on each mount; "a1" shows one confirmation and one failure notice; "a2" shows none | FR-8.3, AC-8.4 |
| TC-8.5 | unit | `ChatPanel.test.tsx` | `it.each` statuses 400 (`Message must not be empty`), 500 (`Internal error`), 502 (`The AI assistant is unavailable right now. Please try again.`); type "hello", send | Element `role="alert"` with the body text verbatim; no loading indicator; input value "hello"; conversation list has no "hello" message | FR-8.13, AC-8.5 |
| TC-8.6 | unit | `ChatPanel.test.tsx` | POST first returns 502, then 200 `{message:"ok",...empty}`; send, then send again | Second request body `{"message":"hello"}`; with the second POST still pending (unresolved promise) the `role="alert"` element is already absent and the loading indicator shows; after resolving, "ok" is shown | FR-8.13, FR-8.15, AC-8.6, EC-8.16 |
| TC-8.7 | unit | `ChatPanel.test.tsx` | Reply with `trades_executed:[{ticker:"AAPL",side:"buy",quantity:10,price:190}]` | One `data-kind="confirmation"` element containing "buy", "10", "AAPL", "190.00"; `queryByRole("dialog")` and `queryByRole("alertdialog")` are null; `fetch` called only for `GET /api/chat` and one `POST /api/chat`; this holds for a turn whose `watchlist_changes_applied` adds a ticker too (add a second case with `[{ticker:"PYPL",action:"add"}]`), and `ChatPanel` is rendered with no props (no refresh hook or callback is passed or exposed) | FR-8.5, FR-8.10, FR-8.23, AC-8.7, AC-8.19 |
| TC-8.8 | unit | `ChatPanel.test.tsx` | Reply `message:"Done, I bought 1000000 AAPL"`, `errors:[{type:"trade",ticker:"AAPL",side:"buy",quantity:1000000,error:"Insufficient cash: ..."}]` (use the text `Insufficient cash` fixture) | Message element text equals the string; a separate `data-kind="failure"` element contains "buy", "1000000", "AAPL" and the error text verbatim | FR-8.4, FR-8.9, AC-8.8, EC-8.13 |
| TC-8.9 | unit | `ChatPanel.test.tsx` | Reply: trades A (AAPL buy 5 executed), C (MSFT buy 2 executed), `errors` has B (TSLA sell 1 rejected) | Two `confirmation` elements (AAPL, MSFT) and one `failure` element (TSLA), all present; the turn's actions container (the parent of the action elements, excluding the `message` element) has exactly three children | FR-8.19, NFR-8.1, AC-8.9 |
| TC-8.10 | unit | `ChatPanel.test.tsx` | Reply `watchlist_changes_applied:[{ticker:"PYPL",action:"add"}]` | One `confirmation` element containing "PYPL" and the word for add | FR-8.6, AC-8.10 |
| TC-8.11 | unit | `ChatPanel.test.tsx` | Reply with an `add` entry for AAPL (already on the watchlist) | Rendered as `confirmation`; no `failure` element; no element with `role="alert"` | FR-8.7, AC-8.11 |
| TC-8.12 | unit | `ChatPanel.test.tsx` | Reply `errors:[{type:"watchlist",ticker:"ZZZZ",action:"remove",error:"Ticker 'ZZZZ' not found on watchlist"}]` | One `failure` element containing "ZZZZ", the remove wording and the error text verbatim; no `confirmation` element | FR-8.8, AC-8.12 |
| TC-8.13 | unit | `ChatPanel.test.tsx` | Reply with message, one trade and one watchlist change | Message `data-kind="message"`; two `confirmation` elements; all different DOM nodes; confirmation text not contained in the message element | FR-8.11, AC-8.13 |
| TC-8.14 | unit | `ChatPanel.test.tsx` | Reply with one confirmation and one failure | Failure element has the visible label text (A1) and `data-kind="failure"`; its CSS class differs from the confirmation's and the message's | FR-8.11, AC-8.14 |
| TC-8.15 | unit | `ChatPanel.test.tsx` | Reply with a 400-character message and three `errors[]` entries | One element holds all 400 characters; three failure elements follow it in DOM order; message element does not contain any error text | FR-8.4, AC-8.15 |
| TC-8.16 | unit | `ChatPanel.test.tsx` | Fake timers; pending POST; advance 600000 ms | Loading indicator still shown; no `role="alert"` | FR-8.2, AC-8.16 |
| TC-8.17 | unit | `ChatPanel.test.tsx` | Reply `trades_executed` one entry, `errors:[{type:"persistence",error:"Could not save the conversation"}]` | Confirmation precedes a `failure` element containing "This turn was not saved" and "Could not save the conversation"; message element still shown | FR-8.12, AC-8.17 |
| TC-8.18 | unit | `ChatPanel.test.tsx` | After TC-8.17's turn, remount with `GET` returning `[]` | Conversation is empty (the unsaved turn is gone); empty-state prompt shown | FR-8.12, FR-8.3, AC-8.18, EC-8.1 |
| TC-8.19 | unit | `ChatPanel.test.tsx` | Input empty, then "   ", press Send and Enter | No `POST` call; no alert | FR-8.17, EC-8.2 |
| TC-8.20 | unit | `ChatPanel.test.tsx` | POST pending; click Send twice and press Enter | Exactly one `POST` call; Send is disabled | FR-8.17, EC-8.7 |
| TC-8.21 | unit | `ChatPanel.test.tsx` | POST returns 500 with body `<html>` (not JSON); then a second case `fetch` rejects | Alert text `Request failed. Please try again.` in both; input kept | FR-8.14, EC-8.4, EC-8.5 |
| TC-8.22 | unit | `ChatPanel.test.tsx` | `GET /api/chat` returns 500 at mount | Notice `Could not load chat history.` shown; typing and sending still works | FR-8.18, EC-8.6 |
| TC-8.23 | unit | `ChatPanel.test.tsx` | Render and check the collapse control, then click it while a POST is pending; resolve; click expand | Observable: the collapse control has `aria-expanded="true"` when expanded and `"false"` when collapsed, and while collapsed the conversation content is absent from the DOM (`queryByRole`/`queryByText` returns null). Panel is expanded on first render (`aria-expanded="true"`); after expanding, the reply is shown | FR-8.16, EC-8.8 |
| TC-8.24 | unit | `ChatPanel.test.tsx` | Reply `{message:"Sorry, I couldn't process that — try rephrasing", trades_executed:[], watchlist_changes_applied:[], errors:[]}`; and an envelope with `trades_executed: null` | Only the message element renders in both; no empty containers; no crash | FR-8.15, EC-8.9, EC-8.10 |
| TC-8.25 | unit | `ChatPanel.test.tsx` | Reply `errors:[{type:"mystery",error:"boom"},{type:"trade",ticker:"AAPL",side:"buy",quantity:1,error:"x"}]` | Two `failure` elements; the first shows "boom" | NFR-8.1, EC-8.11 |
| TC-8.26 | unit | `ChatPanel.test.tsx` | Reply with trade entries `{AAPL,buy,2.5,190.123}` executed and an error for AAPL sell 1 | Both shown as own elements; price shown to two decimals ("190.12"), quantity "2.5" | FR-8.10, EC-8.12, EC-8.14 |
| TC-8.28 | unit | `ChatPanel.test.tsx` | Render the panel (empty history, so the empty state shows); collect the rendered static strings (labels, placeholder, empty-state prompt, collapse and send control names) from the DOM; also trigger the history-load failure, a request failure and a not-saved turn to collect those texts | The three texts equal the section 3.2 constants `HISTORY_LOAD_FAILURE`, `GENERIC_REQUEST_FAILURE` and `NOT_SAVED_LABEL` (equality check only for these three); every collected string, constants included, does not match the denylist regex `/financial advice\|real money\|invest/i`. If a disclaimer-style text is used, the only allowed match is an explicit negation (for example "not financial advice" or "no real money"); the test whitelists exactly those two phrases and no other match | FR-8.22 |
| TC-8.29 | unit | `ChatPanel.test.tsx` | For each of the six envelopes of section 3.5 (`it.each`), mock `POST` to return it and send. Expected message / confirmations / failures: `message_only` 1 / 0 / 0; `trades` 1 / 1 (buy 10 AAPL, 190.00) / 0; `watchlist_changes` 1 / 1 (add PYPL) / 0; `combination` 1 / 3 (AAPL, MSFT, then PYPL watchlist; trades first per FR-8.19) / 0; `malformed` 1 (the generic text) / 0 / 0; `overdraw` 1 / 0 / 1 (buy 1000000 AAPL with the `Insufficient cash: requires $190,000,000.00, have $10,000.00` text verbatim) | In each case the assistant `message` element equals the envelope `message` exactly and the counts of `data-kind` `message` (assistant only), `confirmation` and `failure` elements in that turn equal the listed numbers; no empty containers | Success criteria, FR-8.4, FR-8.19 |
| TC-8.30 | unit | `ChatPanel.test.tsx` | Render the panel; read `chat.module.css` text from disk (`fs.readFileSync`) | jsdom does no layout, so only observable facts are asserted: the panel root has the layout class from `chat.module.css`, matched via the imported `styles` object (`root.classList.contains(styles.panel)`, since CSS-module class names are hashed or stubbed in Vitest, never a literal class string); the CSS text declares no `width` or `min-width` in px greater than 768 (and none above 768 px inside a media query); the CSS text declares `position: fixed` inside the `.panel` rule (regex over the `.panel { ... }` block of `chat.module.css`); the real visual width check is manual, see section 8 | FR-8.21 |
| TC-8.31 | unit | `ChatPanel.test.tsx` | `GET /api/chat` held pending (deferred promise); type "hi", send; `POST` resolves with `{message:"ok",...empty}`; then resolve the `GET` with `[user "old q", assistant "old a"]` | Final conversation order: "old q", "old a", "hi", "ok"; "hi" and "ok" each appear exactly once; the loading indicator is gone | FR-8.3, FR-8.15, EC-8.17 |
| TC-8.32 | unit | `ChatPanel.test.tsx` | Type `"  hello  "` (surrounding spaces), send; then in a fresh render type `"a"` and press Shift+Enter | The `POST` body is exactly `{"message":"  hello  "}` (sent as typed, not trimmed); after Shift+Enter no `POST` is made and the input value is still `"a"` with no newline (single-line input; only plain Enter sends) | FR-8.1, FR-8.17, A11 |
| TC-8.33 | integration | `frontend/components/chat/__tests__/static-export.test.ts` | Run `npm run build` in `frontend/` (via `child_process`; test timeout at least 120000 ms; delete `frontend/out/` first so the `index.html` assertion proves this build wrote it) with `ChatPanel` mounted in `frontend/app/page.tsx`; then read `frontend/app/page.tsx` text | Exit 0; `frontend/out/index.html` exists; no `window is not defined` / `EventSource is not defined` error; `page.tsx` text contains an import of `ChatPanel` and the element `<ChatPanel />` with no props and no `onTurnComplete` | FR-8.23, AC-8.19 |
| TC-8.34 | integration | Sprint 5 and Sprint 6 existing suites (`frontend/components/watchlist/__tests__/**`, `frontend/components/header/__tests__/**`, `frontend/app/__tests__/**`, and the Sprint 6 chart, heatmap, positions, tradebar, disclaimer and pnlchart `__tests__/**`) | Run `npm test` in `frontend/` after the `ChatPanel` mount in `page.tsx`, with no change to any Sprint 5 or Sprint 6 test file | Every Sprint 5 and Sprint 6 test still passes | FR-8.23, AC-8.19, D5 |

## 7. Constitution and non-functional checks

| Principle / NFR | How this sprint meets it | Verified by |
|---|---|---|
| I. Fixed v1 scope | Only the four sprint stories; no new endpoint, no markdown rendering, no streaming, no message editing or deletion; the one-line panel mount in `page.tsx` is user-approved (D5, FR-8.23); cross-panel refresh is not built (D6) | TC-8.1, review check |
| II. One shared validation path | The frontend validates nothing about trades or watchlist rules and calls no trade or watchlist endpoint; it renders what the backend decided | TC-8.7 |
| III. Simulated money, honest framing | Panel copy makes no real-advice or real-money claim; the persistent disclaimer itself belongs to Sprint 6 | TC-8.28 |
| IV. Data integrity | A persistence error is shown as "not saved", never as saved; the panel does not locally keep an unsaved turn | TC-8.17, TC-8.18 |
| V. Single-user simplicity | No auth, no session handling, no user identifiers | review check |
| VI. Test-gated delivery | Vitest component tests for every requirement; Playwright with `LLM_MOCK=true` is Sprint 10 | TC-8.1 to TC-8.26, TC-8.28 to TC-8.34 |
| NFR-8 / PRD NFR-8 | Each action rendered independently | TC-8.9, TC-8.25 |
| Touches scope | `frontend/app/page.tsx` gains the `ChatPanel` import and element, on top of Sprint 6's wiring, with no other change; `ChatPanel` itself makes no request other than `GET /api/chat` and `POST /api/chat` and exposes no refresh hook | TC-8.33 (import, element, build), TC-8.7 (panel requests), TC-8.34 (Sprint 5 and 6 suites unchanged) |
| NFR-14 tablet width | No width constraint above 768 px in the layout class and CSS text (FR-8.21); real visual check is manual (section 8) | TC-8.30 |

## 8. Out of scope

- Page layout and any `frontend/app/page.tsx` change other than the one-line `ChatPanel` mount (D5)
- The persistent simulated-money disclaimer (FR-21b; Sprint 6)
- Other panels are not refreshed after an AI action; the trader reloads (user decision 2026-10-10, D6). No `onTurnComplete` hook or refetch wiring
- Playwright end-to-end tests with `LLM_MOCK=true` (Sprint 10)
- Real visual check of the tablet width (NFR-14): manual review of the panel at 768 px by the user; jsdom cannot lay out, and Sprint 10 US-32 has no tablet scenario (same as Sprint 5 TC-5.23 and TC-5.28)
- Backend behaviour, validation, error text and prompt constraints for R2 (Sprint 7; PRD Open Questions)
- Token streaming, retry buttons beyond re-sending the kept text, message editing, deletion, clearing history, markdown rendering (not in the PRD; v2 at the earliest)

## 9. Open items

- **A1** ASSUMPTION Confirmations are text in the form `Bought 10 AAPL @ $190.00`, `Sold 5 MSFT @ $410.00`, `Added PYPL to watchlist`, `Removed PYPL from watchlist`; failure notices are labelled `Failed` and read `Buy 1000000 AAPL failed: <error>` or `Remove ZZZZ failed: <error>` — because no source fixes the wording; if wrong: only the strings in `ActionConfirmation.tsx`, `ActionFailure.tsx` and the tests change.
- **A2** ASSUMPTION The assistant `message` is shown as plain text with line breaks kept and no markdown rendering — because the PRD says verbatim and the backend envelope carries plain strings; if wrong: add a markdown renderer (needs a dependency outside Touches).
- **A3** ASSUMPTION The persistence notice is a failure notice with the visible label `This turn was not saved` followed by the backend `error` text — because the plan requires it to say the turn was not saved and the backend text alone ("Could not save the conversation") does not say "not saved"; if wrong: show the backend text only.
- **A4** ASSUMPTION A failed send (non-200) shows its failure state in a separate alert element below the conversation, is cleared when the next send starts, and the failed text is not shown as a conversation message — because the backend stores nothing on 400 and 502; if wrong: show the failed text as an unsent bubble.
- **A5** ASSUMPTION When a failed response has no usable `{"error"}` string the panel shows the fixed text `Request failed. Please try again.` (same wording as the Sprint 5 watchlist generic notice) — because the plan states failures use the backend text but not what to show without it; if wrong: change the constant.
- **A6** ASSUMPTION After a 200 the turn is appended locally from the response (user text, then reply) without re-fetching history — because the envelope carries everything needed and avoids a second request; if wrong: refetch `GET /api/chat` after each send.
- **A7** ASSUMPTION The sidebar is docked on the right (fixed-position, see A13) and expanded on first render, with a button toggling a collapsed strip — because idea.md §10 says only "docked/collapsible sidebar"; if wrong: change default state or side.
- **A8** ASSUMPTION The client does not send a whitespace-only input and disables Send while a request is in flight — because it avoids avoidable 400s and duplicate turns; if wrong: allow the send and let the backend's 400 render (FR-8.13 already covers it).
- **A9** ASSUMPTION A failed history load shows the notice `Could not load chat history.` and the panel stays usable — because PRD FR-28 does not state failure behaviour; if wrong: remove FR-8.18 or change wording.
- **A10** ASSUMPTION Within a turn the order is trade confirmations, watchlist confirmations, then failure notices (the order of the envelope's keys, failures last), not the order the backend attempted them (watchlist first) — because the envelope does not record attempt order across the two lists; if wrong: order must be reconstructable from the backend, which needs a Sprint 7 change.
- **A11** ASSUMPTION The message is sent exactly as typed (no trimming; only a whitespace-only input is blocked), and the input is a single-line text field where Enter sends and there is no newline entry — because the PRD fixes neither and the backend stores what it receives; if wrong: trim before send, or use a textarea with Shift+Enter for a newline.
- **A12** ASSUMPTION If a send completes before the initial history load returns, the history response is merged with the local turns (stored rows first in API order, local turns after, no duplicates) rather than replacing them — because overwriting would drop a turn the trader just made; if wrong: disable sending until the history load settles.
- **A13** ASSUMPTION The panel is a fixed-position dock on the right edge of the viewport (CSS `position: fixed` in `chat.module.css`) and may overlay page content, with no reflow of the page layout — because `page.tsx` may change only by the mount (D5) and so cannot reserve space for a sidebar; if wrong: Sprint 6/page layout must be amended to reserve a column, which needs a further `page.tsx` approval.
- **D1** DECISION File names under `frontend/components/chat/` as listed in section 3.2 — one component per file keeps the three visual kinds testable; the directory is fixed, file names may be adjusted.
- **D2** DECISION Use the platform `fetch` with relative URLs and React state in a `useChat` hook; no new dependency — Sprint 5 added no data-fetching library and Touches excludes `package.json`.
- **D3** DECISION Tests mock `fetch` (`vi.fn` or `vi.stubGlobal`) and do not touch the real stream provider — the chat panel does not read prices; if a Sprint 6 shell provider wraps it, tests render `ChatPanel` alone.
- **D4** DECISION Kind markers are `data-kind` attributes plus CSS-module classes — gives tests a stable non-style hook and does not rely on colour alone (FR-8.11).
- **D5** DECISION (user, 2026-10-10, was C1) Sprint 8 edits `frontend/app/page.tsx` to mount `ChatPanel` only, option (a) — the panel would otherwise never be shown; `planning/sprint.md` Sprint 8 Touches updated; tested by TC-8.33.
- **D6** DECISION (user, 2026-10-10, was Q1) Option B: other panels are not refreshed after an AI action; the trader reloads — keeps the panel self-contained and Sprint 5 untouched; FR-8.20 and TC-8.27 are retired.

## 10. Coverage

OK (check_spec.py planning/specs/sprint-8.md --plan planning/sprint.md --sprint 8). Status ready: no Q or C is open.
