# Sprint graph

**Source:** `planning/sprint.md`  
**Sprints:** 8 total · 0 done · 8 remaining  
**Runners simulated:** 4  
**File-scope rule:** enforced (Touches declared)

## Dependency graph

Orange outline is the critical path — the longest chain, which sets the floor on wall-clock no matter how many runners you add.

```mermaid
graph TD
  S1["1 · Skeleton, persistence and packa…"]
  S2["2 · Simulated prices, price stream …"]
  S3["3 · Simulated trading and portfolio"]
  S4["4 · Real market data and stale-pric…"]
  S5["5 · Assistant backend, proposals an…"]
  S6["6 · Chat screen, proposal cards and…"]
  S7["7 · Explain a position, local expla…"]
  S8["8 · Hardening and v1 polish"]
  S1 --> S2
  S2 --> S3
  S3 --> S4
  S3 --> S5
  S5 --> S6
  S5 --> S7
  S4 --> S8
  S6 --> S8
  S7 --> S8
  classDef done fill:#d4f4d4,stroke:#4a9,color:#123
  classDef wip fill:#fff2c4,stroke:#c93,color:#321
  classDef todo fill:#eef2f7,stroke:#8aa,color:#223
  classDef blocked fill:#f8d7da,stroke:#c66,color:#311
  classDef crit stroke:#e2571e,stroke-width:3px
  class S1,S2,S3,S4,S5,S6,S7,S8 todo
  class S1,S2,S3,S5,S6,S8 crit
```

## Predicted schedule

- **Serial total:** 32.0h
- **With 4 runners:** 24.0h  (**1.33× speedup**)
- **Critical path:** 24.0h over 6 sprints — Sprint 1 → Sprint 2 → Sprint 3 → Sprint 5 → Sprint 6 → Sprint 8
- **Runner utilisation:** 33%
- **Peak sprints queued behind the cap:** 0

### Runner lanes

| Runner | Sprints in order | Busy |
|---|---|---|
| 1 | 1 → 2 → 3 → 5 → 6 → 8 | 24.0h |
| 2 | 4 → 7 | 8.0h |
| 3 | *idle* | 0h |
| 4 | *idle* | 0h |

### Ready to start now

- **Sprint 1** — Skeleton, persistence and packaging (4.0h)

## Audit

| | Finding | Detail |
|---|---|---|
| 🔵 | **Worth re-checking these dependencies** | 1 sprint(s) depend only on the one above them despite declaring disjoint file scope: Sprint 6 → Sprint 5. Some will be real — a frozen interface or contract is a dependency that file scope cannot see. The ones that are just habit are costing you parallelism. |
| 🔵 | **Runners mostly idle** | 33% utilisation across 4 runners — the graph is too narrow to keep them busy |

