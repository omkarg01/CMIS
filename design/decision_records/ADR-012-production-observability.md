# ADR-012: Production Observability Stack

**Status:** Accepted (BUILD complete — L4 pending)  
**Date:** 2026-08-12  
**Type:** Enhancement I3 (post-D6)  
**Traces to:** D5-006; M5 observability module

---

## Context

M5 implemented Prometheus-format metrics and audit events in code. Target deployment adds Grafana (ops) and PostHog (product analytics).

---

## Decision

- **Grafana:** scrape existing `/metrics`; dashboards for CMIS SLOs
- **PostHog:** structured product events without raw memory content
- Extends M5; does not replace `observability/` package

---

## Validation

See `loops/loop-11-prod-observability/goal.md`
