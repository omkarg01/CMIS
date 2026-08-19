# KICKOFF — CMIS Implementation (D5/D6)

**Repo:** `ANTERN-Deliverables/Week-5/project`  
**Status:** D6 complete — PLAN M1–M5 L4 APPROVE · eval 9/9 · pytest 27/27  
**Models:** driver `composer-2.5` · verifier separate session/model for L4

## Quick commands

```bash
docker compose -f implementation/docker-compose.yml up -d
python implementation/scripts/migrate.py

cd implementation
export DATABASE_URL=postgresql://cmis:cmis@localhost:5433/cmis
python -m pytest tests/ -q -v

cd ..
python verification/scripts/run_d6_eval.py
python verification/scripts/compare_baselines.py
cat .genesis/checkpoints/CURRENT.md
```

## What exists

| Area | Location | Status |
|------|----------|--------|
| D4 design | `design/` | complete |
| D3 baseline | `experiments/naive_baseline/` | complete (read-only) |
| D5 genesis | `.genesis/` | **PLAN complete** — Loops 1–5 closed |
| CMIS implementation | `implementation/` | **M1–M5 live** (27/27 pytest) |
| Verification | `verification/` | **D6 complete** — eval, baseline, final report |

## Next action

Optional D7 journal / handbook deliverables. CMIS implementation and D6 verification are complete.

## D5 checklist progress

- [x] Genesis spine initialized
- [x] plan.md + done.html with per-milestone DoD
- [x] context_graph/ with invariants
- [x] High-risk checkpoint completed (pre-m2)
- [x] Design revision documented (D5-001: Postgres + pgvector)
- [x] Loops 1–5 complete with L4 gate evidence
- [x] D6 final verification (eval 9/9, baseline comparison, final report)
- [ ] Recovery/rollback exercised (partial via D5-001 stack revision)
