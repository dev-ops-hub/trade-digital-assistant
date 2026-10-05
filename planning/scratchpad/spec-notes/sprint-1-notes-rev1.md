Constitution: v1.0.0 read

check_spec.py (spec on stdin, `--plan planning/sprint.md --sprint 1`) printed `OK`. No file was created or modified. Status is set to `ready`. No Q or C remains, and no Gaps remain.

Changes made:
- C1 is resolved. The Touches line now matches planning/sprint.md. The C1 references in section 3 and in the constitution line are removed.
- Q1 is folded in as FR-1.27 to FR-1.30, NFR-1.9, AC-1.24 to AC-1.27, EC-1.17 to EC-1.19, and TC-1.31 to TC-1.34.
- EC-1.15 now has expected behaviour and is covered by TC-1.31 to TC-1.34.
- A1 to A8 are marked user-confirmed 2026-10-04 and moved from section 9 to a "confirmed" list at the end of section 3. The IDs stay so existing Source cells still trace.
- Existing IDs are unchanged.
- I added decision D7 (see the Decisions block below) and rewrote section 10.

---



---

**Gaps:** none.

**Decisions**

### S1 (Sprint 1): Invalid environment values fall back to defaults with one warning
- **Decided by:** user (answer to Q1, defaults accepted 2026-10-04); wording by the technical product manager
- **Context:** The sprint reads `PRICE_POLL_INTERVAL_SECONDS`, `LLM_MOCK` and two API keys from the environment. Constitution II says a missing key must never block start-up, but it does not say what an invalid value should do.
- **Decision:** Invalid values never block start-up. Each one falls back to its default and logs one warning that names the variable and never the value. A non-integer, zero or negative interval gives 15. An `LLM_MOCK` value other than true/false (case-insensitive) gives false. A whitespace-only key counts as not set. Requirements are FR-1.27 to FR-1.30 and NFR-1.9.
- **Example:** With `PRICE_POLL_INTERVAL_SECONDS=-5`, `load_settings` returns an interval of 15 and logs `config: PRICE_POLL_INTERVAL_SECONDS is invalid, using default`. `-5` is not in the record. `/api/health` returns 200. With `MASSIVE_API_KEY="   "`, `real_data_enabled` is false and one warning names `MASSIVE_API_KEY`.
- **Why:** A typo in `.env` must not stop a learner from opening the app. This matches Constitution II (core features survive) and VI (no secret in logs).
- **Rejected:** Failing to start with an error message. It is stricter, but it blocks the app over a non-essential setting.
- **Impact:** `backend/app/config.py` and its tests, `backend/tests/test_config.py` and `test_health.py`, and the Sprint 1 log format. Sprint 2 (poll interval) and Sprint 5 (`LLM_MOCK`) rely on the validated values.
- **Dependencies:** Constitution II and VI; PRD FR-45, FR-3, NFR-10.

### S1 (Sprint 1): Parsing strictness for env values (D7)
- **Decided by:** technical product manager (detail within the user's Q1 answer)
- **Context:** The Q1 answer gives the fallback rules but not the exact parsing rules for edge inputs such as `1.5`, ` 20 ` or a key with surrounding spaces.
- **Decision:** The interval and `LLM_MOCK` are trimmed before parsing. The interval must be a base-10 integer greater than 0, so `1.5` is invalid. `LLM_MOCK` accepts only true or false, case-insensitively. A non-blank key is stored as given, without trimming.
- **Example:** ` 20 ` gives 20 with no warning. `1.5` gives 15 with one warning. `" abc "` for `MASSIVE_API_KEY` is stored as `" abc "` and `real_data_enabled` is true.
- **Why:** This is the narrowest reading of the answer. It keeps the rules testable with exact outputs, and it avoids guessing whether a key is valid.
- **Rejected:** Accepting decimals and rounding them, which hides a typo. Trimming non-blank keys, which would change a secret silently.
- **Impact:** FR-1.27 to FR-1.29, TC-1.31 to TC-1.33. If the user wants different rules, only those rows and section 3 change.
- **Dependencies:** The Q1 answer; PRD FR-45.