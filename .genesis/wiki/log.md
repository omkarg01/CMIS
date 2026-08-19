# Build log

Append-only session notes. Detailed gate evidence lives in `loops/` and `checkpoints/`.

## 2026-08-12 — Genesis kickoff (D5)
- Initialized project-level `.genesis/` spine after D4 design stable v1.0
- Seeded plan from `design/sprint_plan.md` M1–M5
- Initial D5-001: SQLite + local vector; **revised** to Postgres + pgvector (aligns with D4 structured persistence)
- Primed Loop 1 (M1 Foundation); G0 verdict UNBUILT
- Scheduled high-risk checkpoint `pre-m2-admission-pii.md` before M2

## 2026-08-12 — M1 Foundation (Loop 1)
- Built storage + retrieval + tenant isolation; 6/6 pytest
- L4 APPROVE · evidence: `loops/loop-01-m1-foundation/`

## 2026-08-12 — M2 Admission + PII (Loop 2)
- Pre-m2 checkpoint complete; admission gate + PII tagging + Layer 2 retrieval filter
- 5/5 M2 + 6/6 M1 regression; L4 APPROVE · `loops/loop-02-m2-admission/`

## 2026-08-12 — M3 Ranking + Context (Loop 3)
- Multi-signal ranker, context builder/service, Layer 3 failsafe
- 5/5 M3 + 11/11 regression; L4 APPROVE · `loops/loop-03-m3-ranking/`
- D5 minimum (≥3 loops) met; next target M4

## 2026-08-12 — M4–M5 + D6
- M4/M5 L4 APPROVE; full suite 27/27 pytest
- D6 eval 9/9; baseline comparison vs naive baseline (7 D3 failures fixed)
- Artifacts: `verification/final_verification.html`, `results/baseline_comparison.json`

## 2026-08-12 — Post-D6 production roadmap (planning only)
- Documented target stack: BGE embeddings, JWT (M6), LLM chat (M7), Redis (I2), Temporal (M8), Grafana/PostHog (I3)
- Decisions: D5-003 … D5-008; ADRs 007–012; `design/production_roadmap.md`
- Loops 06–11 planned; **next:** I1 BGE (`loop-06-bge-embedder`)
- Deferred: Next.js (keep Vite console)
- **2026-08-12 — I1 BGE embedder (loop-06)** — L4 APPROVE; 33/33 pytest; migration 002; re-embed; threshold 0.58. Evidence: `loops/loop-06-bge-embedder/`
- **2026-08-13 — I4 hybrid retrieval (planning)** — D5-009, ADR-013, loop-12; pipeline: query normalize → BM25+pgvector RRF → cross-encoder rerank → ADR-002 scoring (no type boost) → context; M7 LLM stage 6 after I4. Retrieval tuning: threshold 0.62, top-K inject.
- **2026-08-13 — I4 hybrid retrieval (loop-12)** — L4 APPROVE; 45/45 pytest; migration 003 FTS; I4-T1–T5 pass. Evidence: `loops/loop-12-hybrid-retrieval/`
- **2026-08-14 — M6 JWT auth (loop-07)** — L4 APPROVE; 6/6 M6 tests; 52/52 full suite; Bearer on `/api/*`. Evidence: `loops/loop-07-m6-jwt/`
- **2026-08-14 — M7 LLM chat (loop-08)** — L4 APPROVE; 4/4 M7 tests; 59/59 full suite; `POST /api/chat` stage 6. Evidence: `loops/loop-08-m7-llm-chat/`
- **Next:** I2 Redis (`loop-09-redis-cache`)
