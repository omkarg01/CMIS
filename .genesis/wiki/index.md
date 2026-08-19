# Wiki Index — CMIS Implementation

Project knowledge base for Genesis loops. Design truth lives in `design/`; this wiki tracks **what is built** in `implementation/`.

> **G0 step 1:** Read this before any milestone. Match milestone nouns to pages below.

## Entities
- [[concepts/Memory]] — canonical memory state (D4 data_model.md)
- [[concepts/MemoryEvent]] — append-only audit log (ADR-001)
- [[concepts/TenantScope]] — tenant_id + user_id isolation invariant (INV-01)

## Concepts
- [[concepts/DualRepresentation]] — Memory + MemoryEvent write pattern
- [[concepts/RankingSignals]] — similarity + importance + recency (ADR-002)
- [[concepts/PIILayers]] — admission → retrieval → context failsafe (ADR-004)

## External references (read-only)
- `design/system_design.md` — comprehensive D4 spec
- `design/sprint_plan.md` — M1–M5 acceptance tests
- `design/decision_records/` — ADR-001 through ADR-005
- `experiments/naive_baseline/` — D3 productive failure baseline (do not modify for CMIS impl)
- `experiments/productive_failure_report.pdf` — measured failures driving design

## Seeded from agentic-swe-kit (pointers)
- RAG architecture — contrast naive vs multi-signal CMIS retrieval
- Evaluation frameworks — D3 regression matrix structure
- Observability — trace_id, structured logs for memory decisions
- Security engineering — tenant isolation, PII, GDPR erasure
- Data systems — dual representation, ACID writes

## Build log
- See `wiki/log.md` for session-by-session notes
