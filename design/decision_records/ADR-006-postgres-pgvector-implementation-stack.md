# ADR-006: Implementation Stack — PostgreSQL + pgvector (D5/D6)

**Status:** Accepted  
**Date:** 2026-08-12 (revised same day; supersedes D5-001 v1 SQLite-first)  
**Phase:** D5 Genesis / D6 Implementation  
**Traces to:** D4 `design/data_model.md`, `design/sprint_plan.md` §2; `.genesis/decisions/D5-001-implementation-stack.md`

**Note:** This ADR documents an **implementation** decision. D4 ADR-001–005 remain the architectural decisions; this ADR covers how they were materialized in code.

---

## Context

D4 architecture specifies structured persistence (Postgres) with vector search integrated into the storage layer. Genesis kickoff initially selected SQLite + in-process vectors for loop velocity (D5-001 v1). Before M1 BUILD completed, the stack was revised to Postgres + pgvector to align with D4 and avoid a mid-project migration.

**Problem:** Which persistence and vector stack should CMIS M1–M5 use for local dev and tests?

---

## Decision drivers

- Match D4 deployment diagram (single structured DB + embeddings)
- ACID dual-write for canonical `Memory` + append-only `MemoryEvent` (ADR-001)
- Mandatory `tenant_id` + `user_id` filters in SQL and vector queries (INV-01)
- Reproducible local dev with minimal external services
- D5 loop velocity vs D4 fidelity trade-off

---

## Options considered

### A1: SQLite + in-process vector index (D5-001 v1)
- **Pros:** Zero Docker dependency; fastest local iteration
- **Cons:** Diverges from D4; would require migration before production; split ACID semantics if vectors externalized

### A2: PostgreSQL 16 + pgvector (chosen)
- **Pros:** Single ACID store; cosine search via `<=>`; matches D4; production path from day one
- **Cons:** Docker required; higher M1 setup cost

### A3: Postgres canonical + Pinecone/Weaviate (D4 Approach C)
- **Pros:** Matches full D4 split-index option at scale
- **Cons:** Extra service plumbing for M1; no D5 benefit at sprint scale targets

---

## Decision

Use **PostgreSQL 16+** with **pgvector** for all CMIS implementation (M1–M5):

- `Memory` table with `embedding vector(N)` column
- `MemoryEvent` append-only audit table (no vector column)
- Cosine distance retrieval with mandatory tenant/user predicates
- Local dev: `docker compose -f implementation/docker-compose.yml up -d` (`pgvector/pgvector:pg16`)
- Migrations: `implementation/migrations/` via `implementation/scripts/migrate.py`

---

## Consequences and trade-offs

### Positive
- Dual-write and tenant isolation verified in M1 L4 (`loop-01-m1-foundation/verify-summary.md`)
- No planned mid-project storage migration
- GDPR hard delete removes row + embedding in one database (M5-T2)

### Negative
- Tests and dev require Postgres running (port `5433` in verify evidence)
- Slightly slower loop startup vs SQLite

### Risks
- pgvector performance at large scale unvalidated in this project — revisit if latency SLO breached

---

## Validation plan

- [x] M1-T1–T4 pytest (`test_m1_foundation.py`) — PASS 2026-08-12
- [x] M1 L4 independent verify — APPROVE
- [x] M5 GDPR delete purges embedding row — PASS
- [ ] Load test at 100k+ memories per tenant — **not run** (evidence gap)

---

## Revisit conditions

- p95 retrieval latency exceeds sprint plan SLO under realistic volume
- Need managed vector service (hybrid search, multi-region) beyond pgvector capabilities
- Regulatory requirement for separate PII vault breaks single-DB model

---

## References

- `.genesis/decisions/D5-001-implementation-stack.md`
- `.genesis/implementation_notes.html` — deviation table (SQLite → Postgres)
- `.genesis/plan.md` — G0.5 brainstorm Approaches A/B/C
- D4 ADR-001 (dual representation implementation target)
