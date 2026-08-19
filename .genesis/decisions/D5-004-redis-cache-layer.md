# D5-004 — Redis cache and distributed rate limiting

- **Date:** 2026-08-12
- **Status:** accepted (implementation pending)
- **Type:** Enhancement **I2** (no new milestone)
- **Phase:** Post-D6 production hardening
- **Traces to:** ADR-010; target architecture `design/production_roadmap.md`

## Context

M5 implements in-process `RateLimiter` and has no response caching. A multi-replica FastAPI deployment would not share rate-limit state or cache hot retrieval paths. Target production stack includes Redis.

## Decision

Add **Redis** for:

1. **Distributed rate limiting** — replace or back `admin/rate_limit.py` with Redis sliding window keyed by `user_id`
2. **Optional hot cache** — recent context builds or embedding vectors (TTL, tenant-scoped keys)
3. **Key namespace:** `cmis:{tenant_id}:{user_id}:...`

Redis is **not** source of truth — Postgres remains canonical for `Memory` + `MemoryEvent`.

## Alternatives rejected

- **Sticky sessions only** — does not solve rate limit across replicas
- **Postgres advisory locks for rate limit** — higher latency than Redis for this use case

## Consequences

- Positive: horizontal API scaling; shared rate limits
- Negative: new infra dependency in docker-compose / K8s
- **Invariant:** INV-01 — cache keys MUST include tenant_id and user_id

## Validation (loop-09 L4)

- [ ] Rate limit enforced across two API processes
- [ ] Cache miss/hit observable in metrics
- [ ] 27/27 pytest pass (Redis optional in CI via fixture or skipped integration mark)
