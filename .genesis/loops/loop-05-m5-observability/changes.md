# Loop 5 changes — M5 Observability + Security

## New modules

- `observability/tracing.py` — trace_id context + structured JSON logging
- `observability/metrics.py` — Prometheus counter registry
- `observability/audit.py` — provenance audit for admission/retrieval
- `admin/errors.py` — structured API error codes (§7.2)
- `admin/rate_limit.py` — sliding-window per-user limiter
- `admin/health.py` — database health check
- `admin/erasure.py` — GDPR hard delete service
- `admin/gateway.py` — CMISGateway facade

## Modified

- `storage/repository.py` — trace metadata on CREATED, hard_delete, audit append
- `formation/admission.py` — trace_id + source_turn_id on admit
- `models.py` — HardDeleteResult, MemoryCreate.trace_id

## Tests

- `tests/test_m5_observability.py` — M5-T1 through M5-T5 + rate limit
