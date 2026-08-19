# Build Loops

Evidence folders for D5 workflow. M1–M5 **closed** (D6 complete). Post-D6 loops **planned** — see `design/production_roadmap.md`.

## Closed (D5/D6)

| Loop | Milestone | Status | Evidence |
|------|-----------|--------|----------|
| loop-01-m1-foundation | M1 | **closed** L4 APPROVE | `loop-01-m1-foundation/` |
| loop-02-m2-admission | M2 | **closed** L4 APPROVE | `loop-02-m2-admission/` |
| loop-03-m3-ranking | M3 | **closed** L4 APPROVE | `loop-03-m3-ranking/` |
| loop-04-m4-conflict | M4 | **closed** L4 APPROVE | `loop-04-m4-conflict/` |
| loop-05-m5-observability | M5 | **closed** L4 APPROVE | `loop-05-m5-observability/` |

## Planned (post-D6)

| Loop | ID | Type | Status |
|------|-----|------|--------|
| loop-06-bge-embedder | I1 | Enhancement | **closed** L4 APPROVE |
| loop-12-hybrid-retrieval | I4 | Enhancement | **closed** L4 APPROVE |
| loop-07-m6-jwt | M6 | Feature | **closed** L4 APPROVE |
| loop-08-m7-llm-chat | M7 | Feature | **closed** L4 APPROVE |
| loop-09-redis-cache | I2 | Enhancement | **closed** L4 APPROVE |
| loop-10-m8-temporal | M8 | Feature | PLANNED |
| loop-11-prod-observability | I3 | Enhancement | **BUILD complete — L4 pending** |

**Execution order:** I1 → I4 → M6 → M7 → I2 → M8 → I3

## Folder structure (per loop)

```
loop-NN-<slug>/
  goal.md
  changes.md        # filled during BUILD
  gate-evidence.txt # filled at L4
  verify-summary.md # L4 APPROVE/REJECT
```

## Governance

- **Feature** → new `checkpoints/M<N>.md`
- **Enhancement** → loop + L4 only (no new M checkpoint)
- Both require L4 VERIFY — see `LOOPS.md` § Milestone vs enhancement
