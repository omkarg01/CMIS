# Loop 09 — I2 changes

**Date:** 2026-08-18  
**Status:** **closed** — L4 APPROVE pending user review

## Code

| File | Change |
|------|--------|
| `cache/__init__.py` | Cache package exports |
| `cache/keys.py` | Tenant-scoped key namespace `cmis:{tenant_id}:{user_id}:...` |
| `cache/client.py` | Redis client factory + availability probe |
| `cache/context_cache.py` | Optional TTL context cache + hit/miss metrics hooks |
| `admin/rate_limit.py` | `RedisRateLimiter`, `create_rate_limiter`, tenant-scoped in-memory fallback |
| `admin/gateway.py` | Tenant+bucket rate limits; optional context cache on retrieve path |
| `config.py` | `REDIS_URL`, `CMIS_CONTEXT_CACHE`, `CMIS_CONTEXT_CACHE_TTL` |
| `observability/metrics.py` | `cache_hits_total`, `cache_misses_total` Prometheus counters |
| `api/server.py` | Wire `create_rate_limiter()` in lifespan |
| `docker-compose.yml` | `redis:7-alpine` service; API env `REDIS_URL` |
| `Dockerfile` | Install `[redis]` extra |
| `pyproject.toml` | `[redis]` optional dependency + pytest marker |
| `.env.example` | Redis env vars |
| `tests/conftest.py` | Disable Redis/context cache for regression defaults |
| `tests/test_i2_redis.py` | I2-T1–T3 + cache metrics tests |

## Configuration

| Variable | Default | Purpose |
|----------|---------|---------|
| `REDIS_URL` | _(empty)_ | Enables Redis rate limiter + optional cache |
| `CMIS_CONTEXT_CACHE` | `1` when Redis set | Toggle hot context cache |
| `CMIS_CONTEXT_CACHE_TTL` | `300` | Context cache TTL seconds |

## Demo

```powershell
docker compose -f implementation/docker-compose.yml up -d redis
cd implementation
pip install -e ".[dev,api,redis]"
python -m pytest tests/test_i2_redis.py -q -v
python -m pytest tests/ -q
```

**Result:** 79 collected — integration tests require Postgres + Redis (skip when Docker unavailable); unit/regression path unchanged via in-memory fallback.
