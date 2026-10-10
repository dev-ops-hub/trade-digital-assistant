# Sprint graph

**Source:** `planning/sprint.md`  
**Sprints:** 10 total · 0 done · 10 remaining  
**Runners simulated:** 4  
**File-scope rule:** enforced (Touches declared)

## Dependency graph

Orange outline is the critical path — the longest chain, which sets the floor on wall-clock no matter how many runners you add.

```mermaid
graph TD
  S1["1 · Project Skeleton & Shared Contr…"]
  S2["2 · Market Simulator & SSE Streaming"]
  S3["3 · Portfolio & Trading Engine"]
  S4["4 · Massive API Client & Watchlist …"]
  S5["5 · Frontend Watchlist & Header UI"]
  S6["6 · Frontend Trading UI"]
  S7["7 · AI Chat Backend"]
  S8["8 · AI Chat Frontend"]
  S9["9 · Docker Packaging & Deploy Scripts"]
  S10["10 · E2E Testing & Polish"]
  S1 --> S2
  S2 --> S3
  S2 --> S4
  S2 --> S5
  S3 --> S5
  S4 --> S5
  S3 --> S6
  S5 --> S6
  S3 --> S7
  S4 --> S7
  S6 --> S8
  S7 --> S8
  S6 --> S9
  S7 --> S9
  S8 --> S9
  S8 --> S10
  S9 --> S10
  classDef done fill:#d4f4d4,stroke:#4a9,color:#123
  classDef wip fill:#fff2c4,stroke:#c93,color:#321
  classDef todo fill:#eef2f7,stroke:#8aa,color:#223
  classDef blocked fill:#f8d7da,stroke:#c66,color:#311
  classDef crit stroke:#e2571e,stroke-width:3px
  class S1,S2,S3,S4,S5,S6,S7,S8,S9,S10 todo
  class S1,S2,S3,S5,S6,S8,S9,S10 crit
```

## Predicted schedule

- **Serial total:** 40.0h
- **With 4 runners:** 36.0h  (**1.11× speedup**)
- **Critical path:** 32.0h over 8 sprints — Sprint 1 → Sprint 2 → Sprint 3 → Sprint 5 → Sprint 6 → Sprint 8 → Sprint 9 → Sprint 10
- **Runner utilisation:** 28%
- **Peak sprints queued behind the cap:** 0

### Runner lanes

| Runner | Sprints in order | Busy |
|---|---|---|
| 1 | 1 → 2 → 3 → 4 → 5 → 6 → 8 → 9 → 10 | 36.0h |
| 2 | 7 | 4.0h |
| 3 | *idle* | 0h |
| 4 | *idle* | 0h |

### Ready to start now

- **Sprint 1** — Project Skeleton & Shared Contracts (4.0h)

## Audit

| | Finding | Detail |
|---|---|---|
| 🟡 | **Independent sprints with overlapping Touches** | 1 pair(s) forced to serialise: Sprint 3 ↔ Sprint 4 |
| 🔵 | **Runners mostly idle** | 28% utilisation across 4 runners — the graph is too narrow to keep them busy |

