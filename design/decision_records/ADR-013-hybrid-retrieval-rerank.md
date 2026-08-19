# ADR-013: Hybrid Retrieval Pipeline (Fuzzy + BM25 + Cross-Encoder Rerank)

**Status:** Accepted (implementation pending)  
**Date:** 2026-08-13  
**Type:** Enhancement I4 (post-D6)  
**Traces to:** D5-009; retrospective §12.1–12.2; I1 BGE limitations in UI testing

---

## Context

CMIS retrieval today (post-I1):

```
query → BGE embed_query → pgvector top-K → rank_memories → context builder
```

Failures observed with typos, small corpora, and intent-heavy queries (restaurant ↔ dietary preference). BGE alone is insufficient for production-quality context injection.

M7 LLM chat will consume the context block. Poor retrieval cannot be fixed at generation time.

---

## Decision

Implement the following **read pipeline** (canonical architecture):

```
USER MESSAGE
     │
     ▼
┌──────────────────────┐
│ 1. QUERY PROCESSING  │  lowercase/cleanup; fuzzy typo; entity normalize
└──────────┬───────────┘
           ▼
┌──────────────────────────────┐
│ 2. HYBRID RETRIEVAL        │  BM25/FTS ∥ pgvector → RRF → top 30–50
└──────────┬───────────────────┘
           ▼
┌──────────────────────┐
│ 3. CROSS-ENCODER     │  query ↔ memory relevance → top 10
│    RERANKER          │
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ 4. MEMORY SCORING    │  ADR-002: 0.6·relevance + 0.3·importance + 0.1·recency
│                      │  (NO memory_type boost term)
│                      │  → threshold → top 3–5 inject
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ 5. CONTEXT BUILDER   │  <memories>...</memories>  (existing M3)
└──────────┬───────────┘
           ▼
┌──────────────────────┐
│ 6. LLM               │  M7 only — Groq/OpenAI answer + provenance
└──────────────────────┘
```

**Write path (admission):** Stage-1-style `normalize_memory_content()` before `extract()` and BGE embed.

### Stage 1 — Query processing

- Input: raw user query
- Output: `search_query` (normalized for FTS + dense embed)
- Keep `original_query` for reranker and M7 LLM
- Techniques: trim, lowercase, typo map, optional fuzzy token correction (`rapidfuzz`)

### Stage 2 — Hybrid retrieval + RRF

- **Dense:** pgvector cosine on BGE `embed_query(search_query)` — top 50
- **Sparse:** Postgres `ts_rank` on `content_tsv` — top 50
- **Fusion:** RRF with `k = CMIS_RRF_K` (default 60)
- Output: merged candidate list (30–50), each with `memory_id` and fused rank

```
RRF(d) = Σ  1 / (k + rank_i(d))
         i ∈ {bm25, dense}
```

### Stage 3 — Cross-encoder rerank

- Model: `cross-encoder/ms-marco-MiniLM-L-6-v2` (local)
- Score each `(original_query, memory.content)` pair
- Keep top `CMIS_RERANK_TOP_K` (default 10)
- Set `memory.similarity` to normalized rerank score for M3 ranker input

### Stage 4 — Memory scoring (unchanged formula)

Retain ADR-002 `compute_combined_rank`:

```
combined_rank = 0.6 × similarity + 0.3 × importance + 0.1 × recency
```

- **Do not** add `memory_type` as a separate ranking signal
- `importance` already reflects type at admission (extraction rules)
- Apply `CMIS_RELEVANCE_THRESHOLD` + `CMIS_MAX_INJECT_COUNT`

### Stage 5 — Context builder

No formula change. Existing `ContextBuilder` + char/token budget.

### Stage 6 — LLM

Out of scope for I4. See ADR-009 (M7).

---

## Schema change

Migration `003_fts_bm25.sql`:

- `ALTER TABLE memory ADD COLUMN content_tsv tsvector`
- GIN index on `content_tsv`
- Trigger or application-maintained `to_tsvector('english', content)`

---

## Module layout

```
implementation/src/cmis/
  formation/normalize.py      # write + read normalization
  retrieval/query_processor.py
  retrieval/hybrid.py         # RRF fusion
  retrieval/bm25.py           # FTS SQL
  rerank/cross_encoder.py
  retrieval/service.py        # orchestrates stages 1–3
  context/service.py          # stages 4–5 (existing entry point)
```

---

## Alternatives considered

| Alternative | Rejected because |
|-------------|------------------|
| Weighted dense+BM25 scores | Needs calibration; RRF is standard |
| LLM query rewrite in I4 | Cost/latency; try fuzzy+hybrid first |
| memory_type boost in ranker | User decision; keep ADR-002 pure |
| Pinecone hybrid | D5-001 chose Postgres-only stack |

---

## Consequences

- Improves typo and keyword recall without generative LLM on retrieval path
- Adds FTS migration and optional reranker model dependency
- pytest uses stub reranker/BM25 for CI reproducibility
- M7 chat should start BUILD only after I4 L4 APPROVE

---

## Validation

See `.genesis/loops/loop-12-hybrid-retrieval/goal.md`
