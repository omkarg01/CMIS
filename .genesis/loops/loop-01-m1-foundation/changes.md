# Loop 1 changes — M1 Foundation

**Date:** 2026-08-12

## Files added

```
implementation/
├── docker-compose.yml
├── migrations/001_initial.sql
├── scripts/migrate.py
├── pyproject.toml
├── src/cmis/
│   ├── config.py, models.py, embedder.py
│   ├── storage/repository.py
│   └── retrieval/service.py
└── tests/
    ├── conftest.py
    └── test_m1_foundation.py

verification/
├── test_plan.md
├── evaluation_dataset.jsonl
├── security_report.md
└── results/m1_pytest_20260812.txt
```

## Design alignment

- ADR-001: dual-write Memory + MemoryEvent on create
- INV-01: tenant_id + user_id on all queries
- D5-001: Postgres + pgvector

## Not yet implemented (later milestones)

- M2: admission gate, PII filtering
- M3: multi-signal ranking, context budget
- M4: conflict resolution, lifecycle jobs
- M5: observability, GDPR erasure, API layer
