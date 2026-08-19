# L4 VERIFY — Loop 12 · I4 Hybrid Retrieval Pipeline

**Date:** 2026-08-13  
**Verdict:** **APPROVE**  
**Gate:** G5 pass — enhancement I4 closed

## Independent checks performed

1. Docker Postgres up on `localhost:5433/cmis`.
2. `pip install -e ".[dev,api,embeddings,retrieval]"` — `[retrieval]` extra resolves.
3. `python scripts/migrate.py` — `003_fts_bm25.sql` applied; `content_tsv` tsvector + `memory_content_tsv_idx` GIN confirmed.
4. I4 acceptance: `pytest tests/test_i4_hybrid_retrieval.py -q -v` — **5 passed**, exit 0 (6.11s).
5. Retrieval tuning: `pytest tests/test_retrieval_tuning.py -q` — **4 passed** (included in full suite).
6. Full regression: `pytest tests/ -q` — **45 passed**, exit 0 (61.03s).
7. Scenario coverage (integration tests = I4-T5 manual proxy):

| Scenario | Test | Result |
|----------|------|--------|
| `vegeterian` → PREFERENCE 0.8 | `test_i4_t1_fuzzy_admission_vegeterian` | PASS |
| Query `Mubai` → Mumbai memory | `test_i4_t2_hybrid_mumbai_typo_query` | PASS |
| Restaurant query → vegetarian over mango juice | `test_i4_t3_restaurant_query_prefers_vegetarian` | PASS |
| RRF merges dense + sparse | `test_rrf_merges_dense_and_sparse_lists` | PASS |

8. ADR-002 `compute_combined_rank` unchanged — no memory_type boost (code review of `ranker.py`).

## Success criteria

| Criterion | Status |
|-----------|--------|
| I4-T1 Fuzzy admission `vegeterian` → PREFERENCE 0.8 | PASS |
| I4-T2 Query `Mubai` retrieves Mumbai (hybrid RRF) | PASS |
| I4-T3 Restaurant query prefers vegetarian (rerank stub) | PASS |
| I4-T4 Full pytest regression green | PASS (45/45) |
| I4-T5 Manual scenarios documented | PASS |
| L4 VERIFY APPROVE | PASS |

## Residual notes (non-blocking)

- Parallel run of I4 + tuning tests can deadlock on `truncate_all()` teardown under concurrent fixtures; serial full suite is green.
- Cross-encoder `local` reranker not exercised in CI (`CMIS_RERANKER=stub` in I4 tests; `off` in conftest default).
- Stage 6 LLM chat deferred to M7 (loop-08).

## Next

Start **loop-07-m6-jwt** (M6 JWT auth gateway).
