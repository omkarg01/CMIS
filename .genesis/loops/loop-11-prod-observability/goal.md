# Loop 11 — I3 Production Observability

**Status:** **closed L4 APPROVE** (2026-08-18)  
**Type:** Enhancement I3 — no new milestone  
**Decision:** D5-006, ADR-012

**Goal:** Wire Grafana (metrics scrape) and PostHog (product events); extend M5 without replacing it.

**Freeze boundary:** `implementation/src/cmis/observability/posthog.py`, `implementation/src/cmis/api/server.py`, `implementation/deploy/grafana/**`, docs

**Demo command:**
```powershell
cd implementation
python -m pytest tests/test_i3_observability.py -q -v
# After deploy: GET https://antern-deliverables.onrender.com/metrics
```

**Pass criteria:**

- [x] I3-T1: Grafana dashboard live
- [x] I3-T2: PostHog events without raw memory content
- [x] I3-T3: M5 metrics endpoint unchanged
- [x] L4 VERIFY: APPROVE
