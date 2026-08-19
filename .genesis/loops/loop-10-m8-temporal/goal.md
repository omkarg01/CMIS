# Loop 10 — M8 Temporal Workflows

**Status:** PLANNED  
**Type:** Feature M8  
**Decision:** D5-005, ADR-011  
**Checkpoint:** `checkpoints/M8.md`

**Goal:** Durable Temporal workers for lifecycle jobs and conflict LLM queue.

**Freeze boundary:** `implementation/src/cmis/workflows/**`, worker entrypoint, `docker-compose.yml`, `tests/test_m8_temporal.py`

**Demo command:**
```powershell
docker compose -f implementation/docker-compose.yml up -d temporal
cd implementation
python -m pytest tests/test_m8_temporal.py -q -v
```

**Pass criteria:** See `checkpoints/M8.md` — M8-T1…T3 + L4 APPROVE
