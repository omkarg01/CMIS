# genesis.md — CMIS project genesis ritual

**Completed:** 2026-08-12 (kickoff)

## Checklist

- [x] G0 — Cognitive job in `done.html` §1
- [x] G0.5 — Brainstorm 3 approaches in `plan.md`; chose Postgres + pgvector (D5-001, revised)
- [x] G1 — Spine scaffolded at `project/.genesis/`
- [x] G2 — `context_graph/context-graph.json` with 6 invariants
- [x] G3 — `wiki/index.md` seeded with design pointers
- [x] G4 — Definition of done in `done.html` §2–4
- [x] G5 — Milestones M1–M5 in `plan.md` with demo commands
- [x] G6 — `KICKOFF.md` filled; M1 G0 pre-flight written; Loop 1 primed

## Ready to loop

M1–M3 complete (L4 APPROVE). Start L1 BUILD on M4:

1. Read `checkpoints/CURRENT.md` and `plan.md` M4 section
2. G0 Existence Pre-Flight for M4
3. TDD: `test_m4_conflict_lifecycle.py` → conflict + lifecycle modules
4. Exit through L4 VERIFY
5. Write evidence to `loops/loop-04-m4-conflict/`

## References

- D4: `design/README.md`
- D3 failures: `experiments/productive_failure_report.pdf`
- Naive baseline genesis (separate): `experiments/naive_baseline/.genesis/` — do not merge
