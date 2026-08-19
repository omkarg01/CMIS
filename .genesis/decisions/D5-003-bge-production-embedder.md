# D5-003 — Production embedder (BGE-small-en-v1.5)

- **Date:** 2026-08-12
- **Status:** accepted (implemented — loop-06 L4 APPROVE)
- **Type:** Enhancement **I1** (no new milestone)
- **Phase:** Post-D6 production hardening
- **Traces to:** `journal/project_retrospective.md` §12.1; ADR-007

## Context

M1–M5 and D6 used `DeterministicEmbedder` for reproducible offline tests. Manual UI testing showed false-positive retrieval (e.g. location facts and unrelated drink preferences injected for an evening-drink query) because word-hash similarity plus a low relevance threshold (0.3) passes many loosely related memories.

M5 verify-summary explicitly deferred production embedder swap. Retrospective §12.1 lists embedder replacement as the first second-iteration change.

## Decision

Adopt **`BAAI/bge-small-en-v1.5`** via `sentence-transformers` for **runtime/API** embedding:

- **Document encoding:** `embed(content)` on admit and re-embed
- **Query encoding:** `embed_query(query)` with BGE retrieval prefix on search
- **Dimensions:** `384` — migrate Postgres `memory.embedding` from `vector(128)`
- **Tests:** keep `DeterministicEmbedder` in `conftest.py` (no network/model download in CI)
- **Selection:** env `CMIS_EMBEDDER=bge|deterministic` (default `deterministic` in tests; `bge` for API)
- **Threshold:** revalidate default relevance threshold after BGE (target ~0.55–0.65; evidence in loop-06)

## Alternatives rejected

- **OpenAI text-embedding-3-small** — cost + API dependency; user chose free/local embeddings
- **Groq nomic-embed-text-v1_5** — valid for managed API; rejected for primary path to avoid embedding API coupling
- **Keep DeterministicEmbedder in production** — known false positives; insufficient for demo quality

## Consequences

- Positive: semantic similarity; Mumbai/evening-drink class of errors reduced
- Positive: deployable in Docker without external embedding API
- Negative: migration + full re-embed required; ~130MB model in API image
- Negative: D6 eval scores not directly comparable without re-run notes
- **Invariant:** INV-01 unchanged — tenant/user filters remain mandatory

## Setup contract (post-implementation)

```bash
pip install -e ".[dev,api,embeddings]"
python implementation/scripts/migrate.py   # applies 002_bge_384.sql
python implementation/scripts/reembed_memories.py
$env:CMIS_EMBEDDER="bge"
python implementation/scripts/serve_api.py
```

## Validation (loop-06 L4)

- [x] 33/33 pytest pass (deterministic embedder in tests)
- [x] Migration to vector(384) applies
- [x] Re-embed completes; `embedding_model` = BAAI/bge-small-en-v1.5
- [x] Manual: evening-drink query excludes Mumbai (morning tea borderline at 0.590)
- [x] Document threshold value chosen with evidence
