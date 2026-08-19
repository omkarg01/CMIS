# Project — Conversational Memory Intelligence System

Engineering deliverables for the *Learning Through Reconstruction* handbook.

## Quick start (D6 implementation + UI)

```bash
# 1. Start database
docker compose -f implementation/docker-compose.yml up -d
python implementation/scripts/migrate.py

# 2. Install & test
cd implementation
pip install -e ".[dev]"
python -m pytest tests/ -q -v

# 3. Optional: run API + React console
pip install -e ".[api]"
python scripts/serve_api.py
# new terminal:
cd frontend && npm install && npm run dev
# open http://localhost:5173
```

## Repository layout

| Path | Deliverable | Status |
|------|-------------|--------|
| `reconstruction/` | D1 Problem reconstruction | complete |
| `research/` | D2 Research scan | complete |
| `experiments/` | D3 Productive failure baseline | complete |
| `design/` | D4 System design | complete |
| `.genesis/` | D5 Genesis workflow | **PLAN complete** — Loops 1–5 L4 APPROVE |
| `implementation/` | D6 Runnable CMIS | **M1–M5 live** (27/27 pytest) |
| `frontend/` | React + Vite console | **new** — talks to FastAPI on :8000 |
| `verification/` | D6 Independent verification | **complete** — eval 9/9, baseline comparison |
| `journal/` | D7 Engineering journal + retrospective | **complete** — 3 session entries + PDF |
| `transfer/` | D8 Knowledge transfer study | **complete** — healthcare domain + falsification protocol |
| `contribution/` | D8 Ecosystem contribution | **complete** — PFR-Gate bundle + proposal |

## Post-D6 production roadmap

Planned evolution toward deployable stack (BGE, JWT, LLM chat, Redis, Temporal, Grafana/PostHog). **Not implemented yet.**

See **`design/production_roadmap.md`** and **`.genesis/checkpoints/CURRENT.md`** (start with **I1 / loop-06**).

## CMIS architecture summary

- **Admission:** extract → PII check → conflict resolve → dual-write (M2–M4 live)
- **Storage:** Postgres `memory` + `memory_event` + pgvector embeddings (M1)
- **Retrieval:** tenant-scoped search → privacy → rank → budget → context (M1–M3)
- **Observability / security:** tracing, metrics, GDPR erasure, adversarial tests (M5)
- **Lifecycle:** consolidation, decay, reflection, GDPR erasure (M4–M5)

Design docs: `design/README.md`  
Verification plan: `verification/test_plan.md`

## D3 → D6 traceability

All D3 productive failures map to evaluation rows in `verification/evaluation_dataset.jsonl` and acceptance tests in `design/sprint_plan.md`.

## Research

See `research/research_landscape.md` and weekly scans under `research/week-N/`.

## Reconstruction

See `reconstruction/` for problem reconstruction, failure analysis, and first-principles capabilities.
