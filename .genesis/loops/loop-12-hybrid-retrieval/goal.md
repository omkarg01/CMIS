# Loop 12 — I4 Hybrid Retrieval Pipeline

**Status:** **closed** — L4 APPROVE 2026-08-13  
**Type:** Enhancement I4 — no new milestone  
**Decision:** D5-009, ADR-013

## Goal

Upgrade CMIS retrieval from dense-only BGE to the canonical 6-stage pipeline (stages 1–5 in this loop; stage 6 = M7):

1. **Query processing** — cleanup, fuzzy typo, entity normalize  
2. **Hybrid retrieval** — Postgres FTS + pgvector → **RRF** → top 30–50  
3. **Cross-encoder rerank** — top 10  
4. **Memory scoring** — ADR-002 unchanged (`0.6·sim + 0.3·imp + 0.1·rec`); **no memory_type boost**  
5. **Context builder** — existing M3  
6. **LLM chat** — **M7 only** (loop-08; not in scope)

**Write path:** fuzzy normalize at admission before classify + embed.

## Freeze boundary

```
implementation/src/cmis/formation/normalize.py
implementation/src/cmis/retrieval/query_processor.py
implementation/src/cmis/retrieval/hybrid.py
implementation/src/cmis/retrieval/bm25.py
implementation/src/cmis/retrieval/service.py
implementation/src/cmis/rerank/**
implementation/src/cmis/formation/extraction.py   # call normalize on admit
implementation/src/cmis/config.py
implementation/migrations/003_fts_bm25.sql
implementation/tests/test_i4_hybrid_retrieval.py
implementation/pyproject.toml                   # [retrieval] extra
implementation/.env.example                     # new env vars
```

**Out of scope:** `compute_combined_rank` formula change; M7 chat; JWT (M6).

## Build slices

| Slice | Deliverable | Tests |
|-------|-------------|-------|
| **I4-A** | `normalize.py` + admission hook | `test_fuzzy_admission_vegeterian` |
| **I4-B** | FTS migration + RRF hybrid in `RetrievalService` | `test_hybrid_mumbai_typo_query` |
| **I4-C** | `CrossEncoderReranker` + wire before `rank_memories` | `test_rerank_restaurant_prefers_vegetarian` |

## Demo command

```powershell
cd implementation
pip install -e ".[dev,api,embeddings,retrieval]"
python scripts/migrate.py
python -m pytest tests/test_i4_hybrid_retrieval.py tests/test_retrieval_tuning.py -q -v
python -m pytest tests/ -q
python scripts/serve_api.py
# UI: restaurant + Mubai typo scenarios
```

## Pass criteria

- [x] I4-T1: `vegeterian` → PREFERENCE 0.8 at admission (fuzzy write path)
- [x] I4-T2: Query `Mubai` retrieves `Mumbai` memory (hybrid RRF)
- [x] I4-T3: Restaurant query injects vegetarian over mango juice (rerank)
- [x] I4-T4: Full pytest regression green (stubs in CI)
- [x] I4-T5: Manual scenarios documented in verify-summary
- [x] L4 VERIFY: APPROVE

## Architecture reference

See ADR-013 pipeline diagram. Stage 4 uses existing `rank_memories` — no type boost term.

## Next after APPROVE

`loop-07-m6-jwt` (M6) — then `loop-08-m7-llm-chat` (M7) with stage 6 LLM.
