# Production Roadmap — CMIS (Post-D6)

**Status:** Planned  
**Date:** 2026-08-13 (updated)  
**Scope:** Evolve D6 CMIS toward deployable production stack  
**Out of scope (for now):** Next.js migration (keep React + Vite console)

---

## Target stack (agreed)

| Layer | Choice | CMIS status |
|-------|--------|-------------|
| Frontend | React + Vite (existing) | ✅ Demo console |
| Backend | FastAPI | ✅ Thin API |
| Memory DB | PostgreSQL | ✅ M1 |
| Vector search | pgvector | ✅ M1 |
| Sparse retrieval | Postgres FTS + RRF | 📋 I4 planned |
| Reranking | Cross-encoder (local) | 📋 I4 planned |
| Embeddings | BGE-small-en-v1.5 (free/local) | ✅ I1 done |
| LLM | GPT-class via Groq/OpenAI-compatible | 📋 M7 planned |
| Workflow | Temporal | 📋 M8 planned |
| Cache | Redis | 📋 I2 planned |
| Observability | Grafana + PostHog (+ M5 Prometheus) | 📋 I3 planned |
| Object storage | S3 | 🔜 Future (exports/backups) |
| Deployment | Docker Compose → Kubernetes | 🔜 After I1–M8 |

---

## Retrieval pipeline (canonical — ADR-013)

```
Query processing → Hybrid (BM25 + pgvector, RRF) → Cross-encoder rerank
  → ADR-002 scoring (no type boost) → Context builder → [M7 LLM]
```

---

## Execution order

```
I1  BGE embedder          loop-06   ✅ DONE
I4  Hybrid retrieval      loop-12   (enhancement — NEXT)
M6  JWT auth              loop-07   (feature)
M7  LLM chat              loop-08   (feature — after I4)
I2  Redis                  loop-09   (enhancement)
M8  Temporal               loop-10   (feature)
I3  Prod observability     loop-11   (enhancement)
```

Each item: L4 VERIFY with loop folder evidence. Features (M6–M8) also get `checkpoints/M<N>.md`.

---

## Governance

| Kind | New milestone? | Genesis artifacts |
|------|----------------|-------------------|
| **Enhancement** (I1, I4, I2, I3) | No | D5 decision, loop folder, L4 verify-summary |
| **Feature** (M6, M7, M8) | Yes | Above + `plan.md` entry + `checkpoints/M<N>.md` |

**Do not reopen** M1–M5 loops or edit `done.html` without explicit unlock.

---

## Cross-references

- Genesis decisions: `.genesis/decisions/D5-003` … `D5-009`
- ADRs: `decision_records/ADR-007` … `ADR-013`
- Loops: `.genesis/loops/loop-06-*` … `loop-12-*`
- Active pointer: `.genesis/checkpoints/CURRENT.md`

---

## Future (not scheduled)

- S3 object storage for exports
- Kubernetes manifests
- Next.js frontend (deferred per user direction)
- LLM query rewrite (optional; after I4 evidence)
