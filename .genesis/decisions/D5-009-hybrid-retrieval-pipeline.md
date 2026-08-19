# D5-009 — Hybrid retrieval pipeline (fuzzy + BM25 + rerank)

- **Date:** 2026-08-13
- **Status:** accepted (implemented — loop-12 L4 APPROVE)
- **Type:** Enhancement **I4** (no new milestone)
- **Phase:** Post-D6 production hardening
- **Traces to:** `journal/project_retrospective.md` §12.1–12.2; ADR-013; manual UI failures (typos, restaurant/vegetarian, Mumbai false positives)

## Context

I1 BGE (loop-06) improved dense semantic retrieval but manual testing exposed:

- **Query typos** (`Mubai`) and **memory typos** (`vegeterian`) collapse similarity scores
- Dense-only search misses exact token overlap (city names, dietary keywords)
- Marginal memories pass threshold while relevant ones miss (restaurant ↔ vegetarian)
- No reranking between vector recall and M3 `combined_rank`

M7 LLM chat (loop-08) depends on high-quality context injection. Retrieval must be hardened **before** M7 BUILD.

## Decision

Adopt a **6-stage read pipeline** (stages 1–5 in I4; stage 6 in M7):

| Stage | Component | LLM? |
|-------|-----------|------|
| 1 | Query processing (cleanup, fuzzy typo, entity normalize) | No |
| 2 | Hybrid retrieval (Postgres FTS/BM25 + pgvector → **RRF** → top 30–50) | No |
| 3 | Cross-encoder rerank (query ↔ memory → top 10) | No (local neural model) |
| 4 | Memory scoring — **unchanged ADR-002** (`0.6·sim + 0.3·imp + 0.1·rec`) + threshold + top-K inject | No |
| 5 | Context builder (`<memories>`) | No — M3 exists |
| 6 | LLM chat answer + provenance | Yes — **M7 only** |

**Write path (I4-A):** fuzzy normalize memory content at admission before classify + embed.

**Explicit non-goal:** No `memory_type` boost term in `compute_combined_rank`. Type influence remains indirect via admission-time `importance` only.

## Technical choices

| Component | Choice |
|-----------|--------|
| Fuzzy | `rapidfuzz` + domain typo map (`Mubai→Mumbai`, `vegeterian→vegetarian`) |
| Sparse | Postgres `tsvector` on `memory.content` + GIN index |
| Fusion | **RRF** (Reciprocal Rank Fusion, `k=60`) — not weighted score blend |
| Dense | Existing BGE + pgvector |
| Reranker | `cross-encoder/ms-marco-MiniLM-L-6-v2` via `sentence-transformers` |
| Tests | Deterministic stubs for BM25/rerank in pytest; no model download in default CI |

## Alternatives rejected

- **Weighted 0.7 dense + 0.3 BM25** — requires score calibration; RRF is rank-stable
- **memory_type term in combined_rank** — rejected; keep ADR-002 formula
- **LLM query rewrite in I4** — deferred; fuzzy + hybrid + rerank first (cheaper, deterministic)
- **Merge I4 into M7** — rejected; retrieval is enhancement, chat is feature

## Consequences

- Positive: typo robustness; restaurant/location/diet scenarios improve
- Positive: reranker reduces false positives before threshold
- Negative: migration `003_fts_bm25.sql`; optional `[retrieval]` pip extra (~reranker model)
- Negative: higher retrieval latency (FTS + rerank batch)
- **Invariant:** INV-01, INV-03, INV-04 unchanged — tenant filters, PII layers, abstention preserved

## Configuration (planned)

| Variable | Default | Purpose |
|----------|---------|---------|
| `CMIS_QUERY_NORMALIZE` | `1` | Stage 1 query processing |
| `CMIS_HYBRID_RETRIEVAL` | `1` | Enable BM25 + dense RRF |
| `CMIS_RRF_K` | `60` | RRF constant |
| `CMIS_RETRIEVAL_POOL` | `50` | Post-RRF candidate pool |
| `CMIS_RERANKER` | `local` / `off` | Cross-encoder rerank |
| `CMIS_RERANK_TOP_K` | `10` | Post-rerank pool into M3 ranker |
| `CMIS_RELEVANCE_THRESHOLD` | `0.62` | Unchanged from I1 tuning |
| `CMIS_MAX_INJECT_COUNT` | `5` | Unchanged top-K inject |

## Validation (loop-12 L4)

- [x] I4-T1: `vegeterian` → PREFERENCE 0.8 at admission (fuzzy write path)
- [x] I4-T2: Query `Mubai` retrieves `Mumbai` memory (hybrid)
- [x] I4-T3: Restaurant query prefers vegetarian over mango juice (rerank)
- [x] I4-T4: Full pytest regression green
- [x] I4-T5: Manual scenarios in `verify-summary.md`
- [x] L4 VERIFY: APPROVE

## Execution order

`I1 ✅ → **I4** → M6 → M7 → I2 → M8 → I3`
