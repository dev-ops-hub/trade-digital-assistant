# Sprint 8 Acceptance Report (product-manager)

- sprint: 8
- track: default
- review_iteration: 2
- generated_at: 2026-10-15
- author: sprintkit-review board (product-manager)

Constitution: v1.0.0 read. No MUST violation: I (page.tsx touches only the user-approved mount; no refresh wiring, no extras), II (no trade endpoint calls), III (disclaimer note, no advice copy), IV/V not touched, VI (42 component tests plus build test).

## Acceptance criteria
- US-17 (POST with loading, verbatim message, history on load, non-200 failure state with kept text): met (useChat.ts, ChatPanel.tsx; FR-8.1-8.3, 8.13-8.15).
- US-18 (inline confirmations, no dialog, message verbatim with errors, independent actions): met (MessageList renders trades, watchlist, errors in order, each as its own element; FR-8.4, 8.5, 8.10, 8.19, NFR-8.1).
- US-19 (watchlist add, duplicate add as confirmation, remove-not-found failure): met (FR-8.6-8.8).
- US-20 (distinct kinds via data-kind and labelled failures, persistence notice, no timeout): met (FR-8.11, 8.12, 8.2).
- Mount (FR-8.23): page.tsx diff is one import and one element. Met.
- Collapsible fixed dock (FR-8.16, 8.21): met in code; visual tablet check not performed (manual by spec). Styling provisional: no planning/ux chat spec exists.

## Concerns (all non-blocking)
- useChat.send calls setInput("") on success, discarding anything typed while the request was pending. Minor draft loss; spec is silent.
- Expanded 24rem fixed dock overlays the right edge of the page (including TradeBar and part of the footer disclaimer area) by design (A13); needs a visual check before release.
- TC-6.41 failure (Sprint 6) leaves the full suite red; owner should fix separately.
- Process: components written before tests (implementer disclosure); not a constitution rule.
Verdict: Accept with conditions (non-blocking only).

## Re-review (iteration 2)
bfce554 verified: useChat clears input only if unchanged; TC-8.2b passes (chat tests 43/43, tsc clean). Non-blocker 1 resolved; 2-4 sent to backlog by user decision. No blockers.
