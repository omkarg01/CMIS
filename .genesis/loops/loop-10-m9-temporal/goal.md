# Loop 10 — M9 Temporal Workflows

**Status:** closed L4 APPROVE  
**Type:** Feature M9 (renumbered from M8 2026-08-15)  
**Decision:** D5-005, ADR-011  
**Checkpoint:** `checkpoints/M9.md`

**Goal:** Durable Temporal workers for lifecycle jobs and conflict LLM queue.

**Freeze boundary:** `implementation/src/cmis/workflows/**`, worker entrypoint, `docker-compose.yml`, `tests/test_m9_temporal.py`

**Demo command:**
```powershell
docker compose -f implementation/docker-compose.yml up -d temporal
cd implementation
python -m pytest tests/test_m9_temporal.py -q -v
```

**Pass criteria:** See `checkpoints/M9.md` — M9-T1…T3 + L4 APPROVE
