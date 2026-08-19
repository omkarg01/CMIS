# Loop 10 — changes (M9)

- `src/cmis/workflows/` — Temporal workflows + in-process fallback
- `src/cmis/config.py` — `CMIS_USE_TEMPORAL`, `CMIS_TEMPORAL_HOST`, etc.
- `src/cmis/formation/admission.py` — Temporal conflict dispatch
- `src/cmis/admin/gateway.py` — `trigger_lifecycle_workflow`
- `src/cmis/api/server.py` — `POST /api/admin/workflows/lifecycle`
- `src/cmis/conflict/service.py` — idempotent `process_conflict_jobs`
- `Dockerfile`, `docker-compose.yml`, `scripts/run_worker.py`
- `tests/test_m9_temporal.py`
