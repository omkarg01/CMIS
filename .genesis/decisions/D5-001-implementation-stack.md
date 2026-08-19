# ADR D5-001 — Implementation stack (Postgres + pgvector)

- **Date:** 2026-08-12
- **Revised:** 2026-08-12
- **Status:** accepted (supersedes SQLite-first revision)
- **Phase / milestone:** Genesis G0.5 / M1–M5

## Context
D4 architecture specifies structured persistence (Postgres) and vector search. Initial Genesis kickoff chose SQLite for loop velocity; user directed alignment with D4 via Postgres + pgvector for all implementation milestones.

## Decision
Use **PostgreSQL 16+** with the **pgvector** extension for all CMIS implementation (M1–M5):

- `Memory` table: canonical state including `embedding vector(N)` column
- `MemoryEvent` table: append-only audit log (no vector column)
- Retrieval: cosine distance via pgvector (`<=>` operator) with `WHERE tenant_id = ? AND user_id = ?` on every query
- Local dev: Docker Compose (`pgvector/pgvector:pg16`)
- Migrations: versioned SQL in `implementation/migrations/`

## Consequences
- Positive: matches D4 deployment diagram (structured DB layer); ACID dual-write in one database; production path from day one
- Positive: tenant isolation enforced at SQL layer with composite indexes on `(tenant_id, user_id)`
- Negative: requires Postgres running for tests and dev (Docker dependency)
- Negative: slightly higher M1 setup cost (migrations, compose file, connection pooling)
- **Invariant:** INV-01 unchanged — tenant + user filters mandatory on every query

## Alternatives rejected
- **SQLite + in-process vector** — superseded; diverged from D4; would require migration mid-project
- **Postgres + Pinecone/Weaviate** — deferred; pgvector sufficient for M1–M5 scale targets in sprint plan; split index adds M1 complexity without D5 benefit

## Setup contract
```bash
docker compose -f implementation/docker-compose.yml up -d
python implementation/scripts/migrate.py   # enables pgvector + applies 001_initial.sql
export DATABASE_URL=postgresql://cmis:cmis@localhost:5432/cmis
python -m pytest implementation/tests/test_m1_foundation.py -q
```
