Constitution: v1.0.0 read

The Q1 and Q2 answers and all eleven assumptions are folded into the spec. No Q or C remains, so Status is `ready`. The coverage checker (`check_spec.py`, spec on stdin) printed OK. I did not save the spec.

One stray artifact: I ran a pointless `mkdir -p /private/tmp/claude-501/x` early on. It is an empty directory, outside the project, and holds no files.

Changes beyond a straight fold-in:
- **Validation order (Q1):** the amount check needs the fill price, so it cannot come before "price usable". The order is now input format, quantity rules, price usable, amount rounds to $0.00, holdings or cash. This is between the quantity rules and holdings or cash as you asked. It is recorded as D12.
- **Response fields (Q2):** I added two fields to `GET /api/portfolio`, `total_incomplete` and `unpriced_count`, so the UI can show the label without computing anything in the browser. This is recorded as D13.
- **Confirmed assumptions:** A1 to A11 are now a "Confirmed assumptions" block at the end of section 2, each marked user-confirmed 2026-10-04. Section 9 keeps only the decisions D1 to D13. The A-IDs are unchanged and still cited in the Source columns.

New IDs, continuing the numbering:
- **FR:** FR-3.51 (amount rounds to $0.00 is rejected), FR-3.52 (incomplete total), FR-3.53 (reconciliation holds for the priced part).
- **AC:** AC-3.27 (zero-amount rejection), AC-3.28 (incomplete total).
- **EC:** EC-3.29 (a sell that rounds to $0.00), EC-3.30 (exactly half a cent), EC-3.31 (several or all positions unpriced), EC-3.32 (a price returns).
- **TC:** TC-3.44 to TC-3.47.

Existing rows that changed:
- **FR rows:** FR-3.27, FR-3.36.
- **NFR row:** NFR-3.11, which now also requires the "incomplete" label to be text.
- **AC row:** AC-3.13.
- **EC rows:** EC-3.2, EC-3.16 and EC-3.17.
- **TC rows:** TC-3.20 (cases f, g and h added), TC-3.26, TC-3.29, TC-3.30 and TC-3.41.
- **Prose:** the section 7 table and the section 3 text.

