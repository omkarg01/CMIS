# PLAN — CMIS Implementation

Machine-parseable plan for Genesis loops. Human view: `done.html`. Design source: `design/sprint_plan.md`.

> Slicing rule: one outcome, one demo command, one freeze boundary per milestone.

---

## Brainstorm (G0.5)

### Approach A — SQLite + in-process vector index
Structured store in SQLite; embeddings in SQLite BLOB or separate in-memory index; brute-force or hnswlib local.
- **Strengths:** zero external deps; fast local dev; full control over tenant filters.
- **Weaknesses:** not production-scale; vector search may be slow at volume.

### Approach B — Postgres + pgvector
Single DB for `Memory`, `MemoryEvent`, and vector column; metadata filters in SQL.
- **Strengths:** ACID + vectors in one place; closer to D4 deployment diagram.
- **Weaknesses:** requires Postgres setup; heavier for D5 loop velocity.

### Approach C — Postgres + Pinecone/Weaviate
Canonical state in Postgres; `MemoryIndex` in managed vector DB per D4 architecture.
- **Strengths:** matches D4 design exactly; production path.
- **Weaknesses:** most plumbing for M1; external service dependency.

### Chosen: Approach B — Postgres + pgvector (all milestones M1–M5)
**Rationale:** Aligns with D4 structured persistence layer; single ACID store for `Memory`, `MemoryEvent`, and embeddings. Tenant/user filters enforced in SQL + vector queries. See `decisions/D5-001-implementation-stack.md` (revised 2026-08-12).

### Stack details
| Layer | Choice |
|-------|--------|
| Database | PostgreSQL 16+ |
| Vector extension | `pgvector` (`vector` column on `Memory.embedding`) |
| Python driver | `psycopg` (v3) or `asyncpg` |
| Migrations | SQL files in `implementation/migrations/` |
| Local dev | `docker-compose.yml` with `pgvector/pgvector:pg16` image |
| Tests | pytest + test DB (transaction rollback or dedicated `cmis_test` database) |

### Environment
- `DATABASE_URL=postgresql://cmis:cmis@localhost:5432/cmis` (dev)
- `DATABASE_URL` required; no SQLite fallback

---

## Milestones

### M1 — Foundation (storage + retrieval + tenant isolation)
- **Outcome:** `Memory` + `MemoryEvent` schemas in Postgres; `pgvector` column for embeddings; cosine similarity retrieval with mandatory `tenant_id`/`user_id` filters in SQL.
- **D4 ref:** `design/sprint_plan.md` §2, `design/data_model.md`, ADR-001
- **Files / freeze boundary:** `implementation/src/storage/**`, `implementation/src/retrieval/**`, `implementation/migrations/**`, `implementation/docker-compose.yml`, `implementation/tests/test_m1_foundation.py`, `implementation/pyproject.toml`
- **Setup command:** `docker compose -f implementation/docker-compose.yml up -d && python implementation/scripts/migrate.py`
- **Demo command:** `python -m pytest implementation/tests/test_m1_foundation.py -q`
- **Success criteria:**
  - M1-T1: Alice/Bob isolation (D3 E-01)
  - M1-T2: Dual representation write (ADR-001)
  - M1-T3: Cross-tenant returns 0 results
  - M1-T4: Embeddings searchable
- **Loops:** L1 BUILD → L4 VERIFY
- **Skills:** tdd, data-systems-engineering, modular-architecture
- **Token budget:** 50000

### M2 — Memory formation (admission + PII)
- **Outcome:** Extraction + admission gate; PII detection and tagging; query rejection.
- **D4 ref:** `design/sprint_plan.md` §3, ADR-003, ADR-004
- **Files:** `implementation/src/formation/**`, `implementation/src/privacy/**`, `implementation/tests/test_m2_admission.py`
- **Demo command:** `python -m pytest implementation/tests/test_m2_admission.py -q`
- **Success criteria:** M2-T1 (query reject), M2-T2–T3 (PII), M2-T4 (memory_type), M2-T5 (audit log)
- **High-risk checkpoint:** `checkpoints/pre-m2-admission-pii.md` **required before starting M2**
- **Loops:** L1, L4
- **Token budget:** 50000

### M3 — Ranking + context budgeting
- **Outcome:** Multi-signal ranking with threshold abstention; token-budget context construction.
- **D4 ref:** `design/sprint_plan.md` §4, ADR-002
- **Files:** `implementation/src/ranking/**`, `implementation/src/context/**`, `implementation/tests/test_m3_ranking.py`
- **Demo command:** `python -m pytest implementation/tests/test_m3_ranking.py -q`
- **Success criteria:** M3-T1–T5 (D3 A-01, G-02, D-01)
- **Loops:** L1, L3 (weight tuning), L4
- **Token budget:** 50000

### M4 — Conflict resolution + lifecycle
- **Outcome:** Deterministic supersession; background consolidation/decay; reflection v1.
- **D4 ref:** `design/sprint_plan.md` §5, ADR-005
- **Files:** `implementation/src/conflict/**`, `implementation/src/lifecycle/**`, `implementation/tests/test_m4_conflict_lifecycle.py`
- **Demo command:** `python -m pytest implementation/tests/test_m4_conflict_lifecycle.py -q`
- **High-risk checkpoint:** `checkpoints/pre-m4-conflict-resolution.md` before M4
- **Loops:** L1, L4
- **Token budget:** 75000

### M5 — Observability + security
- **Outcome:** Structured logging, metrics, GDPR erasure, adversarial isolation suite.
- **D4 ref:** `design/sprint_plan.md` §6, `design/threat_model.md`
- **Files:** `implementation/src/observability/**`, `implementation/src/admin/**`, `implementation/tests/test_m5_observability.py`
- **Demo command:** `python -m pytest implementation/tests/test_m5_observability.py -q`
- **Loops:** L1, L4
- **Token budget:** 75000

---

## D5 Loop Targets (minimum evidence)

| Loop | Milestone | Gate evidence location |
|------|-----------|------------------------|
| Loop 1 | M1 Foundation | `loops/loop-01-m1-foundation/` |
| Loop 2 | M2 Admission | `loops/loop-02-m2-admission/` |
| Loop 3 | M3 Ranking | `loops/loop-03-m3-ranking/` |

---

## Dependencies

```
M1 → M2 → M3 → M4 → M5
```

D3 baseline reference (do not modify): `experiments/naive_baseline/`

---

## Progress log

- **2026-08-12 · M1 done (L4 APPROVE)** — Postgres + pgvector storage; dual-write; tenant-scoped retrieval; demo `pytest tests/test_m1_foundation.py -q` (6 tests).
- **2026-08-12 · M2 done (L4 APPROVE)** — Admission gate, PII scan/tag, CONFIDENTIAL retrieval filter; demo `pytest tests/test_m2_admission.py -q` (5 tests).
- **2026-08-12 · M3 done (L4 APPROVE)** — Multi-signal ranking, abstention, context budgeting, Layer 3 failsafe; demo `pytest tests/test_m3_ranking.py -q` (5 tests). **D5 minimum (3 loops) met.**
- **2026-08-12 · M4 done (L4 APPROVE)** — Conflict resolver, LLM queue, lifecycle decay; 5 tests.
- **2026-08-12 · M5 done (L4 APPROVE)** — Observability, GDPR erasure, adversarial suite; full 27-test suite green.
- **2026-08-14 · M7 BUILD** — `POST /api/chat`, mock/OpenAI LLM client, T-03 prompt, frontend chat; 56/56 pytest.

---

## Post-D6 production roadmap (PLAN extension)

> Does **not** reopen M1–M5 or `done.html`. See `design/production_roadmap.md` and `.genesis/loops/LOOPS.md` § Milestone vs enhancement.

### Enhancements (no new milestone — loop + L4 only)

| ID | Outcome | Loop | Decision |
|----|---------|------|----------|
| **I1** | BGE production embedder + migration 384 + re-embed | `loop-06-bge-embedder` | D5-003, ADR-007 |
| **I4** | Hybrid retrieval: fuzzy + BM25/FTS + RRF + cross-encoder rerank | `loop-12-hybrid-retrieval` | D5-009, ADR-013 |
| **I2** | Redis cache + distributed rate limit | `loop-09-redis-cache` | D5-004, ADR-010 |
| **I3** | Grafana + PostHog deployment wiring | `loop-11-prod-observability` | D5-006, ADR-012 |

### Features (new milestones)

| ID | Outcome | Loop | Decision |
|----|---------|------|----------|
| **M6** | JWT auth; tenant/user from token | `loop-07-m6-jwt` | D5-007, ADR-008 |
| **M7** | LLM chat orchestration (`POST /api/chat`) | `loop-08-m7-llm-chat` | D5-008, ADR-009 |
| **M8** | Episodic memory links + temporal retrieval | `loop-13-m8-episodic` | ADR-014 |
| **M9** | Temporal lifecycle + async workers | `loop-10-m9-temporal` | D5-005, ADR-011 |

### Recommended execution order

`I1 → I4 → M6 → M7 → M8 → M9 → I2 → I3`

### I4 — Hybrid retrieval pipeline (enhancement)

- **Outcome:** 6-stage read pipeline stages 1–5: query normalize → hybrid RRF → cross-encoder rerank → ADR-002 scoring → context; admission fuzzy normalize on write path
- **Non-goal:** No `memory_type` boost in `compute_combined_rank`; stage 6 LLM = M7
- **Files:** `implementation/src/cmis/formation/normalize.py`, `retrieval/**`, `rerank/**`, `migrations/003_fts_bm25.sql`, `tests/test_i4_hybrid_retrieval.py`
- **Demo:** `pytest tests/test_i4_hybrid_retrieval.py -q`
- **Decision:** D5-009, ADR-013

### M6 — JWT authentication (feature)

- **Outcome:** Bearer JWT on `/api/*`; authoritative `tenant_id`/`user_id`; dev bypass flag for tests
- **Files:** `implementation/src/cmis/api/auth.py`, middleware, `tests/test_m6_auth.py`
- **Demo:** `pytest tests/test_m6_auth.py -q`
- **Checkpoint:** `checkpoints/M6.md`

### M7 — LLM chat orchestration (feature)

- **Outcome:** End-to-end chat using CMIS context + external LLM
- **Files:** `implementation/src/cmis/chat/**`, API route, `tests/test_m7_chat.py`
- **Demo:** `pytest tests/test_m7_chat.py -q`
- **Checkpoint:** `checkpoints/M7.md`

- **2026-08-15 · M8 done (L4 APPROVE)** — Episodic v1.1: canonical state, intent routing, validated links; 70/70 pytest.
- **2026-08-15 · M9 done (L4 APPROVE)** — Temporal workflows, in-process fallback, docker-compose stack; 74/74 pytest.
- **2026-08-18 · I2 done (L4 APPROVE)** — Redis distributed rate limit, tenant-scoped keys, optional context cache; docker-compose redis service; 79 tests (5 I2).

---

### M8 — Episodic memory (feature)

- **Outcome:** Sequential routines linked at admission; temporal queries retrieve full episode context
- **Files:** `implementation/src/cmis/episodic/**`, `migrations/004_episode_links.sql`, `tests/test_m8_episodic.py`
- **Demo:** `pytest tests/test_m8_episodic.py -q`
- **Checkpoint:** `checkpoints/M8.md`

### M9 — Temporal workflows (feature)

- **Outcome:** Durable background jobs for lifecycle + conflict LLM queue
- **Files:** `implementation/src/cmis/workflows/**`, worker entrypoint, `tests/test_m9_temporal.py`
- **Demo:** worker + trigger script; pytest integration (mock Temporal)
- **Checkpoint:** `checkpoints/M9.md`
