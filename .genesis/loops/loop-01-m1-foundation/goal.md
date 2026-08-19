# Loop 1 — M1 Foundation

**Status:** CLOSED (L4 APPROVE 2026-08-12)  
**Milestone:** M1 — storage + retrieval + tenant isolation  
**Started:** 2026-08-12

## Scoped goal

Implement canonical `Memory` + `MemoryEvent` persistence with dual-write on insert, plus tenant-scoped semantic retrieval sufficient to pass M1-T1 through M1-T4.

## Context links

- `design/data_model.md` — schema
- `design/sprint_plan.md` §2 — acceptance tests
- `design/decision_records/ADR-001-dual-memory-representation.md`
- `.genesis/decisions/D5-001-implementation-stack.md` — Postgres + pgvector
- D3 reference: `experiments/naive_baseline/` (read-only)

## Demo command

```bash
python -m pytest implementation/tests/test_m1_foundation.py -q
```

## Setup (before tests)

```bash
docker compose -f implementation/docker-compose.yml up -d
python implementation/scripts/migrate.py
export DATABASE_URL=postgresql://cmis:cmis@localhost:5432/cmis
```

## Freeze boundary

- `implementation/src/storage/**`
- `implementation/src/retrieval/**`
- `implementation/migrations/**`
- `implementation/docker-compose.yml`
- `implementation/scripts/migrate.py`
- `implementation/tests/test_m1_foundation.py`
- `implementation/pyproject.toml`

## Success criteria (binary)

- [x] M1-T1: Alice/Bob isolation (D3 E-01)
- [x] M1-T2: Memory + MemoryEvent both written (ADR-001)
- [x] M1-T3: Cross-tenant query returns 0 results
- [x] M1-T4: Embeddings searchable after insert
- [x] L4 VERIFY: APPROVE by independent checker

## Gate evidence

*(fill after BUILD — paste pytest output to gate-evidence.txt)*
