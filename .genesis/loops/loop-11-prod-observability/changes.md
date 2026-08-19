# Loop 11 — I3 changes

**Date:** 2026-08-18  
**Status:** **closed L4 APPROVE** (2026-08-18)

## Code

| File | Change |
|------|--------|
| `observability/posthog.py` | Capture client + property sanitizer; no-op when `POSTHOG_API_KEY` unset |
| `observability/metrics.py` | `context_abstentions_total` Prometheus counter |
| `admin/gateway.py` | PostHog events on admit / reject / context / delete |
| `api/server.py` | `GET /metrics` Prometheus text (M5 export, unauthenticated scrape) |
| `config.py` | `POSTHOG_API_KEY`, `POSTHOG_HOST` |
| `deploy/grafana/` | Grafana Cloud scrape README + dashboard JSON |
| `tests/test_i3_observability.py` | I3-T1–T3 hygiene tests |
| `.env.example` | PostHog env vars |

## Configuration

| Variable | Required on Render? | Purpose |
|----------|---------------------|---------|
| `POSTHOG_API_KEY` | Yes, for product events | PostHog project API key (`phc_…`) |
| `POSTHOG_HOST` | Optional | Default `https://us.i.posthog.com` (EU: `https://eu.i.posthog.com`) |
| Grafana Cloud keys | **No** | Scrape public `/metrics` from Grafana Cloud |

## Demo (after L4 / deploy)

```
GET https://antern-deliverables.onrender.com/metrics
```
