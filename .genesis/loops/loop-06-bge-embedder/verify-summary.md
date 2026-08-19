# L4 VERIFY — Loop 06 · I1 BGE Production Embedder

**Date:** 2026-08-12  
**Verdict:** **APPROVE**  
**Gate:** G5 pass — enhancement I1 closed

## Independent checks performed

1. Docker Postgres up on `localhost:5433/cmis`; cleared stale migration locks from prior sessions.
2. `pip install -e ".[dev,api,embeddings]"` — optional `[embeddings]` extra resolves.
3. `python scripts/migrate.py` — `002_bge_384.sql` applied; `memory.embedding` column `atttypmod=384`.
4. `python scripts/reembed_memories.py` with `CMIS_EMBEDDER=bge` — 3/3 rows updated; `embedding_model=BAAI/bge-small-en-v1.5`.
5. Full suite: `pytest tests/ -q` — **33 passed**, exit 0 (10.53s).
6. I1 unit tests: factory defaults to deterministic; BGE kind; `embed_query` prefix; threshold 0.58 vs 0.3.
7. Evening-drink scenario (independent BGE run, threshold 0.58):

| Memory | Before (deterministic, 0.3) | After (BGE, 0.58) |
|--------|----------------------------|-------------------|
| Mumbai location | rank 0.401 **PASS** | rank 0.533 **FAIL** |
| Morning tea | rank 0.430 **PASS** | rank 0.590 **PASS** (borderline) |
| Evening juice | rank 0.384 **PASS** | rank 0.677 **PASS** |

8. M1–M5 regression preserved (27 original + 6 I1 tests).

## Success criteria

| Criterion | Status |
|-----------|--------|
| I1-T1 Migration `vector(384)` applies | PASS |
| I1-T2 Re-embed script updates all rows | PASS |
| I1-T3 33/33 pytest pass (deterministic in tests) | PASS |
| I1-T4 Evening-drink scenario improved | PASS |
| I1-T5 Threshold documented with evidence | PASS (0.58) |
| L4 VERIFY APPROVE | PASS |

## Residual notes (non-blocking)

- Morning tea memory ranks 0.590 vs threshold 0.58 — marginal pass; Mumbai false-positive eliminated.
- Live DB holds rate-limit test rows only; scenario validated programmatically with BGE model.
- HF model download required on first `CMIS_EMBEDDER=bge` run (~130MB).

## Next

Start **loop-07-m6-jwt** (M6 JWT auth gateway).
