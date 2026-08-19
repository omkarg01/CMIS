# Loop 12 — I4 changes

**Date:** 2026-08-13  
**Status:** **closed** — L4 APPROVE 2026-08-13

## Code

| File | Change |
|------|--------|
| `formation/normalize.py` | Typo map + whole-word normalize (preserves SSN hyphens) |
| `formation/extraction.py` | Normalize before classify |
| `formation/admission.py` | PII scan on original content |
| `retrieval/query_processor.py` | Stage 1 query processing |
| `retrieval/hybrid.py` | RRF fusion (preserves dense similarity) |
| `retrieval/service.py` | Hybrid + rerank orchestration |
| `rerank/cross_encoder.py` | Stub / local / passthrough rerankers |
| `storage/repository.py` | `search_by_fts()` |
| `config.py` | I4 env helpers |
| `migrations/003_fts_bm25.sql` | `content_tsv` + GIN + trigger |
| `tests/test_normalize.py` | Unit tests |
| `tests/test_i4_hybrid_retrieval.py` | I4-T1–T4 + RRF unit test |
| `tests/conftest.py` | Default `CMIS_RERANKER=off` for regression |
| `pyproject.toml` | `[retrieval]` extra |
| `.env` / `.env.example` | I4 env vars |

## Configuration

| Variable | Default | Stage |
|----------|---------|-------|
| `CMIS_QUERY_NORMALIZE` | `1` | 1 |
| `CMIS_HYBRID_RETRIEVAL` | `1` | 2 |
| `CMIS_RRF_K` | `60` | 2 |
| `CMIS_RETRIEVAL_POOL` | `50` | 2 |
| `CMIS_RERANKER` | `stub` (tests) / `local` (BGE) | 3 |
| `CMIS_RERANK_TOP_K` | `10` | 3 |

## Non-changes

- Rerank uses `search_text` (normalized query), not raw typo in `original` — same text as BGE/FTS
- `ranker.py` — ADR-002 formula unchanged (no memory_type boost)
- M7 LLM chat — deferred to loop-08

## Demo

```powershell
cd implementation
pip install -e ".[dev,api,embeddings,retrieval]"
python scripts/migrate.py
python -m pytest tests/ -q
```

**Result:** 46/46 passed (2026-08-13)
