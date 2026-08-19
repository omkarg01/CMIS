# Loop 06 — I1 changes

**Date:** 2026-08-12  
**Status:** **closed** — L4 APPROVE 2026-08-12

## Code

| File | Change |
|------|--------|
| `src/cmis/embedder.py` | `BGEEmbedder`, `create_embedder()`, `embed_query()` |
| `src/cmis/config.py` | `EMBEDDING_DIM=384`, BGE threshold 0.58, env helpers |
| `src/cmis/retrieval/service.py` | Use `embed_query()` for search |
| `src/cmis/context/service.py` | `get_relevance_threshold()` default |
| `src/cmis/api/server.py` | `create_embedder()` in lifespan |
| `migrations/001_initial.sql` | `vector(384)` for fresh installs |
| `migrations/002_bge_384.sql` | Upgrade 128→384, clear stale vectors |
| `scripts/migrate.py` | Incremental `schema_migrations` tracking |
| `scripts/reembed_memories.py` | Re-embed all rows with BGE |
| `pyproject.toml` | Optional `[embeddings]` extra |
| `tests/test_i1_bge_embedder.py` | Factory, embed_query, threshold tests |

## Configuration

| Variable | Purpose |
|----------|---------|
| `CMIS_EMBEDDER` | `deterministic` (tests/default) or `bge` (API) |
| `CMIS_RELEVANCE_THRESHOLD` | Override rank cutoff (BGE default `0.58`) |

## Threshold rationale (I1-T5)

- **0.3** allowed importance floor to pass unrelated memories with deterministic embedder
- **0.58** chosen so combined_rank must reflect stronger semantic match under BGE
- Mumbai scenario (~0.59 rank with old stack) drops below cutoff; evening juices (~0.72) remain
- Tunable via `CMIS_RELEVANCE_THRESHOLD` without code change

## Ops after deploy

```powershell
pip install -e ".[dev,api,embeddings]"
python scripts/migrate.py
$env:CMIS_EMBEDDER="bge"
python scripts/reembed_memories.py
$env:CMIS_EMBEDDER="bge"
python scripts/serve_api.py
```
