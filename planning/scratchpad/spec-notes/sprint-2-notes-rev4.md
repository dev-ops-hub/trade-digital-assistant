Constitution: v1.0.0 read




Checker: `check_spec.py - --plan planning/sprint.md --sprint 2` printed OK on this text (run with the spec on stdin; no file created or modified). In the saved file EC-2.41 sits before EC-2.40 in section 5 (the order is cosmetic); the text above lists it after EC-2.40, and the checker is order-independent.

Gaps: none. No open Q or C. The one new decision (D18) is agent-made and not yet user-confirmed. S2-F15 was fixed with a lock, not recorded as a known limit.

Changes made (nothing else touched, every existing ID kept):
- S2-F15: FR-2.51 now states the one rule: `set_tracked` and `latest()` are plain synchronous methods safe to call from any thread, and every caller holds `app.state.tracked_lock` across `compute_tracked(conn)` and `set_tracked(...)` with no `await` between them. The refresh task, the watchlist routes and Sprint 3's trade-side call all take that lock. The same rule is carried into FR-2.50, FR-2.52 (adds `app.state.tracked_lock`), the app wiring paragraph, the `latest()` contract, the Tracked set paragraph (concurrency paragraph), the watchlist route bullet, AC-2.40 (new clause), TC-2.60 (lock exists), new EC-2.41 and new TC-2.64 (stub whose set can be overwritten by an older refresh, a lock-free control run, and an `inspect` check for no `await`), D18, and the section 10 note. The Sprint 3 call is in section 8, which already carried it.
- S2-F16: TC-2.63's static check now scans the call sites of `usePriceStream(` under `frontend/src/`, excludes the definition file `usePriceStream.ts` and excludes `frontend/tests/`.
- S2-F17: one line added to section 8 on the ADR price ceiling ($1,000,000.00), which is unreachable in Sprint 2 and is enforced in Sprint 4 (Sprint 1 FR-1.32 / A9).

Decisions

**Decision D18 (agent, technical-product-manager, Sprint 2 spec, audit finding S2-F15): one tracked-set lock**
- Context: two callers apply a computed tracked set to the market source on their own. The lifespan refresh task does it every 0.5 s, and Sprint 3's trade code does it right after a commit. Without a rule, a refresh that read the DB before a trade committed could apply its older set after the trade-side call, so a just-opened position would be missing from `latest()`.
- Decision: `set_tracked` and `latest()` are plain synchronous methods, safe to call from any thread, and the source guards its own state with a lock. Every caller (refresh task, watchlist routes, Sprint 3 trade code) holds `app.state.tracked_lock`, a `threading.Lock` created in the lifespan, across `compute_tracked(conn)` and `set_tracked(...)`. The refresh task has no `await` between the two calls.
- Example: the refresh computes {10 seed tickers}, a trade then commits a position for ZZZZ, and the trade-side call runs. It waits for the lock, then applies {10 seed tickers + ZZZZ}. The final set includes ZZZZ. Without the lock the stub ends with the older 10-ticker set. TC-2.64 checks both cases.
- Why: one lock fixes the race whether the trade route runs in a worker thread or on the event loop, and it needs no assumption about Sprint 3's route type.
- Rejected: (1) relying on the trade route and refresh task sharing one event loop, which breaks if Sprint 3 uses a sync route in the thread pool; (2) recording a race bounded by 0.5 s as a known limit, which would let a trade read "no price" or an aging price for a ticker that was just opened.
- Impact: the lifespan, the watchlist routes and Sprint 3's trade-side call each take the lock. TC-2.64 and EC-2.41 are added. FR-2.50, FR-2.51 and FR-2.52 are amended without a new ID.
- Dependencies: Sprint 3 must take `app.state.tracked_lock` in its trade-side call (section 8). It builds on D14 and D15.