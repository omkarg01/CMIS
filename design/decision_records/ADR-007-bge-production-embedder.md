# ADR-007: Production Embedder — BGE-small-en-v1.5

**Status:** Accepted (implementation pending)  
**Date:** 2026-08-12  
**Type:** Enhancement I1 (post-D6)  
**Traces to:** Retrospective §12.1; D5-003; false-positive retrieval in UI testing

---

## Context

D6 used `DeterministicEmbedder` (128-dim word-hash) for reproducible tests. Combined with relevance threshold 0.3 and importance weighting, unrelated memories (e.g. location facts) pass into context for specific queries.

**Problem:** Which embedder should production/runtime CMIS use?

---

## Decision

| Aspect | Choice |
|--------|--------|
| Model | `BAAI/bge-small-en-v1.5` |
| Library | `sentence-transformers` |
| Dimensions | 384 |
| Memory text | `embed(content)` |
| Query text | `embed_query(query)` with BGE retrieval prefix |
| Tests | `DeterministicEmbedder` unchanged in pytest |
| API default | `CMIS_EMBEDDER=bge` when set |

Migrate `memory.embedding` column to `vector(384)`; re-embed all rows on deploy.

---

## Alternatives considered

- OpenAI embeddings — rejected (cost, API dependency)
- Groq nomic-embed — rejected for primary path (embedding API coupling)
- Keep deterministic in prod — rejected (measured false positives)

---

## Consequences

- Improves semantic discrimination (drink vs location queries)
- Requires migration + re-embed pipeline
- Threshold 0.3 likely too low — tune in loop-06 evidence
- D6 eval must be re-run or annotated if embedder changes

---

## Validation

See `.genesis/loops/loop-06-bge-embedder/goal.md`
