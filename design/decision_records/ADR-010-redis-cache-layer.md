# ADR-010: Redis Cache and Distributed Rate Limiting

**Status:** Accepted (implemented 2026-08-18)  
**Date:** 2026-08-12  
**Type:** Enhancement I2 (post-D6)  
**Traces to:** D5-004; `production_roadmap.md`

---

## Context

M5 rate limiting is in-process. Multi-replica deployment needs shared state. Target architecture includes Redis.

---

## Decision

- Redis for distributed rate limits (keyed by tenant + user)
- Optional TTL cache for hot paths (embeddings/context) — tenant-scoped keys
- Postgres remains source of truth

---

## Validation

See `loops/loop-09-redis-cache/goal.md`
